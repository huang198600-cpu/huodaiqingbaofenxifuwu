#!/usr/bin/env python3
"""
快速测试钉钉机器人推送
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime

from src.services.dingtalk_robot import DingTalkRobot
from src.models.tender import TenderInfo, SourceType, IndustryType

WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13"


async def test_send():
    """测试发送"""
    async with DingTalkRobot(WEBHOOK) as robot:
        # 测试消息 - 关键词放在最前面
        message = f"""招标 货代招标监控系统测试

🚢 物流招标监控服务正常运行

📊 系统状态:
• 监控企业: 19家
• 物流关键词: 海运、货运、集装箱、报关等
• 更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}

✅ 钉钉机器人推送功能测试成功！"""

        print("正在发送测试消息...")
        result = await robot.send_text(message)

        if result["success"]:
            print("✅ 发送成功！请检查钉钉群消息")
        else:
            print(f"❌ 发送失败: {result['message']}")

        # 测试Markdown消息
        print("\n正在发送Markdown消息...")
        title = "招标 物流招标信息推送测试"
        content = f"""# {title}

## 系统测试

**测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}

### 监控范围
- 🚗 汽车制造: 比亚迪、吉利、长城等
- ☀️ 光伏企业: 隆基绿能、晶科能源等
- 🏭 装备制造: 三一重工、中联重科等

### 招标示例
**1. 隆基绿能供应链招标**
- 行业: 光伏
- 关键词: supply chain
- 链接: [查看](https://www.longi.com)

---
*招标 测试消息*
"""

        result2 = await robot.send_markdown(title, content)

        if result2["success"]:
            print("✅ Markdown消息发送成功！")
        else:
            print(f"❌ Markdown消息发送失败: {result2['message']}")


async def push_sample_tenders():
    """推送示例招标"""
    async with DingTalkRobot(WEBHOOK) as robot:
        # 创建示例招标数据
        sample_tenders = [
            TenderInfo(
                title="【招标】隆基绿能2024年欧洲海运服务招标",
                company_name="隆基绿能",
                industry=IndustryType.PV,
                source_type=SourceType.OFFICIAL,
                source_url="https://www.longi.com/tender/2024-europe-shipping",
                publish_date=datetime.now(),
                description="光伏组件出口欧洲的海运服务招标，需要具有国际海运经验的物流供应商"
            ),
            TenderInfo(
                title="【招标】比亚迪新能源汽车出口运输项目",
                company_name="比亚迪汽车",
                industry=IndustryType.AUTOMOTIVE,
                source_type=SourceType.OFFICIAL,
                source_url="https://www.byd.com/procurement/export-logistics",
                publish_date=datetime.now(),
                description="新能源汽车出口欧洲、东南亚的海运和陆运服务"
            ),
            TenderInfo(
                title="【招标】三一重工国际货运代理招标",
                company_name="三一重工",
                industry=IndustryType.MANUFACTURING,
                source_type=SourceType.OFFICIAL,
                source_url="https://www.sanygroup.com/tender/freight-forwarding",
                publish_date=datetime.now(),
                description="工程机械出口全球的货运代理服务，包括海运、空运、铁路联运"
            ),
        ]

        print("\n正在推送示例招标信息...")
        result = await robot.send_tenders(sample_tenders)

        if result["success"]:
            print("✅ 招标信息推送成功！请检查钉钉群")
        else:
            print(f"❌ 推送失败: {result['message']}")


if __name__ == "__main__":
    print("=" * 60)
    print("🤖 钉钉机器人快速测试")
    print("=" * 60)
    print(f"Webhook: {WEBHOOK[:50]}...")
    print("=" * 60)

    asyncio.run(test_send())
    asyncio.run(push_sample_tenders())

    print("\n" + "=" * 60)
    print("测试完成！请检查钉钉群消息")
    print("=" * 60)
