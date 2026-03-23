"""
钉钉AI表格Curl客户端（使用curl命令绕过Python限制）
通过subprocess调用curl直接执行REST API
"""
from typing import List, Dict, Any, Optional
from src.config import get_settings
import subprocess
import json
import os
import time


class DingTalkCurlClient:
    """钉钉AI表格Curl客户端（使用curl命令绕过Python网络库限制）"""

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

    def _run_curl(self, url: str, method: str = "GET", headers: Dict[str, str] = None,
                  data: Dict[str, Any] = None, timeout: int = 60) -> tuple[bool, str, Any]:
        """执行curl命令

        Args:
            url: 请求URL
            method: HTTP方法
            headers: 请求头
            data: 请求数据（JSON格式）
            timeout: 超时时间（秒）

        Returns:
            (success, message, response): 是否成功、消息、响应数据
        """
        try:
            # 构建curl命令
            cmd = ["curl", "-s", "-k", "--max-time", str(timeout)]

            # 添加请求头
            if headers:
                for key, value in headers.items():
                    cmd.extend(["-H", f"{key}: {value}"])

            # 添加方法
            if method.upper() in ["POST", "PUT", "PATCH"]:
                cmd.extend(["-X", method.upper()])

            # 添加数据
            if data:
                cmd.extend(["-d", json.dumps(data)])

            # 添加URL
            cmd.append(url)

            # 执行命令
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout + 5
            )

            if result.returncode == 0:
                response_data = result.stdout
                try:
                    json_data = json.loads(response_data)
                    return True, "成功", json_data
                except json.JSONDecodeError:
                    return True, "成功（非JSON响应）", response_data
            else:
                error_msg = result.stderr or f"命令返回码: {result.returncode}"
                return False, error_msg, None

        except subprocess.TimeoutExpired:
            return False, "请求超时", None
        except Exception as e:
            return False, f"执行失败: {str(e)}", None

    def get_access_token(self) -> str:
        """获取访问令牌"""
        if self._access_token and self._token_expires_at:
            if time.time() < self._token_expires_at:
                return self._access_token

        # 使用curl获取token
        url = f"https://oapi.dingtalk.com/gettoken"
        params = {
            "appkey": self.app_key,
            "appsecret": self.app_secret
        }

        # 构建带参数的URL
        param_str = "&".join([f"{k}={v}" for k, v in params.items()])
        full_url = f"{url}?{param_str}"

        success, message, response = self._run_curl(full_url)

        if success and isinstance(response, dict):
            if response.get("errcode") == 0:
                self._access_token = response["access_token"]
                self._token_expires_at = response.get("expires_in", 7200) + int(time.time()) - 300
                return self._access_token
            else:
                raise Exception(f"获取token失败: {response.get('errmsg')}")
        else:
            raise Exception(f"获取token失败: {message}")

    def insert_records_direct(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """使用curl直接插入记录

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

            # 构建请求头
            headers = {
                "x-acs-dingtalk-access-token": token,
                "Content-Type": "application/json",
                "User-Agent": "curl/8.7.1"
            }

            # 发送请求
            success, message, response = self._run_curl(
                url=url,
                method="POST",
                headers=headers,
                data=request_body,
                timeout=60
            )

            if success:
                if isinstance(response, dict):
                    if response.get("success") != False:
                        return True, "成功插入记录", response
                    else:
                        return False, f"API返回错误: {response.get('message', '未知错误')}", response
                else:
                    return False, f"意外的响应格式: {message}", response
            else:
                return False, f"请求失败: {message}", None

        except Exception as e:
            error_msg = str(e)

            # 检查是否是网络错误
            if 'Connection' in str(e) or 'timeout' in str(e).lower():
                error_msg = f"{error_msg}\n提示: 网络连接问题，请检查网络或代理配置"
            elif 'ssl' in str(e).lower() or 'certificate' in str(e).lower():
                error_msg = f"{error_msg}\n提示: SSL证书问题"

            return False, error_msg, None

    def insert_records_sync(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """同步接口"""
        return self.insert_records_direct(rows)

    async def insert_records(self, rows: List[Dict[str, Any]]) -> tuple[bool, str, Any]:
        """异步接口"""
        return self.insert_records_sync(rows)
