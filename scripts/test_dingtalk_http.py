"""
使用直接HTTP方式调用钉钉多维表格API
"""
import sys
import os
import asyncio
import requests
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings

def get_access_token():
    """获取访问令牌"""
    settings = get_settings()

    url = "https://api.dingtalk.com/v1.0/oauth2/accessToken"
    data = {
        "appKey": settings.dingtalk_app_key,
        "appSecret": settings.dingtalk_app_secret
    }

    response = requests.post(url, json=data, timeout=30)
    result = response.json()
    return result.get("accessToken")

async def test_notable_api():
    """测试多维表格API"""
    settings = get_settings()

    print("=== 调试钉钉多维表格API ===")
    print(f"App Key: {settings.dingtalk_app_key}")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")

    # 获取access token
    print("\n--- 步骤1: 获取Access Token ---")
    access_token = get_access_token()
    print(f"✅ 成功获取Access Token: {access_token[:20]}...")

    # 调用多维表格API
    print("\n--- 步骤2: 获取所有数据表 ---")

    url = f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/sheets"
    headers = {
        "x-acs-dingtalk-access-token": access_token,
        "Content-Type": "application/json"
    }

    response = requests.get(url, headers=headers, timeout=30)
    print(f"响应状态码: {response.status_code}")
    print(f"响应内容: {response.text[:500]}")

    if response.status_code == 200:
        data = response.json()
        if "sheets" in data.get("value", {}):
            sheets = data["value"]["sheets"]
            print(f"\n✅ 成功获取数据表! 数量: {len(sheets)}")
            for sheet in sheets:
                print(f"  - {sheet.get('sheetName')} (ID: {sheet.get('sheetId')})")
        else:
            print(f"\n响应数据: {data}")
    else:
        print(f"\n❌ 请求失败")

if __name__ == "__main__":
    asyncio.run(test_notable_api())
