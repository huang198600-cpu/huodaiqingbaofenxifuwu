"""
使用正确的sheetId测试钉钉新增记录API
"""
import sys
import os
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

def test_insert_record():
    """测试新增记录"""
    settings = get_settings()

    print("=== 测试钉钉多维表格新增记录API ===")
    print(f"App Key: {settings.dingtalk_app_key}")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")
    print(f"Sheet ID: fY79lPc")

    # 获取access token
    print("\n--- 获取Access Token ---")
    access_token = get_access_token()
    print(f"✅ 成功获取Access Token: {access_token[:20]}...")

    # 新增记录
    print("\n--- 新增记录 ---")

    url = f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/sheets/fY79lPc/records/insert"

    headers = {
        "x-acs-dingtalk-access-token": access_token,
        "Content-Type": "application/json"
    }

    # 测试数据
    test_data = {
        "records": [
            {
                "fields": {
                    "标题": "测试招标 - 比亚迪物流服务",
                    "公司名称": "比亚迪股份有限公司",
                    "行业": "automotive",
                    "发布日期": "2026-02-04",
                    "联系方式": "李经理 13800138000",
                    "描述": "这是一个测试记录"
                }
            }
        ]
    }

    response = requests.post(url, headers=headers, json=test_data, timeout=30)
    print(f"响应状态码: {response.status_code}")
    print(f"响应内容: {response.text}")

    if response.status_code == 200:
        print("\n✅ 成功添加记录!")
    else:
        print(f"\n❌ 添加失败")

if __name__ == "__main__":
    test_insert_record()
