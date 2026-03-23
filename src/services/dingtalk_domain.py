"""
钉钉AI表格客户端 - 使用域名直连
不使用IP直连，通过域名正常访问
"""
from typing import List, Dict, Any, Optional
from src.config import get_settings
import requests
import urllib3
import time

# 禁用SSL警告（仅用于测试）
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class DingTalkDomainClient:
    """钉钉AI表格客户端 - 域名直连方式"""

    def __init__(self):
        settings = get_settings()
        self.app_key = settings.dingtalk_app_key
        self.app_secret = settings.dingtalk_app_secret
        self.base_id = settings.dingtalk_spreadsheet_base_id
        self.sheet_id = settings.dingtalk_sheet_id_or_name
        self.operator_id = settings.dingtalk_operator_id

        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[int] = None

        # 创建会话 - 不跳过SSL验证
        self.session = requests.Session()
        self.session.verify = True  # 使用正常的SSL验证

    def get_access_token(self) -> str:
        """获取访问令牌"""
        if self._access_token and self._token_expires_at:
            if time.time() < self._token_expires_at:
                return self._access_token

        response = self.session.get(
            "https://oapi.dingtalk.com/gettoken",
            params={
                "appkey": self.app_key,
                "appsecret": self.app_secret
            },
            timeout=30
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errcode") != 0:
            raise Exception(f"获取token失败: {data.get('errmsg')}")

        self._access_token = data["access_token"]
        self._token_expires_at = data.get("expires_in", 7200) + int(time.time()) - 300

        return self._access_token

    def insert_records_direct(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """插入记录到AI表格

        Args:
            rows: 行数据列表，每行是字段名到值的映射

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

            # 使用域名而不是IP
            url = f"https://api.dingtalk.com/v1.0/notable/bases/{self.base_id}/sheets/{encoded_sheet_id}/records"

            # 构建请求体
            records = [{"fields": row} for row in rows]
            request_body = {
                "records": records,
                "operatorId": self.operator_id
            }

            # 设置请求头
            headers = {
                "x-acs-dingtalk-access-token": token,
                "Content-Type": "application/json"
            }

            print(f"正在使用域名直连方式推送...")
            print(f"URL: {url}")
            print(f"Records数量: {len(records)}")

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

        except requests.exceptions.SSLError as e:
            return False, f"SSL错误: {e}", None
        except requests.exceptions.ConnectionError as e:
            return False, f"连接错误: {e}", None
        except Exception as e:
            return False, str(e), None

    def insert_records_sync(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """同步接口"""
        return self.insert_records_direct(rows)

    async def insert_records(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """异步接口"""
        return self.insert_records_sync(rows)


if __name__ == "__main__":
    # 测试
    client = DingTalkDomainClient()

    test_rows = [{
        '标题': '测试-域名直连',
        '公司名称': '测试公司'
    }]

    success, message, response = client.insert_records_sync(test_rows)
    print(f"结果: {success}")
    print(f"消息: {message}")
    if response:
        print(f"响应: {response}")
