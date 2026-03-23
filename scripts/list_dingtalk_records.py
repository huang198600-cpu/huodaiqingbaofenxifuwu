#!/usr/bin/env python3
"""
列出钉钉表格中的所有记录（使用正确的API）
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import requests
from src.config import get_settings


def list_records_with_sdk():
    """使用SDK的方式获取记录"""
    try:
        from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
        from alibabacloud_dingtalk.notable_1_0 import models as notable_models
        from alibabacloud_tea_openapi import models as open_api_models
        from alibabacloud_tea_util import models as util_models
    except ImportError:
        print("❌ SDK未安装")
        return

    settings = get_settings()

    print("=" * 70)
    print("📋 获取钉钉表格记录")
    print("=" * 70)

    # 获取Access Token
    print("\n【获取Access Token】")
    token_url = "https://api.dingtalk.com/v1.0/oauth2/accessToken"
    token_response = requests.post(
        token_url,
        json={
            "appKey": settings.dingtalk_app_key,
            "appSecret": settings.dingtalk_app_secret
        }
    )

    if token_response.status_code != 200:
        print(f"❌ 获取Token失败")
        return

    access_token = token_response.json().get("accessToken")
    print(f"✅ Token获取成功")

    # 使用SDK查询记录
    print(f"\n【查询表格记录】")
    print(f"BASE_ID: {settings.dingtalk_spreadsheet_base_id}")
    print(f"SHEET_ID: {settings.dingtalk_sheet_id_or_name}")

    try:
        # 创建客户端
        config = open_api_models.Config()
        config.protocol = 'https'
        config.region_id = 'central'
        client = NotableClient(config)

        # 设置请求头
        headers = notable_models.QueryRecordsHeaders()
        headers.x_acs_dingtalk_access_token = access_token

        # 构建查询请求
        request = notable_models.QueryRecordsRequest(
            limit=100
        )

        # 调用查询API
        response = client.query_records_with_options(
            settings.dingtalk_spreadsheet_base_id,
            settings.dingtalk_sheet_id_or_name,
            request,
            headers,
            util_models.RuntimeOptions()
        )

        print(f"\n✅ 查询成功")
        print("=" * 70)

        # 解析响应
        if hasattr(response, 'body') and response.body:
            body = response.body
            if isinstance(body, str):
                body = json.loads(body)

            records = body.get('data', {}).get('records', [])

            print(f"\n找到 {len(records)} 条记录")
            print("=" * 70)

            if not records:
                print("⚠️  表格为空！")
            else:
                # 显示前10条记录
                for i, record in enumerate(records[:10], 1):
                    print(f"\n【记录 {i}】")
                    print(f"  ID: {record.get('recordId', 'N/A')}")

                    # 显示字段
                    if 'fields' in record:
                        fields = record['fields']
                        for key, value in fields.items():
                            if value:
                                value_str = str(value)
                                if len(value_str) > 60:
                                    value_str = value_str[:60] + "..."
                                print(f"  {key}: {value_str}")

                if len(records) > 10:
                    print(f"\n... 还有 {len(records) - 10} 条记录")

    except Exception as e:
        print(f"❌ 查询失败: {e}")
        print(f"\n提示: 可能需要使用其他API方式")

    # 提供手动检查建议
    print(f"\n" + "=" * 70)
    print("💡 如何在钉钉中查看数据")
    print("=" * 70)
    print(f"1. 打开钉钉AI表格")
    print(f"2. 确认表格URL中的 baseId = {settings.dingtalk_spreadsheet_base_id}")
    print(f"3. 切换到正确的工作表（sheetId = {settings.dingtalk_sheet_id_or_name}）")
    print(f"4. 搜索“测试公司”或“中海集装箱”等关键词")
    print(f"5. 滚动到表格底部查看最新数据")


if __name__ == "__main__":
    list_records_with_sdk()
