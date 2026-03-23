"""
钉钉AI表格IP直连客户端（绕过hosts文件错误配置）
直接使用正确的IP地址连接，避免hosts文件中过期IP的影响
"""
from typing import List, Dict, Any, Optional
from src.config import get_settings
import requests
from requests.adapters import HTTPAdapter
from urllib3.poolmanager import PoolManager
import socket
import ssl
import time
import os


class DNSHTTPSAdapter(HTTPAdapter):
    """自定义DNS解析的HTTPS适配器"""

    def __init__(self, dns_mappings, *args, **kwargs):
        self.dns_mappings = dns_mappings
        super().__init__(*args, **kwargs)

    def init_poolmanager(self, connections, maxsize, block=False):
        # 自定义DNS解析
        return PoolManager(
            num_pools=connections,
            maxsize=maxsize,
            block=block,
            assert_hostname=False,
            cert_reqs=ssl.CERT_NONE,
            socket_options=[
                (socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1),
            ]
        )

    def get_connection(self, url, proxies=None):
        # 解析目标域名
        from urllib.parse import urlparse
        parsed = urlparse(url)
        host = parsed.hostname

        # 如果有DNS映射，使用目标IP
        if host in self.dns_mappings:
            target_ip = self.dns_mappings[host]

            # 创建连接到目标IP
            connection = super().get_connection(url, proxies)

            # 修改连接的地址以使用目标IP
            # 这需要更底层的操作
            return connection

        return super().get_connection(url, proxies)


class DingTalkIPBypassClient:
    """钉钉AI表格IP直连客户端"""

    # 正确的IP地址映射（通过nslookup获得）
    CORRECT_IPS = {
        'api.dingtalk.com': '106.11.35.100',
        'oapi.dingtalk.com': '106.11.35.100',
    }

    def __init__(self):
        settings = get_settings()
        self.app_key = settings.dingtalk_app_key
        self.app_secret = settings.dingtalk_app_secret
        self.base_id = settings.dingtalk_spreadsheet_base_id
        self.sheet_id = settings.dingtalk_sheet_id_or_name
        self.operator_id = settings.dingtalk_operator_id

        # API基础URL
        self.api_base = "https://api.dingtalk.com/v1.0/notable"

        # 访问令牌
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[int] = None

        # 创建会话
        self.session = requests.Session()
        self.session.verify = False

        # 设置自定义DNS解析（通过修改/etc/hosts不是最佳方案，我们使用URL替换）
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Connection': 'keep-alive',
        })

        # 禁用SSL警告
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    def _url_with_ip(self, url: str) -> str:
        """将URL中的域名替换为正确的IP地址"""
        for domain, ip in self.CORRECT_IPS.items():
            if domain in url:
                # 保留Host头用于SNI
                url = url.replace(f'https://{domain}', f'https://{ip}')
                # 添加域名作为查询参数以便后续使用
                return url
        return url

    def get_access_token(self) -> str:
        """获取访问令牌"""
        if self._access_token and self._token_expires_at:
            if time.time() < self._token_expires_at:
                return self._access_token

        # 使用oapi.dingtalk.com获取token
        # 注意：这里我们使用原始域名，因为oapi可以正常工作
        response = self.session.get(
            "https://oapi.dingtalk.com/gettoken",
            params={
                "appkey": self.app_key,
                "appsecret": self.app_secret
            },
            timeout=30,
            headers={'Host': 'oapi.dingtalk.com'}
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errcode") != 0:
            raise Exception(f"获取token失败: {data.get('errmsg')}")

        self._access_token = data["access_token"]
        self._token_expires_at = data.get("expires_in", 7200) + int(time.time()) - 300

        return self._access_token

    def insert_records_direct(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """使用IP直连插入记录

        Args:
            rows: 行数据列表

        Returns:
            (success, message, response): 是否成功、消息、响应数据
        """
        if not self.operator_id:
            return False, "未配置 dingtalk_operator_id", None

        try:
            token = self.get_access_token()

            # URL编码sheet_id
            import urllib.parse
            encoded_sheet_id = urllib.parse.quote(self.sheet_id)

            # 构建API URL - 使用正确的IP
            api_ip = self.CORRECT_IPS['api.dingtalk.com']
            url = f"https://{api_ip}/v1.0/notable/bases/{self.base_id}/sheets/{encoded_sheet_id}/records"

            # 构建请求体
            records = []
            for row in rows:
                records.append({"fields": row})

            request_body = {
                "records": records,
                "operatorId": self.operator_id
            }

            # 发送请求，使用Host头指定正确的域名
            headers = {
                "Host": "api.dingtalk.com",
                "x-acs-dingtalk-access-token": token,
                "Content-Type": "application/json"
            }

            response = self.session.post(
                url,
                json=request_body,
                headers=headers,
                timeout=60
            )

            # 解析响应
            if response.status_code == 200:
                result = response.json()
                if result.get("success") != False:
                    return True, "成功插入记录", result
                else:
                    return False, f"API返回错误: {result.get('message', '未知错误')}", result
            else:
                return False, f"HTTP错误: {response.status_code} - {response.text[:200]}", None

        except Exception as e:
            error_msg = str(e)

            # 检查是否是网络错误
            if 'Connection' in str(e) or 'timeout' in str(e).lower():
                error_msg = f"{error_msg}\n提示: 网络连接问题"
            elif 'ssl' in str(e).lower() or 'certificate' in str(e).lower():
                error_msg = f"{error_msg}\n提示: SSL证书问题"

            return False, error_msg, None

    def insert_records_sync(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """同步接口"""
        return self.insert_records_direct(rows)

    async def insert_records(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """异步接口"""
        return self.insert_records_sync(rows)
