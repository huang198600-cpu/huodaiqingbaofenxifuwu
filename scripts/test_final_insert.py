# -*- coding: utf-8 -*-
"""
使用真实的 unionid 测试插入记录
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings
from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_dingtalk.notable_1_0 import models as notable_models
from alibabacloud_tea_util import models as util_models

settings = get_settings()

# 创建客户端
config = open_api_models.Config()
config.protocol = 'https'
config.region_id = 'central'
client = NotableClient(config)

# 使用旧版 API 获取 token
import requests
response = requests.post(
    "https://oapi.dingtalk.com/gettoken",
    params={
        "appkey": settings.dingtalk_app_key,
        "appsecret": settings.dingtalk_app_secret
    },
    timeout=30
)
result = response.json()
access_token = result.get("access_token")

print("=" * 60)
print("测试插入记录 - 使用真实 unionid")
print("=" * 60)
print(f"Token: {access_token[:20]}...")
print(f"UnionID: dP6OnVOWaMzGzDaPVoawogiEiE")

# 设置请求头
insert_records_headers = notable_models.InsertRecordsHeaders()
insert_records_headers.x_acs_dingtalk_access_token = access_token

# 创建记录
records_0 = notable_models.InsertRecordsRequestRecords()
records_0.fields = {
    "标题": "测试招标 - 成功案例",
    "公司名称": "比亚迪股份有限公司",
    "行业": "automotive",
    "发布日期": "2026-02-04",
    "联系方式": "李经理 13800138000",
    "描述": "这是使用真实 unionid 成功插入的测试记录！"
}

insert_records_request = notable_models.InsertRecordsRequest(
    records=[records_0],
    operator_id='dP6OnVOWaMzGzDaPVoawogiEiE'
)

print(f"Base ID: {settings.dingtalk_spreadsheet_base_id}")
print(f"Sheet ID: fY79lPc")
print(f"记录数据: {records_0.fields}")

# 调用 API
print("\n--- 调用插入 API ---")
try:
    response = client.insert_records_with_options(
        settings.dingtalk_spreadsheet_base_id,
        'fY79lPc',
        insert_records_request,
        insert_records_headers,
        util_models.RuntimeOptions()
    )
    print("✅✅✅ 成功插入记录！ ✅✅✅")
    print(f"响应: {response}")

except Exception as err:
    print(f"❌ 错误:")
    print(f"   错误类型: {type(err).__name__}")
    if hasattr(err, 'code'):
        print(f"   错误码: {err.code}")
    if hasattr(err, 'message'):
        print(f"   错误信息: {err.message}")

print("\n" + "=" * 60)
