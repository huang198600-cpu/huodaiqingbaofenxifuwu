#!/usr/bin/env python3
"""
自动检测钉钉AI表格的字段名

通过尝试插入记录，从错误响应中提取正确的字段名
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings
import re

try:
    from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
    from alibabacloud_dingtalk.notable_1_0 import models as notable_models
    from alibabacloud_tea_openapi import models as open_api_models
    from alibabacloud_tea_util import models as util_models
    import requests
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False


def detect_fields():
    """检测表格字段"""
    settings = get_settings()

    if not SDK_AVAILABLE:
        print("❌ SDK未安装")
        return None

    print("=" * 70)
    print("🔍 自动检测钉钉AI表格字段名")
    print("=" * 70)
    print(f"\nBase ID: {settings.dingtalk_spreadsheet_base_id}")
    print(f"Sheet ID: {settings.dingtalk_sheet_id_or_name}")
    print(f"Operator: {settings.dingtalk_operator_id}")

    # 获取token
    print("\n【1】获取Token...")
    try:
        response = requests.post(
            "https://api.dingtalk.com/v1.0/oauth2/accessToken",
            json={
                "appKey": settings.dingtalk_app_key,
                "appSecret": settings.dingtalk_app_secret
            },
            timeout=30
        )
        token = response.json()["accessToken"]
        print("✅ Token获取成功")
    except Exception as e:
        print(f"❌ Token获取失败: {e}")
        return None

    # 创建客户端
    print("\n【2】创建SDK客户端...")
    try:
        config = open_api_models.Config()
        config.protocol = 'https'
        config.region_id = 'central'
        client = NotableClient(config)
        print("✅ 客户端创建成功")
    except Exception as e:
        print(f"❌ 客户端创建失败: {e}")
        return None

    # 设置请求头
    headers = notable_models.InsertRecordsHeaders()
    headers.x_acs_dingtalk_access_token = token

    # 方法1：尝试用不同字段名插入，看哪些不存在
    print("\n【3】检测字段名...")

    # 常见的中文字段名
    common_fields = [
        "标题", "title", "Title",
        "公司名称", "公司", "company", "CompanyName",
        "行业", "industry", "Industry",
        "发布日期", "日期", "publish_date", "PublishDate",
        "截止日期", "deadline", "Deadline",
        "描述", "description", "Description",
        "联系方式", "联系", "contact", "ContactInfo",
        "来源URL", "url", "source_url", "SourceUrl",
        "数据源", "source", "SourceType",
    ]

    # 先尝试一个空的record看看会返回什么
    print("\n  方法A: 尝试空记录...")
    try:
        record = notable_models.InsertRecordsRequestRecords()
        record.fields = {}
        request = notable_models.InsertRecordsRequest(
            records=[record],
            operator_id=settings.dingtalk_operator_id
        )
        client.insert_records_with_options(
            settings.dingtalk_spreadsheet_base_id,
            settings.dingtalk_sheet_id_or_name,
            request,
            headers,
            util_models.RuntimeOptions()
        )
        print("  ⚠️ 空记录成功，可能表格允许空字段")
    except Exception as e:
        error = str(e)
        # 从错误中提取信息
        if "fail to find field" in error:
            print(f"  📋 发现错误信息中提到字段不存在")
        # 打印完整错误看看有没有有用信息
        if len(error) < 500:
            print(f"  错误: {error}")

    # 方法2：逐个尝试字段
    print("\n  方法B: 逐个测试字段...")
    valid_fields = []
    invalid_fields = []

    for field_name in common_fields:
        try:
            record = notable_models.InsertRecordsRequestRecords()
            record.fields = {field_name: "测试值"}
            request = notable_models.InsertRecordsRequest(
                records=[record],
                operator_id=settings.dingtalk_operator_id
            )
            client.insert_records_with_options(
                settings.dingtalk_spreadsheet_base_id,
                settings.dingtalk_sheet_id_or_name,
                request,
                headers,
                util_models.RuntimeOptions()
            )
            # 如果成功，说明字段存在
            valid_fields.append(field_name)
            print(f"  ✅ 字段存在: {field_name}")
            break  # 找到一个有效的就够了
        except Exception as e:
            error = str(e)
            if "fail to find field" in error:
                invalid_fields.append(field_name)
                print(f"  ❌ 字段不存在: {field_name}")
            elif "invalidRequest" in error and "notFound" not in error:
                # 可能是其他验证错误（比如必填字段），字段可能存在
                valid_fields.append(field_name)
                print(f"  ⚠️ 字段可能存在: {field_name}")
            else:
                print(f"  ? 未知错误: {field_name} - {error[:80]}")

    # 方法3：尝试用SDK获取表格信息（带operator_id）
    print("\n  方法C: 使用GetSheet API...")
    try:
        # 尝试获取表格schema
        import httpx
        url = f"https://api.dingtalk.com/v1.0/org/apps/spreadsheets/{settings.dingtalk_spreadsheet_base_id}/sheets/{settings.dingtalk_sheet_id_or_name}"

        # 使用httpx发送请求，尝试添加operator_id到query
        with httpx.Client(timeout=30) as http_client:
            response = http_client.get(
                url,
                headers={
                    "x-acs-dingtalk-access-token": token,
                    "Content-Type": "application/json"
                },
                params={"operator_id": settings.dingtalk_operator_id}
            )

            if response.status_code == 200:
                data = response.json()
                if "columns" in data:
                    print(f"  ✅ 获取到字段列表!")
                    field_names = [col["columnName"] for col in data["columns"]]
                    print(f"  📋 字段: {', '.join(field_names)}")
                    return field_names
            else:
                print(f"  ❌ GetSheet失败: {response.status_code}")
    except Exception as e:
        print(f"  ❌ GetSheet异常: {e}")

    # 总结
    print("\n" + "=" * 70)
    print("【检测结果】")
    print("=" * 70)

    if valid_fields:
        print(f"\n✅ 确认存在的字段:")
        for f in valid_fields:
            print(f"   - {f}")
    else:
        print("\n⚠️ 未确认任何有效字段")

    if invalid_fields:
        print(f"\n❌ 不存在的字段:")
        for f in invalid_fields[:10]:  # 只显示前10个
            print(f"   - {f}")

    print("\n💡 建议:")
    print("1. 如果以上检测失败，请手动在钉钉AI表格中查看列名")
    print("2. 或者使用API Explorer测试: https://open.dingtalk.com/document/development/api-notable-insertrecords")

    return valid_fields if valid_fields else None


if __name__ == "__main__":
    fields = detect_fields()

    if fields:
        print(f"\n✅ 检测完成! 发现有效字段: {fields}")
    else:
        print("\n❌ 未能自动检测到字段，请手动配置")
