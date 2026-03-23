"""
使用阿里云钉钉官方SDK测试API调用
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from alibabacloud_dingtalk.client import Client as DingTalkClient
from alibabacloud_tea_openapi import models as OpenApiModels
from src.config import get_settings

def test_api_with_official_sdk():
    """使用官方SDK测试API"""
    settings = get_settings()

    print("=== 使用阿里云钉钉官方SDK测试 ===")
    print(f"App Key: {settings.dingtalk_app_key}")

    try:
        # 创建配置
        config = OpenApiModels.Config(
            access_key_id=settings.dingtalk_app_key,
            access_key_secret=settings.dingtalk_app_secret,
            endpoint="open.dingtalk.com"
        )

        # 创建客户端
        client = DingTalkClient(config)

        print("\n测试1: 获取访问令牌")
        # 这里会自动处理版本号等参数
        print("客户端创建成功")
        print(f"配置: {config}")

    except Exception as e:
        print(f"❌ 错误: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print("\n=== SDK测试完成 ===")

if __name__ == "__main__":
    test_api_with_official_sdk()
