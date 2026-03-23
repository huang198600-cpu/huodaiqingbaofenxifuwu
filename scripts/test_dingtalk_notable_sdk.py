"""
使用钉钉官方SDK的多维表格模块测试API
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings

def test_with_notable_sdk():
    """使用官方notable模块测试API"""
    settings = get_settings()

    print("=== 使用钉钉官方SDK (notable_2_0) 测试 ===")
    print(f"App Key: {settings.dingtalk_app_key}")

    try:
        # 导入官方SDK的notable模块
        from alibabacloud_dingtalk.notable_2_0.client import Client as NotableClient
        from alibabacloud_tea_openapi import models as OpenApiModels

        print("\n✅ 成功导入 NotableClient")

        # 创建配置
        config = OpenApiModels.Config(
            access_key_id=settings.dingtalk_app_key,
            access_key_secret=settings.dingtalk_app_secret,
            endpoint="open.dingtalk.com"
        )

        # 创建客户端
        client = NotableClient(config)

        print("✅ 成功创建客户端")
        print(f"配置: access_key_id={config.access_key_id[:20]}...")

        # 查看客户端的方法
        print("\n客户端可用方法:")
        for method in dir(client):
            if not method.startswith('_') and callable(getattr(client, method)):
                print(f"  - {method}")

    except Exception as e:
        print(f"❌ 错误: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print("\n=== SDK测试完成 ===")

if __name__ == "__main__":
    test_with_notable_sdk()
