#!/usr/bin/env python3
"""
清空钉钉AI表格并重新导入所有数据
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import TenderInfo, SourceType, IndustryType
from src.services.publisher import DingTalkPublisher
from sqlalchemy import select
from alibabacloud_dingtalk.notable_1_0.client import Client as NotableClient
from alibabacloud_dingtalk.notable_1_0 import models as notable_models
from alibabacloud_tea_openapi import models as open_api_models
from alibabacloud_tea_util import models as util_models
import requests
from src.config import get_settings


def clear_all_records():
    """清空表格中的所有记录"""
    settings = get_settings()

    print("\n【步骤1】清空钉钉表格...")

    # 获取token
    response = requests.post(
        "https://api.dingtalk.com/v1.0/oauth2/accessToken",
        json={"appKey": settings.dingtalk_app_key, "appSecret": settings.dingtalk_app_secret},
        timeout=30
    )
    token = response.json()["accessToken"]

    # 创建客户端
    config = open_api_models.Config()
    config.protocol = 'https'
    config.region_id = 'central'
    client = NotableClient(config)

    headers = notable_models.DeleteRecordsHeaders()
    headers.x_acs_dingtalk_access_token = token

    # 删除所有记录（需要提供record_ids，这里使用全删除模式）
    try:
        # 尝试使用删除所有记录的方式
        request = notable_models.DeleteRecordsRequest(
            operator_id=settings.dingtalk_operator_id,
            delete_all=True  # 尝试删除所有
        )

        response = client.delete_records_with_options(
            settings.dingtalk_spreadsheet_base_id,
            settings.dingtalk_sheet_id_or_name,
            request,
            headers,
            util_models.RuntimeOptions()
        )
        print("   ✅ 表格已清空")
        return True
    except Exception as e:
        error = str(e)
        if "delete_all" in error.lower() or "not supported" in error.lower():
            print("   ⚠️  API不支持delete_all参数")
            print("   💡 请手动在钉钉表格中删除所有数据，然后按回车继续...")
            input()
        else:
            print(f"   ❌ 清空失败: {error[:150]}")
            print("   💡 请手动在钉钉表格中删除所有数据，然后按回车继续...")
            input()

    return True


async def import_tenders_to_dingtalk(batch_size: int = 10):
    """批量导入招标数据到钉钉AI表格

    Args:
        batch_size: 每批导入的数量
    """
    print("\n【步骤2】查询数据库...")

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(TenderTable))
        db_tenders = result.scalars().all()

    print(f"   ✅ 找到 {len(db_tenders)} 条招标记录")

    if not db_tenders:
        print("   ⚠️  没有数据需要导入")
        return

    print("\n【步骤3】转换数据格式...")
    tenders = []
    for db_tender in db_tenders:
        try:
            tender = TenderInfo(
                title=db_tender.title,
                company_name=db_tender.company_name,
                industry=IndustryType(db_tender.industry),
                source_type=SourceType(db_tender.source_type),
                publish_date=db_tender.publish_date,
                deadline=db_tender.deadline,
                description=db_tender.description,
                contact_info=db_tender.contact_info,
                source_url=db_tender.source_url
            )
            tenders.append(tender)
        except Exception as e:
            print(f"   ⚠️  跳过无效记录: {db_tender.title} - {e}")

    print(f"   ✅ 成功转换 {len(tenders)} 条记录")

    print("\n【步骤4】开始批量导入...")
    print(f"   每批 {batch_size} 条记录")

    publisher = DingTalkPublisher()

    success_count = 0
    failed_count = 0
    total_batches = (len(tenders) + batch_size - 1) // batch_size

    for i in range(0, len(tenders), batch_size):
        batch = tenders[i:i + batch_size]
        batch_num = i // batch_size + 1

        print(f"\n   批次 {batch_num}/{total_batches} ({len(batch)} 条记录)...")

        try:
            result = publisher.publish_tenders_sync(batch)

            if result["success"]:
                success_count += result["count"]
                print(f"   ✅ 成功导入 {result['count']} 条")
            else:
                failed_count += len(batch)
                print(f"   ❌ 导入失败: {result['message']}")
        except Exception as e:
            failed_count += len(batch)
            print(f"   ❌ 导入异常: {e}")

    # 总结
    print("\n" + "=" * 70)
    print("【导入完成】")
    print("=" * 70)
    print(f"总计: {len(tenders)} 条记录")
    print(f"成功: {success_count} 条")
    print(f"失败: {failed_count} 条")
    print("=" * 70)


async def main():
    """主函数"""
    print("=" * 70)
    print("🗑️  清空并重新导入数据到钉钉AI表格")
    print("=" * 70)

    # 步骤1：清空表格
    clear_all_records()

    # 步骤2：重新导入
    await import_tenders_to_dingtalk(batch_size=10)


if __name__ == "__main__":
    asyncio.run(main())
