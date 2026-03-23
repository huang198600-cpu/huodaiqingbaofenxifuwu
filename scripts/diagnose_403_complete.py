#!/usr/bin/env python3
"""
钉钉403错误完整诊断脚本

诊断步骤：
1. 检查应用Token是否正常
2. 检查表格是否存在
3. 检查operatorId对应的用户信息
4. 提供解决方案
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from src.config import get_settings

def diagnose():
    """完整诊断403错误"""
    settings = get_settings()

    print("=" * 70)
    print("🔍 钉钉AI表格 403错误完整诊断")
    print("=" * 70)

    # 1. 检查应用配置
    print("\n【1】应用配置检查")
    print(f"App Key: {settings.dingtalk_app_key}")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")
    print(f"Sheet ID: {settings.dingtalk_sheet_id_or_name}")
    print(f"Operator ID: {settings.dingtalk_operator_id}")

    # 2. 获取Token
    print("\n【2】Token获取测试")
    try:
        response = requests.post(
            "https://api.dingtalk.com/v1.0/oauth2/accessToken",
            json={
                "appKey": settings.dingtalk_app_key,
                "appSecret": settings.dingtalk_app_secret
            },
            timeout=30
        )
        result = response.json()

        if "accessToken" in result:
            token = result["accessToken"]
            print(f"✅ Token获取成功: {token[:20]}...")
        else:
            print(f"❌ Token获取失败: {result}")
            return
    except Exception as e:
        print(f"❌ Token请求异常: {e}")
        return

    # 3. 检查operatorId对应的用户信息（使用旧版API）
    print("\n【3】Operator ID 验证")
    print(f"当前 Operator ID: {settings.dingtalk_operator_id}")
    print("提示：Operator ID 必须是表格的协作者才能写入数据")

    # 使用旧版API获取用户列表
    try:
        # 先用旧版API获取token
        old_token_response = requests.get(
            "https://oapi.dingtalk.com/gettoken",
            params={
                "appkey": settings.dingtalk_app_key,
                "appsecret": settings.dingtalk_app_secret
            },
            timeout=30
        )
        old_token_data = old_token_response.json()

        if old_token_data.get("errcode") == 0:
            old_token = old_token_data["access_token"]
            print(f"✅ 旧版Token获取成功")

            # 获取部门列表
            dept_response = requests.get(
                "https://oapi.dingtalk.com/department/list",
                params={"access_token": old_token},
                timeout=30
            )
            dept_data = dept_response.json()

            if dept_data.get("errcode") == 0 and dept_data.get("department"):
                dept_id = dept_data["department"][0]["id"]
                print(f"✅ 找到部门: {dept_data['department'][0].get('name', 'Unknown')} (ID: {dept_id})")

                # 获取用户列表
                user_response = requests.get(
                    "https://oapi.dingtalk.com/user/list",
                    params={
                        "access_token": old_token,
                        "department_id": dept_id,
                        "size": 10
                    },
                    timeout=30
                )
                user_data = user_response.json()

                if user_data.get("errcode") == 0 and user_data.get("userlist"):
                    print(f"✅ 找到 {len(user_data['userlist'])} 个用户:")
                    for i, user in enumerate(user_data['userlist'][:5], 1):
                        print(f"   {i}. {user.get('name', 'Unknown')} - UnionID: {user.get('unionid', 'N/A')}")
                else:
                    print(f"❌ 获取用户列表失败: {user_data}")
            else:
                print(f"❌ 获取部门列表失败: {dept_data}")
        else:
            print(f"⚠️ 旧版API Token获取失败: {old_token_data}")

    except Exception as e:
        print(f"⚠️ 用户信息获取异常: {e}")

    # 4. 解决方案
    print("\n" + "=" * 70)
    print("【解决方案】")
    print("=" * 70)

    print("\n方案A：在钉钉开放平台配置应用权限（推荐）")
    print("-" * 70)
    print("1. 访问 https://open.dingtalk.com")
    print("2. 进入「应用开发」→「企业内部应用」")
    print(f"3. 找到应用 (AppKey: {settings.dingtalk_app_key})")
    print("4. 点击「权限管理」")
    print("5. 搜索并勾选「AI表格应用写权限」")
    print("6. 点击「版本管理与发布」→「创建新版本」→「发布」")
    print("7. 等待发布完成后重试")

    print("\n方案B：添加表格协作者")
    print("-" * 70)
    print(f"1. 打开钉钉AI表格 (BaseID: {settings.dingtalk_spreadsheet_base_id})")
    print("2. 点击右上角「协作」")
    print("3. 添加以下用户为协作者：")
    print(f"   UnionID: {settings.dingtalk_operator_id}")
    print("   （需要通过姓名或邮箱在通讯录中找到该用户）")

    print("\n方案C：使用API Explorer测试")
    print("-" * 70)
    print("1. 访问 https://open.dingtalk.com/document/development/api-notable-insertrecords")
    print("2. 点击「API Explorer」或「在线调试」")
    print("3. 填入参数测试:")
    print(f"   - baseId: {settings.dingtalk_spreadsheet_base_id}")
    print(f"   - sheetIdOrName: {settings.dingtalk_sheet_id_or_name}")
    print(f"   - operatorId: {settings.dingtalk_operator_id}")
    print("4. 如果API Explorer也失败，说明是权限配置问题")
    print("5. 如果API Explorer成功，说明权限正确，等待5分钟后重试代码")

    print("\n" + "=" * 70)
    print("诊断完成！请按照上述方案操作后重试。")
    print("=" * 70)

if __name__ == "__main__":
    diagnose()
