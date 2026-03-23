#!/usr/bin/env python3
"""
使用正确的参数测试插入记录
"""
import requests
import json

# 配置
TOKEN = "1947c2a1d3a63fb9ad243147b2593f13"
BASE_ID = "P7QG4Yx2Jp66oLwzHeNNd5oAW9dEq3XD"
SHEET_ID = "fY79lPc"
OPERATOR_ID = "dP6OnVOWaMzGzDaPVoawogiEiE"

print("=" * 60)
print("测试钉钉 AI 表格插入记录")
print("=" * 60)
print(f"Token: {TOKEN[:20]}...")
print(f"Base ID: {BASE_ID}")
print(f"Sheet ID: {SHEET_ID}")
print(f"Operator ID: {OPERATOR_ID}")
print()

# 准备数据
url = f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{BASE_ID}/sheets/{SHEET_ID}/records/insert"
headers = {
    "x-acs-dingtalk-access-token": TOKEN,
    "Content-Type": "application/json"
}
data = {
    "operatorId": OPERATOR_ID,
    "records": [
        {
            "fields": {
                "标题": "测试招标 - 最终验证",
                "公司名称": "比亚迪股份有限公司",
                "行业": "automotive",
                "发布日期": "2026-02-04",
                "联系方式": "李经理 13800138000",
                "描述": "这是使用正确参数的最终测试"
            }
        }
    ]
}

print("请求数据:")
print(json.dumps(data, indent=2, ensure_ascii=False))
print()
print(f"URL: {url}")
print()

# 发送请求
print("发送请求...")
response = requests.post(url, headers=headers, json=data, timeout=30)

print(f"响应状态码: {response.status_code}")
print(f"响应内容:")
print(response.text)

# 解析响应
if response.status_code == 200:
    result = response.json()
    print("\n✅✅✅ 成功插入记录！ ✅✅✅")
    print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
else:
    print(f"\n❌ 插入失败")
    try:
        error = response.json()
        print(f"错误: {json.dumps(error, indent=2, ensure_ascii=False)}")
    except:
        print(f"响应: {response.text}")

print("\n" + "=" * 60)
