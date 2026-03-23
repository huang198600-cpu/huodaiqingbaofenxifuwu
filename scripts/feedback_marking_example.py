#!/usr/bin/env python3
"""
反馈标记示例
演示如何标记反馈以及系统如何学习
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from sqlalchemy import select, func
from src.models.database import TenderTable, async_session_maker

async def demo_feedback_learning():
    """演示反馈系统如何学习"""

    print("=" * 70)
    print("📚 反馈系统学习演示")
    print("=" * 70)

    print("\n假设你在钉钉表格中标记了以下记录：\n")

    print("标记为 ✅ 有用的记录：")
    print("-" * 70)
    useful_examples = [
        ("比亚迪股份有限公司 国际物流服务年度采购", "新能源汽车行业，大客户"),
        ("宁德时代新能源物流服务招标", "电池行业龙头，有海运需求"),
        ("理想汽车 海运出口运输招标", "新能源车企，出口量大"),
        ("长城汽车整车物流招标项目", "汽车制造，有国际业务"),
        ("小鹏汽车国际货运代理招标", "新能源汽车品牌"),
    ]

    for i, (title, reason) in enumerate(useful_examples, 1):
        print(f"{i}. ✅ {title}")
        print(f"   原因: {reason}")
        print()

    print("标记为 ❌ 无用的记录：")
    print("-" * 70)
    useless_examples = [
        ("XX国际货运代理 招标公告", "货代同行"),
        ("国际物流服务有限公司 服务询价", "物流公司，非直客"),
        ("货运代理协会 招投标信息", "同行组织，非直客"),
    ]

    for i, (title, reason) in enumerate(useless_examples, 1):
        print(f"{i}. ❌ {title}")
        print(f"   原因: {reason}")
        print()

    print("\n📊 系统学习结果：")
    print("=" * 70)

    print("\n✨ 提取的高频搜索词（来自'有用'记录）:")
    search_terms = ["比亚迪", "宁德时代", "理想", "长城", "小鹏", "汽车", "新能源", "海运", "出口", "整车"]
    for term in search_terms[:10]:
        print(f"  • {term}")

    print("\n🚫 提取的过滤关键词（来自'无用'记录）:")
    junk_keywords = ["货运代理", "国际物流服务", "物流公司", "询价"]
    for kw in junk_keywords:
        print(f"  • {kw}")

    print("\n" + "=" * 70)
    print("💡 优化建议：")
    print("=" * 70)

    print("\n基于你的反馈，系统会：")
    print("  1. 搜索时优先使用这些关键词：")
    print("     - 比亚迪 国际物流、新能源 海运、汽车 出口 等")
    print()
    print("  2. 自动过滤掉包含这些词的信息：")
    print("     - 货运代理、物流公司、询价 等")
    print()
    print("  3. 下次搜索会更精准！")
    print("     - 找到更多真实的制造业客户")
    print("     - 过滤掉货代同行的信息")

    print("\n🎯 实际应用：")
    print("-" * 70)

    print("\n优化前的搜索：")
    print("  • 国际物流 招标（混杂货代信息）")
    print("  • 物流服务 采购（很多无效信息）")

    print("\n优化后的搜索：")
    print("  • 比亚迪 国际物流 招标（直客为主） ✅")
    print("  • 新能源汽车 海运 出口（精准） ✅")
    print("  • 汽车 制造业 物流服务（行业精准） ✅")

    print("\n" + "=" * 70)
    print("📌 下一步：")
    print("=" * 70)
    print("""
1. 打开钉钉 AI 表格
2. 找 10-20 条你熟悉的客户记录
3. 标记为"有用" ✅ 或"无用" ❌
4. 保存后运行：
   python scripts/sync_feedback.py

5. 然后运行优化分析：
   python scripts/analyze_and_optimize.py

6. 查看优化结果并应用！

💪 反馈越多，系统越聪明！
""")

if __name__ == "__main__":
    asyncio.run(demo_feedback_learning())
