#!/usr/bin/env python3
"""
验证钉钉应用权限配置

使用方法：
1. 在钉钉开放平台配置权限并发布应用
2. 等待2-5分钟
3. 运行此脚本验证
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings

try:
    from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
    from alibabacloud_dingtalk.notable_1_0 import models as notable_models
    from alibabacloud_tea_openapi import models as open_api_models
    from alibabacloud_tea_util import models as util_models
    import requests
    SDK_AVAILABLE = True
except ImportError as e:
    SDK_AVAILABLE = False
    SDK_ERROR = str(e)


def verify_permission():
    """验证权限配置"""
    settings = get_settings()

    print("=" * 70)
    print("🔍 钉钉应用权限验证")
    print("=" * 70)

    # 检查SDK
    if not SDK_AVAILABLE:
        print(f"❌ SDK未安装: {SDK_ERROR}")
        print("请运行: pip install alibabacloud-dingtalk")
        return False

    print(f"\n【配置信息】")
    print(f"App Key: {settings.dingtalk_app_key}")
    print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")
    print(f"Sheet ID: {settings.dingtalk_sheet_id_or_name}")
    print(f"Operator ID: {settings.dingtalk_operator_id}")

    # 1. 获取Token
    print(f"\n【1】Token获取")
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
            return False
    except Exception as e:
        print(f"❌ Token请求异常: {e}")
        return False

    # 2. 创建SDK客户端
    print(f"\n【2】SDK客户端")
    try:
        config = open_api_models.Config()
        config.protocol = 'https'
        config.region_id = 'central'
        client = NotableClient(config)
        print(f"✅ SDK客户端创建成功")
    except Exception as e:
        print(f"❌ SDK客户端创建失败: {e}")
        return False

    # 3. 测试插入记录
    print(f"\n【3】权限验证（插入测试记录）")
    try:
        headers = notable_models.InsertRecordsHeaders()
        headers.x_acs_dingtalk_access_token = token

        record = notable_models.InsertRecordsRequestRecords()
        record.fields = {
            "标题": "权限验证测试",
            "公司名称": "测试公司",
            "行业": "automotive",
            "发布日期": "2026-02-05",
            "描述": "这是权限验证测试记录"
        }

        request = notable_models.InsertRecordsRequest(
            records=[record],
            operator_id=settings.dingtalk_operator_id
        )

        response = client.insert_records_with_options(
            settings.dingtalk_spreadsheet_base_id,
            settings.dingtalk_sheet_id_or_name,
            request,
            headers,
            util_models.RuntimeOptions()
        )

        print(f"✅ 权限验证成功！")
        print(f"✅ 测试记录已插入到钉钉表格")
        return True

    except Exception as e:
        error_str = str(e)
        print(f"❌ 权限验证失败")

        # 解析错误信息
        if "forbidden.operationIllegal" in error_str or "permission deny" in error_str:
            print(f"\n📋 错误分析：")
            print(f"   错误码: forbidden.operationIllegal")
            print(f"   错误信息: permission deny")
            print(f"\n🔧 可能的原因：")
            print(f"   1. 应用未添加「AI表格应用写权限」")
            print(f"   2. 应用未发布（权限修改后必须重新发布）")
            print(f"   3. 发布后时间太短，权限尚未生效（请等待2-5分钟）")
            print(f"   4. OperatorID不是表格的协作者")
            print(f"\n💡 解决建议：")
            print(f"   请参考「权限配置详细步骤.md」重新检查配置")

        elif "MissingoperatorId" in error_str:
            print(f"\n📋 错误分析：")
            print(f"   缺少 operatorId 参数")
            print(f"\n🔧 解决建议：")
            print(f"   请在 .env 文件中配置 DINGTALK_OPERATOR_ID")

        else:
            print(f"\n📋 错误信息：")
            print(f"   {error_str[:200]}")

        return False


if __name__ == "__main__":
    print("\n请确保：")
    print("1. 已在钉钉开放平台添加「AI表格应用写权限」")
    print("2. 已发布应用（权限修改后必须重新发布）")
    print("3. 已等待2-5分钟让权限生效")
    print("\n按回车键开始验证...")
    input()

    success = verify_permission()

    print("\n" + "=" * 70)
    if success:
        print("✅ 验证通过！权限配置正确。")
        print("\n下一步：")
        print("  运行推送脚本：python scripts/publish_to_dingtalk.py")
    else:
        print("❌ 验证失败！请检查权限配置。")
        print("\n详细步骤请参考：")
        print("  docs/权限配置详细步骤.md")
    print("=" * 70)
