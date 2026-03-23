#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""钉钉 Webhook 简单测试"""
import asyncio
import httpx

WEBHOOK_URL = "https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13"

async def test_webhook():
    """测试钉钉 Webhook"""
    print("=" * 70)
    print("📤 钉钉 Webhook 简单测试")
    print("=" * 70)

    # 简单的文本消息（必须包含关键词"公司"）
    message = {
        "msgtype": "text",
        "text": {
            "content": "【公司通知】钉钉机器人推送测试 - " + str(__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M'))
        }
    }

    print(f"📋 准备发送消息...")
    print(f"   Webhook URL: {WEBHOOK_URL}")
    print(f"   消息内容: {message['text']['content']}")

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(WEBHOOK_URL, json=message)

            print(f"   状态码: {response.status_code}")

            if response.status_code == 200:
                print(f"✅ 发送成功！")
                try:
                    result = response.json()
                    print(f"   响应: {result}")
                except:
                    print(f"   响应内容: {response.text[:200]}")
            else:
                print(f"❌ HTTP 错误: {response.status_code}")
                if response.text:
                    print(f"   错误详情: {response.text[:200]}")

    except asyncio.TimeoutError:
        print("❌ 请求超时")
    except Exception as e:
        print(f"❌ 发生错误: {e}")

    print("\n" + "=" * 70)
    print("\n💡 说明:")
    print("  • 成功 = Webhook 配置正确，消息可发送")
    print("  • 失败 = Webhook URL 错误或 access_token 过期")
    print("  • 请检查钉钉群是否收到测试消息")


if __name__ == "__main__":
    asyncio.run(test_webhook())
