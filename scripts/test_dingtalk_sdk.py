"""
使用钉钉官方SDK测试API调用
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dingtalk_sdk.github import DingTalkGithub
from src.config import get_settings

def test_api_with_sdk():
    """使用官方SDK测试API"""
    settings = get_settings()

    print("=== 使用钉钉官方SDK测试 ===")
    print(f"App Key: {settings.dingtalk_app_key}")

    try:
        # 创建钉钉客户端
        client = DingTalkGithub(
            app_key=settings.dingtalk_app_key,
            app_secret=settings.dingtalk_app_secret
        )

        # 测试获取基础信息
        print("\n测试1: 获取用户信息")
        user_info = client.get_user_info("me")
        print(f"用户信息: {user_info}")

    except Exception as e:
        print(f"❌ 错误: {type(e).__name__}: {e}")

    print("\n=== SDK测试完成 ===")

if __name__ == "__main__":
    test_api_with_sdk()
