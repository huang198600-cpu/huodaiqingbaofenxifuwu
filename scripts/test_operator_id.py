# -*- coding: utf-8 -*-
"""
测试不同的 operatorId 值
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings
from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_dingtalk.notable_1_0 import models as notable_models
from alibabacloud_tea_util import models as util_models
import requests


settings = get_settings()

# 创建客户端
config = open_api_models.Config()
config.protocol = 'https'
config.region_id = 'central'
client = NotableClient(config)

# 获取 Token
response = requests.post(
    "https://api.dingtalk.com/v1.0/oauth2/accessToken",
    json={
        "appKey": settings.dingtalk_app_key,
        "appSecret": settings.dingtalk_app_secret
    },
    timeout=30
)
access_token = response.json()["accessToken"]

# 测试不同的 operatorId 值
operator_ids_to_test = [
    "me",
    "system",
    "admin",
    "0000000000",
    "",
]

# 设置请求头
insert_records_headers = notable_models.InsertRecordsHeaders()
insert_records_headers.x_acs_dingtalk_access_token = access_token

# 创建记录
records_0 = notable_models.InsertRecordsRequestRecords()
records_0.fields = {
    "标题": "测试operatorId",
    "公司名称": "测试"
}

print("=" * 60)
print("测试不同的 operatorId 值")
print("=" * 60)

for op_id in operator_ids_to_test:
    print(f"\n--- 测试 operatorId = '{op_id}' ---")

    insert_records_request = notable_models.InsertRecordsRequest(
        records=[records_0],
        operator_id=op_id
    )

    try:
        response = client.insert_records_with_options(
            settings.dingtalk_spreadsheet_base_id,
            'fY79lPc',
            insert_records_request,
            insert_records_headers,
            util_models.RuntimeOptions()
        )
        print(f"✅ 成功! 响应: {response}")
        break  # 如果成功，停止测试
    except Exception as err:
        if hasattr(err, 'code'):
            print(f"❌ 错误码: {err.code}")
            if hasattr(err, 'message'):
                print(f"   错误信息: {err.message}")
        else:
            print(f"❌ 错误: {err}")

print("\n" + "=" * 60)
