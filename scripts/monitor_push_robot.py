#!/usr/bin/env python3
"""
企业监控 + 钉钉机器人推送

监控目标企业，发现新招标后立即推送到钉钉群机器人

使用方法：
# 设置webhook地址
export DINGTALK_ROBOT_WEBHOOK="your_webhook_url"

# 运行监控并推送
python scripts/monitor_push_robot.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime

from src.collectors.enterprise_monitor import EnterpriseMonitor
from src.services.dingtalk_robot import DingTalkRobot


async def monitor_and_push():
    """监控并推送到钉钉机器人"""
    webhook = os.getenv("DINGTALK_ROBOT_WEBHOOK")

    if not webhook:
        print("=" * 60)
        print("⚠️ 未配置钉钉机器人webhook地址")
        print("=" * 60)
        print("\n请先配置webhook地址：")
        print("\n1. 在钉钉群中添加自定义机器人：")
        print("   - 打开钉钉群")
        print("   - 点击群设置 -> 智能群助手")
        print("   - 添加机器人 -> 自定义")
        print("   - 设置机器人名称和安全设置")
        print("   - 复制webhook地址")
        print("\n2. 设置环境变量：")
        print("   export DINGTALK_ROBOT_WEBHOOK='your_webhook_url'")
        print("\n3. 或者直接在下方输入：")

        webhook = input("\n请输入webhook地址: ").strip()

        if not webhook:
            print("\n❌ 未配置webhook地址，退出")
            return

        os.environ["DINGTALK_ROBOT_WEBHOOK"] = webhook

    print("=" * 60)
    print("🔍 企业监控 + 钉钉机器人推送")
    print("=" * 60)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # 创建监控器
    monitor = EnterpriseMonitor()

    # 运行监控
    print("\n【第1步】开始监控企业...")
    print("-" * 60)

    results = await monitor.monitor_all(max_pages=3)

    # 收集新发现的物流招标
    new_tenders = []
    for result in results:
        new_tenders.extend(result.new_tenders)

    print(f"\n【监控结果】")
    print(f"监控企业: {len(results)}")
    print(f"新发现: {len(new_tenders)} 条")

    # 推送到钉钉
    if new_tenders:
        print("\n【第2步】推送到钉钉机器人...")
        print("-" * 60)

        async with DingTalkRobot() as robot:
            # 按企业分组推送
            from collections import defaultdict
            by_enterprise = defaultdict(list)

            for tender in new_tenders:
                by_enterprise[tender.company_name].append(tender)

            print(f"\n准备推送 {len(by_enterprise)} 个企业的新招标...")

            success_count = 0
            failed_count = 0

            for enterprise, tenders in by_enterprise.items():
                print(f"\n📤 推送 {enterprise} 的 {len(tenders)} 条招标...")

                result = await robot.send_new_tenders(tenders, enterprise)

                if result["success"]:
                    print(f"   ✅ 推送成功")
                    success_count += 1
                else:
                    print(f"   ❌ 推送失败: {result['message']}")
                    failed_count += 1

            # 发送汇总
            print(f"\n📊 推送汇总:")
            print(f"   成功: {success_count} 个企业")
            print(f"   失败: {failed_count} 个企业")

            # 发送总结消息
            summary = f"""🎉 企业定向监控完成

**监控时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}

**监控结果**:
- 监控企业: {len(results)} 家
- 新发现招标: {len(new_tenders)} 条
- 推送成功: {success_count} 个企业

💡 建议尽快联系，争取商机！"""

            await robot.send_text(summary)

    else:
        print("\n【第2步】无新发现，跳过推送")
        print("-" * 60)

        # 仍然发送一个状态消息
        async with DingTalkRobot() as robot:
            total_logistics = sum(r.logistics_tenders for r in results)

            if total_logistics > 0:
                message = f"""📊 企业定向监控报告

**监控时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}

**监控结果**:
- 监控企业: {len(results)} 家
- 物流相关招标: {total_logistics} 条
- 新发现: 0 条（全部为历史记录）

💡 继续保持监控，有新招标会及时通知！"""

                await robot.send_text(message)

    print("\n" + "=" * 60)
    print(f"完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)


async def quick_monitor_push():
    """快速监控并推送"""
    webhook = os.getenv("DINGTALK_ROBOT_WEBHOOK")

    if not webhook:
        print("⚠️ 未配置 DINGTALK_ROBOT_WEBHOOK 环境变量")
        webhook = input("请输入webhook地址: ").strip()

        if not webhook:
            return

        os.environ["DINGTALK_ROBOT_WEBHOOK"] = webhook

    print("🚀 快速监控模式...")

    monitor = EnterpriseMonitor()
    results = await monitor.monitor_all(max_pages=2)

    new_tenders = []
    for result in results:
        new_tenders.extend(result.new_tenders)

    if new_tenders:
        async with DingTalkRobot() as robot:
            await robot.send_new_tenders(new_tenders)
            print(f"✅ 已推送 {len(new_tenders)} 条新招标")
    else:
        print("⏳ 无新发现")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="监控并推送到钉钉机器人")
    parser.add_argument(
        "--quick",
        action="store_true",
        help="快速监控模式"
    )
    parser.add_argument(
        "--webhook",
        help="钉钉机器人webhook地址"
    )

    args = parser.parse_args()

    # 如果提供了webhook参数
    if args.webhook:
        os.environ["DINGTALK_ROBOT_WEBHOOK"] = args.webhook

    if args.quick:
        asyncio.run(quick_monitor_push())
    else:
        asyncio.run(monitor_and_push())
