#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GLM API 简单测试"""
import asyncio
import httpx

GLM_API_KEY = "fa1b0e81b4b64496a567ecc587d25fe1.yUPYl2pg708hUNMC"

async def test_glm():
    """测试GLM API"""
    print("=" * 70)
    print("🧪 GLM API 测试")
    print("=" * 70)
    
    GLM_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    headers = {
        "Authorization": f"Bearer {GLM_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "glm-5",
        "messages": [
            {
                "role": "user",
                "content": "测试：请返回'测试成功'即可"
            }
        ],
        "stream": False
    }
    
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(GLM_API_URL, headers=headers, json=payload)
            print(f"状态码: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print(f"✅ 成功: {result.get('choices', [{}])[0].get('message', '测试失败')}")
            else:
                print(f"❌ 失败: {response.text}")
    except Exception as e:
        print(f"❌ 错误: {e}")

if __name__ == "__main__":
    asyncio.run(test_glm())
