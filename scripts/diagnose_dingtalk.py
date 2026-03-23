"""
钉钉API问题诊断脚本
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings
import requests

def diagnose():
    """诊断钉钉API问题"""
    settings = get_settings()

    print("=" * 60)
    print("钉钉 API 诊断报告")
    print("=" * 60)

    # 1. 检查应用配置
    print("\n【1】应用配置检查")
    print(f"App Key: {settings.dingtalk_app_key}")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")

    # 判断应用类型
    app_key = settings.dingtalk_app_key
    if app_key.startswith("ding"):
        if app_key[3:4] == "s":
            app_type = "企业内部应用 (H5/小程序)"
        elif app_key[3:4] == "z":
            app_type = "企业内部应用 (钉钉小程序)"
        else:
            app_type = "企业内部应用 (其他)"
    elif app_key.startswith("suwis"):
        app_type = "第三方企业应用"
    else:
        app_type = "未知类型"

    print(f"应用类型判断: {app_type}")

    # 2. 获取 Access Token
    print("\n【2】Access Token 获取测试")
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
            access_token = result["accessToken"]
            print(f"✅ 成功获取 Token: {access_token[:20]}...")
            print(f"   过期时间: {result.get('expireIn', 'unknown')} 秒")
        else:
            print(f"❌ 获取 Token 失败: {result}")
            return
    except Exception as e:
        print(f"❌ 获取 Token 异常: {e}")
        return

    # 3. 测试不同的 API 端点
    print("\n【3】API 端点测试")

    test_apis = [
        {
            "name": "获取数据表列表 (新版)",
            "url": f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/sheets",
            "method": "GET"
        },
        {
            "name": "获取数据表列表 (不带v1.0)",
            "url": f"https://api.dingtalk.com/org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/sheets",
            "method": "GET"
        },
        {
            "name": "插入记录 (新版)",
            "url": f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/sheets/fY79lPc/records/insert",
            "method": "POST",
            "data": {"records": [{"fields": {"标题": "测试"}}]}
        }
    ]

    headers_base = {
        "x-acs-dingtalk-access-token": access_token,
        "Content-Type": "application/json"
    }

    for api in test_apis:
        print(f"\n  测试: {api['name']}")
        print(f"  URL: {api['url']}")

        try:
            if api["method"] == "GET":
                response = requests.get(api["url"], headers=headers_base, timeout=30)
            else:
                response = requests.post(api["url"], headers=headers_base, json=api.get("data", {}), timeout=30)

            result = response.json()

            if response.status_code == 200:
                print(f"  ✅ 成功 (200)")
                print(f"  响应: {str(result)[:200]}")
            else:
                print(f"  ❌ 失败 ({response.status_code})")
                print(f"  错误: {result}")

        except Exception as e:
            print(f"  ❌ 异常: {e}")

    # 4. 诊断结论
    print("\n" + "=" * 60)
    print("【诊断结论】")
    print("=" * 60)

    print("\n⚠️  InvalidVersion 错误的可能原因：")
    print("  1. 应用类型不是'企业内部应用'")
    print("  2. 应用没有启用'新版服务端API'")
    print("  3. 缺少'AI表格应用写权限'")
    print("  4. API 版本号格式不正确")

    print("\n📝 解决建议：")
    print("  1. 登录钉钉开发者后台：https://open.dingtalk.com")
    print("  2. 检查应用类型：必须是'企业内部应用'")
    print("  3. 权限管理 → 添加权限：搜索'AI表格'")
    print("  4. 确保权限已授权给组织")
    print("  5. 检查应用是否启用了'新版服务端API'")

    print("\n🔗 相关文档：")
    print("  - 新增记录 API: https://open.dingtalk.com/document/orgapp/api-notable-insertrecords")
    print("  - 应用类型说明: https://open.dingtalk.com/document/dingstart/application-type-introduction")
    print("  - 基础概念: https://open.dingtalk.com/document/orgapp/basic-concepts")

    print("\n" + "=" * 60)

if __name__ == "__main__":
    diagnose()
