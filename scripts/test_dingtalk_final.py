"""
使用钉钉官方SDK测试多维表格API - 正确版本
"""
import sys
import os
import asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings

async def test_notable_api():
    """测试多维表格API"""
    settings = get_settings()

    print("=== 使用钉钉官方SDK测试多维表格API ===")
    print(f"App Key: {settings.dingtalk_app_key}")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")

    try:
        from alibabacloud_dingtalk.notable_2_0.client import Client as NotableClient
        from alibabacloud_dingtalk.notable_2_0 import models as NotableModels
        from alibabacloud_tea_openapi import models as OpenApiModels
        from alibabacloud_tea_util import models as UtilModels

        # 创建配置 - 使用正确的endpoint
        config = OpenApiModels.Config(
            access_key_id=settings.dingtalk_app_key,
            access_key_secret=settings.dingtalk_app_secret,
            endpoint="api.dingtalk.com"
        )

        # 创建运行时选项
        runtime = UtilModels.RuntimeOptions()

        # 创建客户端
        client = NotableClient(config)

        print("\n--- 测试1: 获取所有数据表 ---")
        headers = NotableModels.GetAllSheetsHeaders()

        response = await client.get_all_sheets_with_options_async(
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

    except Exception as e:
        print(f"❌ 错误: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print("\n=== 测试完成 ===")

if __name__ == "__main__":
    asyncio.run(test_notable_api())
