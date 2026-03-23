"""
使用钉钉官方SDK - 正确的认证方式
"""
import sys
import os
import asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings

async def test_with_auth():
    """测试带认证的API调用"""
    settings = get_settings()

    print("=== 使用钉钉官方SDK测试 (带认证) ===")
    print(f"App Key: {settings.dingtalk_app_key}")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")

    try:
        from alibabacloud_dingtalk.notable_2_0.client import Client as NotableClient
        from alibabacloud_dingtalk.notable_2_0 import models as NotableModels
        from alibabacloud_dingtalk.oauth2_1_0.client import Client as OAuthClient
        from alibabacloud_dingtalk.oauth2_1_0 import models as OAuthModels
        from alibabacloud_tea_openapi import models as OpenApiModels
        from alibabacloud_tea_util import models as UtilModels

        # 创建配置
        config = OpenApiModels.Config(
            access_key_id=settings.dingtalk_app_key,
            access_key_secret=settings.dingtalk_app_secret,
            endpoint="api.dingtalk.com"
        )

        runtime = UtilModels.RuntimeOptions()

        # 先获取access token
        print("\n--- 步骤1: 获取Access Token ---")
        oauth_client = OAuthClient(config)

        # 使用get_access_token方法获取token
        oauth_request = OAuthModels.GetAccessTokenRequest(
            app_key=settings.dingtalk_app_key,
            app_secret=settings.dingtalk_app_secret
        )

        oauth_headers = {}  # OAuth2不需要特殊headers

        token_response = await oauth_client.get_access_token_with_options_async(
            oauth_request,
            oauth_headers,
            runtime
        )

        print(f"Token响应状态: {token_response.status_code}")

        if token_response.status_code == 200 and token_response.body:
            access_token = token_response.body.access_token
            print(f"✅ 成功获取Access Token: {access_token[:20]}...")

            # 现在使用token调用多维表格API
            print("\n--- 步骤2: 获取所有数据表 ---")
            notable_client = NotableClient(config)

            headers = NotableModels.GetAllSheetsHeaders()
            # 设置认证头
            headers._map = {
                "x-acs-dingtalk-access-token": access_token,
                "Content-Type": "application/json"
            }

            response = await notable_client.get_all_sheets_with_options_async(
                settings.dingtalk_spreadsheet_base_id,
                headers,
                runtime
            )

            print(f"响应状态码: {response.status_code}")

            if response.status_code == 200:
                print("✅ 成功获取数据表!")
                if response.body and hasattr(response.body, 'value'):
                    sheets = response.body.value
                    print(f"数据表数量: {len(sheets)}")
                    for sheet in sheets:
                        print(f"  - {sheet.sheet_name} (ID: {sheet.sheet_id})")
                else:
                    print(f"响应内容: {response.body}")
            else:
                print(f"❌ 请求失败: {response.body}")
        else:
            print(f"❌ 获取Token失败: {token_response.body}")

    except Exception as e:
        print(f"❌ 错误: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    asyncio.run(test_with_auth())
