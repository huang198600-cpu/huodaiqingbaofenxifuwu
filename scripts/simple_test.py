#!/usr/bin/env python3
import asyncio
import httpx
from dotenv import load_dotenv

load_dotenv()

WEBHOOK_URL = "https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13"
WEBHOOK_ACCESS_TOKEN = "db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13"

current_time_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

async def send_test():
    headers = {"Content-Type": "application/json"}
    url = f"{WEBHOOK_URL}&access_token={WEBHOOK_ACCESS_TOKEN}"
    
    msg_content = "钉钉 webhook 测试\n测试时间: " + current_time_str
    
    payload = {
        "msgtype": "text",
        "text": {
            "content": msg_content
        }
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, headers=headers, json=payload)
            print(f"状态码: {response.status_code}")
            if response.status_code == 200:
                print(f"✅ 成功！")
                return
        else:
                print(f"❌ 失败 - {response.status_code}")
    except Exception as e:
        print(f"❌ 错误: {e}")

asyncio.run(send_test())
