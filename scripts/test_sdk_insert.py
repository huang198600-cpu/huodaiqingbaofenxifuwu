"""
使用钉钉官方SDK测试插入记录
"""
import sys
import os
import asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings

async def test_sdk_insert():
    """使用SDK测试插入记录"""
    settings = get_settings()

    print("=== 使用钉钉官方SDK测试插入记录 ===")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")
    print(f"Sheet ID: fY79lPc")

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

        # 步骤1: 获取Access Token
        print("\n--- 步骤1: 获取Access Token ---")
        oauth_client = OAuthClient(config)
        oauth_request = OAuthModels.GetAccessTokenRequest(
            app_key=settings.dingtalk_app_key,
            app_secret=settings.dingtalk_app_secret
        )

        token_response = await oauth_client.get_access_token_with_options_async(
            oauth_request,
            {},
            runtime
        )

        if token_response.status_code == 200 and token_response.body:
            access_token = token_response.body.access_token
            print(f"✅ 成功获取Access Token: {access_token[:20]}...")

            # 步骤2: 插入记录
            print("\n--- 步骤2: 插入记录 ---")
            notable_client = NotableClient(config)

            # 准备插入数据
            insert_request = NotableModels.InsertRecordsRequest()
            # 设置字段值
            insert_request.records = [
                NotableModels.Record(
                    fields={
                        "标题": "测试招标 - SDK插入",
                        "公司名称": "比亚迪股份有限公司",
                        "行业": "automotive",
                        "发布日期": "2026-02-04",
                        "联系方式": "李经理 13800138000",
                        "描述": "这是通过SDK插入的测试记录"
                    }
                )
            ]

            # 设置请求头
            headers = NotableModels.InsertRecordsHeaders()
            headers._map = {
                "x-acs-dingtalk-access-token": access_token,
                "Content-Type": "application/json"
            }

            print(f"请求URL: /org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/sheets/fY79lPc/records/insert")
            print(f"记录数据: {insert_request.records}")

            # 调用API
            response = await notable_client.insert_records_with_options_async(
                settings.dingtalk_spreadsheet_base_id,
                "fY79lPc",
                insert_request,
                headers,
                runtime
            )

            print(f"\n响应状态码: {response.status_code}")
            print(f"响应内容: {response.body}")

            if response.status_code == 200:
                print("\n✅ 成功插入记录!")
                if response.body and hasattr(response.body, 'value'):
                    print(f"插入的记录ID: {response.body.value}")
            else:
                print(f"\n❌ 插入失败")
                if response.body:
                    print(f"错误码: {getattr(response.body, 'code', 'unknown')}")
                    print(f"错误信息: {getattr(response.body, 'message', 'unknown')}")

        else:
            print(f"❌ 获取Token失败: {token_response.body}")

    except Exception as e:
        print(f"❌ 错误: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    asyncio.run(test_sdk_insert())
