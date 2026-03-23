"""
钉钉 AI 表格 API 客户端（支持代理）
使用官方 notable_1_0 SDK
"""
from typing import List, Dict, Any, Optional, Tuple
from src.config import get_settings
import os
import requests

try:
    from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
    from alibabacloud_dingtalk.notable_1_0 import models as notable_models
    from alibabacloud_tea_openapi import models as open_api_models
    from alibabacloud_tea_util import models as util_models
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False


class DingTalkClient:
    """钉钉 AI 表格 API 客户端（支持代理）"""

    def __init__(self):
        settings = get_settings()
        self.app_key = settings.dingtalk_app_key
        self.app_secret = settings.dingtalk_app_secret
        self.base_id = settings.dingtalk_spreadsheet_base_id
        self.sheet_id = settings.dingtalk_sheet_id_or_name
        self.operator_id = settings.dingtalk_operator_id
        self._access_token: Optional[str] = None
        self._token_expires_at: Optional[int] = None

        # 获取代理配置
        self.http_proxy = os.getenv('HTTP_PROXY') or os.getenv('http_proxy') or os.getenv('HTTPS_PROXY') or os.getenv('https_proxy')
        self.https_proxy = self.http_proxy  # 通常HTTPS_PROXY用于HTTPS

        # 初始化代理配置
        self.proxies = None
        if self.https_proxy:
            self.proxies = {
                'http': self.http_proxy,
                'https': self.https_proxy
            }
            print(f"📡 使用代理: {self.https_proxy}")

        # 初始化 SDK 客户端（如果可用）
        if SDK_AVAILABLE:
            config = open_api_models.Config()
            config.protocol = 'https'
            config.region_id = 'central'

            # 配置代理（SDK使用httpx，需要特殊处理）
            if self.https_proxy:
                # 注意：alibabacloud SDK可能需要特殊的代理配置方式
                # 这里我们通过环境变量传递
                os.environ['HTTP_PROXY'] = self.http_proxy
                os.environ['HTTPS_PROXY'] = self.https_proxy

            self._sdk_client = NotableClient(config)
        else:
            self._sdk_client = None

    def get_access_token(self) -> str:
        """获取访问令牌（支持代理）"""
        # 如果 token 还有效，直接返回
        if self._access_token and self._token_expires_at:
            import time
            if time.time() < self._token_expires_at:
                return self._access_token

        # 获取新 token（使用 GET 请求，支持代理）
        response = requests.get(
            "https://oapi.dingtalk.com/gettoken",
            params={
                "appkey": self.app_key,
                "appsecret": self.app_secret
            },
            timeout=30,
            proxies=self.proxies  # 添加代理支持
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errcode") != 0:
            raise Exception(f"获取 token 失败: {data.get('errmsg')}")

        self._access_token = data["access_token"]
        self._token_expires_at = data.get("expires_in", 7200) + int(__import__('time').time()) - 300  # 提前5分钟过期

        return self._access_token

    def insert_records_sync(self, rows: List[Dict[str, Any]]) -> Tuple[bool, str, Any]:
        """同步方式插入记录（支持代理）

        Args:
            rows: 行数据列表，每行是字段名到值的映射

        Returns:
            (success, message, response): 是否成功、消息、响应数据
        """
        if not SDK_AVAILABLE:
            return False, "SDK 未安装，请运行: pip install alibabacloud-dingtalk", None

        if not self.operator_id:
            return False, "未配置 dingtalk_operator_id，请在 .env 文件中添加", None

        try:
            token = self.get_access_token()

            # 设置请求头
            headers = notable_models.InsertRecordsHeaders()
            headers.x_acs_dingtalk_access_token = token

            # 构建记录
            records = []
            for row in rows:
                record = notable_models.InsertRecordsRequestRecords()
                record.fields = row
                records.append(record)

            # 构建请求
            request = notable_models.InsertRecordsRequest(
                records=records,
                operator_id=self.operator_id
            )

            # 调用 API（SDK内部会使用环境变量中的代理设置）
            response = self._sdk_client.insert_records_with_options(
                self.base_id,
                self.sheet_id,
                request,
                headers,
                util_models.RuntimeOptions()
            )

            return True, "成功插入记录", response

        except Exception as e:
            error_msg = str(e)
            # 提取有用的错误信息
            if hasattr(e, 'code'):
                error_msg = f"错误码: {e.code}"
            if hasattr(e, 'message'):
                error_msg = f"{error_msg}, 错误信息: {e.message}"

            # 检查是否是网络错误
            if 'Connection' in str(e) or 'timeout' in str(e).lower() or 'reset' in str(e).lower():
                error_msg = f"{error_msg}\n提示: 请配置代理或检查网络连接"

            return False, error_msg, None

    async def insert_records(self, rows: List[Dict[str, Any]]) -> Tuple[bool, str, Any]:
        """异步方式插入记录（推荐使用同步方式）

        Args:
            rows: 行数据列表，每行是字段名到值的映射

        Returns:
            (success, message, response): 是否成功、消息、响应数据
        """
        # 直接调用同步版本
        return self.insert_records_sync(rows)


def get_user_unionid(userid: str, access_token: str, proxies: dict = None) -> Optional[str]:
    """获取用户的 unionid（支持代理）

    Args:
        userid: 用户 ID
        access_token: 访问令牌
        proxies: 代理配置

    Returns:
        用户的 unionid，失败返回 None
    """
    try:
        response = requests.get(
            f"https://oapi.dingtalk.com/user/get",
            params={
                "access_token": access_token,
                "userid": userid
            },
            timeout=30,
            proxies=proxies
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errcode") == 0:
            return data.get("unionid")
        return None
    except Exception:
        return None


def get_first_user_unionid(access_token: str, proxies: dict = None) -> Optional[str]:
    """获取企业中第一个用户的 unionid（用于测试，支持代理）

    Args:
        access_token: 访问令牌
        proxies: 代理配置

    Returns:
        用户的 unionid，失败返回 None
    """
    try:
        # 获取部门列表
        response = requests.get(
            "https://oapi.dingtalk.com/department/list",
            params={"access_token": access_token},
            timeout=30,
            proxies=proxies
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errcode") != 0 or not data.get("department"):
            return None

        # 获取第一个部门的用户列表
        dept_id = data["department"][0]["id"]
        response = requests.get(
            "https://oapi.dingtalk.com/user/list",
            params={
                "access_token": access_token,
                "department_id": dept_id,
                "size": 1
            },
            timeout=30,
            proxies=proxies
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errcode") == 0 and data.get("userlist"):
            return data["userlist"][0].get("unionid")

        return None
    except Exception:
        return None
