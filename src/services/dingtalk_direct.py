"""
钉钉AI表格直接HTTP客户端（绕过SDK）
使用requests直接调用REST API
"""
from typing import List, Dict, Any, Optional
from src.config import get_settings
import requests
import json
import os
import time


class DingTalkDirectClient:
    """钉钉AI表格直接HTTP客户端（绕过SDK限制）"""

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

        # 会话配置
        self.session = requests.Session()
        self.session.verify = False  # 跳过SSL验证
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Content-Type': 'application/json',
            'Connection': 'keep-alive',
        })

    def get_access_token(self) -> str:
        """获取访问令牌"""
        if self._access_token and self._token_expires_at:
            if time.time() < self._token_expires_at:
                return self._access_token

        # 使用oapi.dingtalk.com获取token（这个API是可访问的）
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
        """直接使用REST API插入记录（绕过SDK）

        Args:
            rows: 行数据列表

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

            # 构建API URL
            url = f"{self.api_base}/bases/{self.base_id}/sheets/{encoded_sheet_id}/records"

            # 构建请求体
            records = []
            for row in rows:
                records.append({"fields": row})

            request_body = {
                "records": records,
                "operatorId": self.operator_id
            }

            # 发送请求
            headers = {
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
                # 检查响应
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
                error_msg = f"{error_msg}\n提示: 网络连接问题，请检查网络或代理配置"
            elif 'ssl' in str(e).lower() or 'certificate' in str(e).lower():
                error_msg = f"{error_msg}\n提示: SSL证书问题，已跳过验证"

            return False, error_msg, None

    def insert_records_sync(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """同步接口"""
        return self.insert_records_direct(rows)

    async def insert_records(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """异步接口"""
        return self.insert_records_sync(rows)
