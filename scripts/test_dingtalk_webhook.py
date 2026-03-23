#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
钉钉 Webhook 测试脚本
测试钉钉机器人 webhook 推送功能是否正常
"""
import asyncio
import httpx
from pathlib import Path
from datetime import datetime
import os
from dotenv import load_dotenv

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

load_dotenv()

# 钉钉 Webhook 配置
WEBHOOK_URL = os.getenv("DINGTALK_WEBHOOK_URL", "")
WEBHOOK_ACCESS_TOKEN = os.getenv("DINGTALK_WEBHOOK_ACCESS_TOKEN", "")

if not WEBHOOK_URL or not WEBHOOK_ACCESS_TOKEN:
    print("❌ Webhook URL 或 Access Token 未配置")
    print("请在 .env 文件中设置：")
    print("  DINGTALK_WEBHOOK_URL")
    print("  DINGTALK_WEBHOOK_ACCESS_TOKEN")
    sys.exit(1)


async def send_text_message(content: str):
    """发送文本消息到钉钉群"""
    headers = {
        "Content-Type": "application/json"
    }

    # 构建 webhook URL（带 access_token）
    url = f"{WEBHOOK_URL}&access_token={WEBHOOK_ACCESS_TOKEN}"

    payload = {
        "msgtype": "text",
        "text": {
            "content": content
        }
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            print(f"📡 发送消息到: {url[:60]}...")

            response = await client.post(url, headers=headers, json=payload)

            print(f"   状态码: {response.status_code}")

            if response.status_code == 200:
                print(f"✅ 发送成功！")
                try:
                    result = response.json()
                    print(f"   响应: {result}")
                except:
                    print(f"   响应不是 JSON 格式")
                    return True
            else:
                print(f"❌ HTTP 错误: {response.status_code}")
                if response.text:
                    print(f"   错误详情: {response.text[:200]}")
                return False

    except asyncio.TimeoutException:
        print("❌ 请求超时")
        return False

    except Exception as e:
        print(f"❌ 发生错误: {e}")
        return False


async def main():
    """主测试函数"""
    print("=" * 70)
    print("🧪 钉钉 Webhook 测试")
    print("=" * 70)

    # 获取当前时间
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # 测试 1: 发送简单文本消息
    print("\n📋 测试 1: 发送文本消息")
    print("-" * 70)

    test_content = f"钉钉 Webhook 测试\n测试时间: {current_time}"

    success = await send_text_message(test_content)

    if success:
        print("✅ 测试 1 通过")
    else:
        print("❌ 测试 1 失败")

    print("\n💡 说明:")
    print("  • 成功 = Webhook 配置正确，消息可发送")
    print("  • 失败 = 请检查 access_token 是否有效或已过期")
    print()

    # 等待用户确认是否继续
    print("📌 请检查钉钉群是否收到测试消息...")
    print("=" * 70)


if __name__ == "__main__":
    main()
