# -*- coding: utf-8 -*-
"""
使用钉钉官方示例代码测试 - notable_1_0
"""
import sys
import os
import asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import get_settings
from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_dingtalk.notable_1_0 import models as notable_models
from alibabacloud_tea_util import models as util_models
from alibabacloud_tea_util.client import Client as UtilClient
import requests


class DingTalkTester:
    def __init__(self):
        self.settings = get_settings()

    def create_client(self) -> NotableClient:
        """使用 Token 初始化客户端"""
        config = open_api_models.Config()
        config.protocol = 'https'
        config.region_id = 'central'
        return NotableClient(config)

    def get_access_token(self) -> str:
        """获取访问令牌"""
        response = requests.post(
            "https://api.dingtalk.com/v1.0/oauth2/accessToken",
            json={
                "appKey": self.settings.dingtalk_app_key,
                "appSecret": self.settings.dingtalk_app_secret
            },
            timeout=30
        )
        result = response.json()
        return result.get("accessToken")

    def test_insert_sync(self):
        """同步方式测试插入记录"""
        print("=" * 60)
        print("使用钉钉官方 SDK (notable_1_0) 测试 - 同步方式")
        print("=" * 60)

        client = self.create_client()

        # 获取 Token
        print("\n--- 获取 Access Token ---")
        access_token = self.get_access_token()
        print(f"✅ Token: {access_token[:20]}...")

        # 设置请求头
        insert_records_headers = notable_models.InsertRecordsHeaders()
        insert_records_headers.x_acs_dingtalk_access_token = access_token

        # 创建记录
        print("\n--- 准备插入数据 ---")
        records_0 = notable_models.InsertRecordsRequestRecords()
        records_0.fields = {
            "标题": "测试招标 - 官方SDK同步",
            "公司名称": "比亚迪股份有限公司",
            "行业": "automotive",
            "发布日期": "2026-02-04",
            "联系方式": "李经理 13800138000",
            "描述": "这是使用官方SDK notable_1_0 插入的测试记录"
        }

        insert_records_request = notable_models.InsertRecordsRequest(
            records=[records_0],
            operator_id='dP6OnVOWaMzGzDaPVoawogiEiE'
        )

        print(f"Base ID: {self.settings.dingtalk_spreadsheet_base_id}")
        print(f"Sheet ID: fY79lPc")
        print(f"记录数据: {records_0.fields}")

        # 调用 API
        print("\n--- 调用插入 API ---")
        try:
            response = client.insert_records_with_options(
                self.settings.dingtalk_spreadsheet_base_id,
                'fY79lPc',
                insert_records_request,
                insert_records_headers,
                util_models.RuntimeOptions()
            )

            print(f"✅ 成功!")
            print(f"响应: {response}")

        except Exception as err:
            print(f"❌ 发生错误:")
            print(f"   错误类型: {type(err).__name__}")
            print(f"   错误信息: {err}")

            if hasattr(err, 'code'):
                print(f"   错误码: {err.code}")
            if hasattr(err, 'message'):
                print(f"   错误描述: {err.message}")

        print("\n" + "=" * 60)

    async def test_insert_async(self):
        """异步方式测试插入记录"""
        print("=" * 60)
        print("使用钉钉官方 SDK (notable_1_0) 测试 - 异步方式")
        print("=" * 60)

        client = self.create_client()

        # 获取 Token
        print("\n--- 获取 Access Token ---")
        access_token = self.get_access_token()
        print(f"✅ Token: {access_token[:20]}...")

        # 设置请求头
        insert_records_headers = notable_models.InsertRecordsHeaders()
        insert_records_headers.x_acs_dingtalk_access_token = access_token

        # 创建记录
        print("\n--- 准备插入数据 ---")
        records_0 = notable_models.InsertRecordsRequestRecords()
        records_0.fields = {
            "标题": "测试招标 - 官方SDK异步",
            "公司名称": "比亚迪股份有限公司",
            "行业": "automotive",
            "发布日期": "2026-02-04",
            "联系方式": "李经理 13800138000",
            "描述": "这是使用官方SDK notable_1_0 异步插入的测试记录"
        }

        insert_records_request = notable_models.InsertRecordsRequest(
            records=[records_0],
            operator_id='dP6OnVOWaMzGzDaPVoawogiEiE'
        )

        print(f"Base ID: {self.settings.dingtalk_spreadsheet_base_id}")
        print(f"Sheet ID: fY79lPc")
        print(f"记录数据: {records_0.fields}")

        # 调用 API
        print("\n--- 调用插入 API ---")
        try:
            response = await client.insert_records_with_options_async(
                self.settings.dingtalk_spreadsheet_base_id,
                'fY79lPc',
                insert_records_request,
                insert_records_headers,
                util_models.RuntimeOptions()
            )

            print(f"✅ 成功!")
            print(f"响应: {response}")

        except Exception as err:
            print(f"❌ 发生错误:")
            print(f"   错误类型: {type(err).__name__}")
            print(f"   错误信息: {err}")

            if hasattr(err, 'code'):
                print(f"   错误码: {err.code}")
            if hasattr(err, 'message'):
                print(f"   错误描述: {err.message}")

        print("\n" + "=" * 60)


if __name__ == '__main__':
    tester = DingTalkTester()

    # 测试同步方式
    tester.test_insert_sync()

    # 测试异步方式
    # asyncio.run(tester.test_insert_async())
