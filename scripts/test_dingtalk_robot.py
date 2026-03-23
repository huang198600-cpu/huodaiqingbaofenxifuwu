#!/usr/bin/env python3
"""
测试钉钉机器人推送

使用方法：
1. 在钉钉群中添加自定义机器人，获取webhook地址
2. 设置环境变量: export DINGTALK_ROBOT_WEBHOOK="your_webhook_url"
3. 运行测试: python scripts/test_dingtalk_robot.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime

from src.services.dingtalk_robot import DingTalkRobot
from src.models.tender import TenderInfo, SourceType, IndustryType


async def test_text_message():
    """测试文本消息"""
    print("=" * 60)
    print("📨 测试文本消息")
    print("=" * 60)

    webhook = os.getenv("DINGTALK_ROBOT_WEBHOOK")

    if not webhook:
        print("\n⚠️ 未配置 DINGTALK_ROBOT_WEBHOOK 环境变量")
        print("\n请先配置webhook地址：")
        print("1. 在钉钉群中添加自定义机器人")
        print("2. 获取webhook地址")
        print("3. 设置环境变量:")
        print("   export DINGTALK_ROBOT_WEBHOOK='your_webhook_url'")
        print("\n或者直接在运行时输入：")
        webhook = input("\n请输入webhook地址: ").strip()

        if not webhook:
            print("❌ 未输入webhook地址，跳过测试")
            return

    async with DingTalkRobot(webhook) as robot:
        # 测试文本消息
        message = f"""🚢 货代招标情报测试

这是来自企业定向监控系统的测试消息。

测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

系统正常运行中..."""

        print(f"\n正在发送文本消息...")
        result = await robot.send_text(message)

        if result["success"]:
            print("✅ 发送成功！")
        else:
            print(f"❌ 发送失败: {result['message']}")


async def test_markdown_message():
    """测试Markdown消息"""
    webhook = os.getenv("DINGTALK_ROBOT_WEBHOOK")
    if not webhook:
        print("⚠️ 未配置webhook地址，跳过Markdown测试")
        return

    print("\n" + "=" * 60)
    print("📨 测试Markdown消息")
    print("=" * 60)

    async with DingTalkRobot(webhook) as robot:
        title = "🚢 物流招标信息测试"
        content = f"""# {title}

## 系统状态
✅ 企业定向监控系统运行正常
✅ 钉钉机器人推送功能正常

## 测试数据
- 监控企业: 19家
- 本次发现: 2条
- 关键词: 供应链, 物流

## 示例招标
### 1. 隆基绿能供应链项目
- **公司**: 隆基绿能
- **行业**: 光伏
- **关键词**: supply chain
- **链接**: [查看详情](https://www.longi.com)

---
*测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""

        print(f"\n正在发送Markdown消息...")
        result = await robot.send_markdown(title, content)

        if result["success"]:
            print("✅ 发送成功！")
        else:
            print(f"❌ 发送失败: {result['message']}")


async def test_tender_push():
    """测试招标信息推送"""
    webhook = os.getenv("DINGTALK_ROBOT_WEBHOOK")
    if not webhook:
        print("⚠️ 未配置webhook地址，跳过招标推送测试")
        return

    print("\n" + "=" * 60)
    print("📨 测试招标信息推送")
    print("=" * 60)

    # 创建示例招标信息
    sample_tenders = [
        TenderInfo(
            title="隆基绿能2024年国际物流服务招标公告",
            company_name="隆基绿能",
            industry=IndustryType.PV,
            source_type=SourceType.OFFICIAL,
            source_url="https://www.longi.com/tender/2024-logistics",
            publish_date=datetime.now(),
            description="寻找国际物流服务供应商，负责光伏组件的出口运输"
        ),
        TenderInfo(
            title="比亚迪汽车海外运输服务项目",
            company_name="比亚迪汽车",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url="https://www.byd.com/procurement/2024-shipping",
            publish_date=datetime.now(),
            description="新能源汽车海运服务，欧洲方向"
        ),
    ]

    async with DingTalkRobot(webhook) as robot:
        print(f"\n正在推送 {len(sample_tenders)} 条招标信息...")
        result = await robot.send_tenders(sample_tenders)

        if result["success"]:
            print("✅ 推送成功！")
        else:
            print(f"❌ 推送失败: {result['message']}")


async def test_new_tender_alert():
    """测试新招标提醒"""
    webhook = os.getenv("DINGTALK_ROBOT_WEBHOOK")
    if not webhook:
        print("⚠️ 未配置webhook地址，跳过新招标提醒测试")
        return

    print("\n" + "=" * 60)
    print("📨 测试新招标提醒")
    print("=" * 60)

    # 创建新发现的招标
    new_tenders = [
        TenderInfo(
            title="隆基绿能欧洲航线物流服务招标",
            company_name="隆基绿能",
            industry=IndustryType.PV,
            source_type=SourceType.OFFICIAL,
            source_url="https://www.longi.com/tender/europe-shipping",
            publish_date=datetime.now(),
            description="光伏组件出口欧洲的海运服务"
        ),
    ]

    async with DingTalkRobot(webhook) as robot:
        print(f"\n正在发送新招标提醒...")
        result = await robot.send_new_tenders(new_tenders, "隆基绿能")

        if result["success"]:
            print("✅ 发送成功！")
        else:
            print(f"❌ 发送失败: {result['message']}")


async def interactive_test():
    """交互式测试"""
    print("=" * 60)
    print("🤖 钉钉机器人推送测试")
    print("=" * 60)

    webhook = os.getenv("DINGTALK_ROBOT_WEBHOOK")

    if not webhook:
        print("\n请输入钉钉机器人的webhook地址")
        print("(在钉钉群 -> 群设置 -> 智能群助手 -> 添加机器人 -> 自定义)")
        webhook = input("\nWebhook URL: ").strip()

        if not webhook:
            print("❌ 未输入webhook地址，退出")
            return

        # 临时设置环境变量
        os.environ["DINGTALK_ROBOT_WEBHOOK"] = webhook

    print("\n选择测试类型:")
    print("1. 文本消息")
    print("2. Markdown消息")
    print("3. 招标信息推送")
    print("4. 新招标提醒")
    print("5. 全部测试")

    choice = input("\n请选择 (1-5): ").strip()

    if choice == "1":
        await test_text_message()
    elif choice == "2":
        await test_markdown_message()
    elif choice == "3":
        await test_tender_push()
    elif choice == "4":
        await test_new_tender_alert()
    elif choice == "5":
        await test_text_message()
        await test_markdown_message()
        await test_tender_push()
        await test_new_tender_alert()
    else:
        print("❌ 无效选择")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="测试钉钉机器人推送")
    parser.add_argument(
        "--webhook",
        help="钉钉机器人webhook地址"
    )
    parser.add_argument(
        "--mode",
        choices=["text", "markdown", "tender", "new", "all", "interactive"],
        default="interactive",
        help="测试模式"
    )

    args = parser.parse_args()

    # 如果提供了webhook参数，设置环境变量
    if args.webhook:
        os.environ["DINGTALK_ROBOT_WEBHOOK"] = args.webhook

    if args.mode == "interactive":
        asyncio.run(interactive_test())
    elif args.mode == "text":
        asyncio.run(test_text_message())
    elif args.mode == "markdown":
        asyncio.run(test_markdown_message())
    elif args.mode == "tender":
        asyncio.run(test_tender_push())
    elif args.mode == "new":
        asyncio.run(test_new_tender_alert())
    elif args.mode == "all":
        async def run_all():
            await test_text_message()
            await test_markdown_message()
            await test_tender_push()
            await test_new_tender_alert()
        asyncio.run(run_all())
