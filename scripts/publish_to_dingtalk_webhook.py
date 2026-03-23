"""
使用钉钉机器人Webhook推送招标信息

适用于无法直接调用钉钉API的场景
"""
import asyncio
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable
from src.models.tender import IndustryType, SourceType
from src.services.dingtalk_webhook import DingTalkWebhookPublisher
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 从环境变量读取 webhook 地址
WEBHOOK_URL = os.getenv('DINGTALK_WEBHOOK_URL')

if not WEBHOOK_URL:
    print("❌ 未配置 DINGTALK_WEBHOOK_URL 环境变量")
    print("获取方式：钉钉群 -> 群设置 -> 智能群助手 -> 添加机器人 -> 自定义")
    print("请在 .env 文件中添加：DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=YOUR_TOKEN")
    sys.exit(1)

async def publish_unprocessed_tenders():
    """推送未处理的招标信息到钉钉群聊"""
    async with AsyncSessionLocal() as session:
        stmt = select(TenderTable).where(
            TenderTable.is_processed == False
        ).order_by(
            TenderTable.publish_date.desc()
        ).limit(10)  # 限制一次最多推送10条

        result = await session.execute(stmt)
        tenders = result.scalars().all()

        if not tenders:
            print("没有需要推送的数据")
            return

        print(f"找到 {len(tenders)} 条未推送数据")

        # 转换为字典格式
        tender_dicts = []
        for t in tenders:
            tender_dict = {
                'title': t.title,
                'company_name': t.company_name,
                'industry': t.industry,
                'source_type': t.source_type,
                'publish_date': t.publish_date.strftime("%Y-%m-%d") if t.publish_date else "",
                'deadline': t.deadline.strftime("%Y-%m-%d") if t.deadline else None,
                'description': t.description,
                'contact_info': t.contact_info,
                'source_url': t.source_url
            }
            tender_dicts.append(tender_dict)

        publisher = DingTalkWebhookPublisher(webhook_url=WEBHOOK_URL)
        try:
            success = await publisher.send_tender_message(tender_dicts)

            if success:
                # 标记为已处理
                for tender in tenders:
                    tender.is_processed = True
                await session.commit()
                print(f"✅ 成功推送并标记 {len(tenders)} 条数据")
            else:
                print("❌ 推送失败")
        finally:
            await publisher.close()

async def send_test_message():
    """发送测试消息"""
    publisher = DingTalkWebhookPublisher(webhook_url=WEBHOOK_URL)

    test_tenders = [{
        'title': '【测试】比亚迪2024年度物流服务招标',
        'company_name': '比亚迪股份有限公司',
        'industry': 'automotive',
        'source_type': 'manual',
        'publish_date': '2026-02-04',
        'deadline': '2026-03-01',
        'description': '这是一个测试招标信息，用于验证webhook配置是否正确',
        'contact_info': '采购部 李经理 0755-89888888',
        'source_url': 'https://example.com/test'
    }]

    try:
        success = await publisher.send_tender_message(test_tenders)
        if success:
            print("✅ 测试消息发送成功！")
        else:
            print("❌ 测试消息发送失败")
    finally:
        await publisher.close()

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='推送招标信息到钉钉群聊')
    parser.add_argument('--test', action='store_true', help='发送测试消息')
    args = parser.parse_args()

    if args.test:
        print("发送测试消息...")
        asyncio.run(send_test_message())
    else:
        print("推送未处理的招标信息...")
        asyncio.run(publish_unprocessed_tenders())
