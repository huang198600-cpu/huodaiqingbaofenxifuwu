"""
钉钉AI表格客户端 - 最终解决方案
通过直接使用正确的IP地址绕过hosts文件中过期配置导致的网络问题

根本问题：/etc/hosts文件中api.dingtalk.com指向了过期的IP (47.97.25.34)
解决方案：直接使用正确的IP地址 (106.11.35.100) 进行API调用
"""
from typing import List, Dict, Any, Optional
from src.config import get_settings
import requests
import urllib3
import time

# 禁用SSL警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class DingTalkFinalClient:
    """钉钉AI表格客户端 - IP直连解决方案"""

    # 正确的IP地址（2026-02-05验证有效）
    API_IP = "106.11.35.100"

    def __init__(self):
        settings = get_settings()
        self.app_key = settings.dingtalk_app_key
        self.app_secret = settings.dingtalk_app_secret
        self.base_id = settings.dingtalk_spreadsheet_base_id
        self.sheet_id = settings.dingtalk_sheet_id_or_name
        self.operator_id = settings.dingtalk_operator_id

        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[int] = None

        # 创建会话
        self.session = requests.Session()
        self.session.verify = False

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

            # URL编码sheet_id（因为是中文"招标信息"）
            import urllib.parse
            encoded_sheet_id = urllib.parse.quote(self.sheet_id)

            # 使用正确的IP地址构建URL
            url = f"https://{self.API_IP}/v1.0/notable/bases/{self.base_id}/sheets/{encoded_sheet_id}/records"

            # 构建请求体
            records = [{"fields": row} for row in rows]
            request_body = {
                "records": records,
                "operatorId": self.operator_id
            }

            # 设置请求头（使用Host头指定正确的域名）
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


def test_connection():
    """测试网络连接和API可用性"""
    print("测试钉钉AI表格API连接...")
    print()

    client = DingTalkFinalClient()

    # 测试1: 获取token
    print("1. 测试获取访问令牌...")
    try:
        token = client.get_access_token()
        print(f"   ✅ 成功: {token[:20]}...")
    except Exception as e:
        print(f"   ❌ 失败: {e}")
        return False

    # 测试2: API连接
    print()
    print("2. 测试API连接（通过IP直连）...")
    try:
        import urllib.parse
        encoded_sheet_id = urllib.parse.quote(client.sheet_id)
        test_url = f"https://{client.API_IP}/v1.0/notable/bases/{client.base_id}/sheets/{encoded_sheet_id}/records"

        response = client.session.get(
            test_url,
            headers={
                "Host": "api.dingtalk.com",
                "x-acs-dingtalk-access-token": token
            },
            timeout=10
        )

        if response.status_code == 404 or response.status_code == 405:
            # 404/405是预期的（GET不支持），说明连接成功
            print(f"   ✅ API连接成功 (HTTP {response.status_code})")
            return True
        elif response.status_code == 403:
            print(f"   ⚠️  API连接成功但权限不足 (HTTP 403)")
            print("   请检查:")
            print("     1. 应用是否有'AI表格应用写权限'")
            print("     2. operatorId是否是表格的协作者")
            return False
        else:
            print(f"   ⚠️  意外的响应: HTTP {response.status_code}")
            print(f"   响应: {response.text[:200]}")
            return False
    except Exception as e:
        print(f"   ❌ 连接失败: {e}")
        return False


if __name__ == "__main__":
    test_connection()
