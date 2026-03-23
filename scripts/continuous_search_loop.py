#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
持续搜索招标信息循环
直到成功推送到钉钉群达到指定数量
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.glm_searcher import search_with_glm
from src.services.tender_extractor import get_extractor
from src.services.url_verifier import get_verifier
from src.services.company_classifier import classify_company
import httpx


# 钉钉 Webhook 配置
WEBHOOK_URL = "https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13"

# 搜索关键词配置
SEARCH_KEYWORDS = [
    "物流 招标 2026",
    "海运 集装箱 招标",
    "国际货运 招标公告",
    "出口物流 招标",
    "货代 招标",
    "国际物流 招标",
    "制造业 招标 物流",
    "汽车 物流 招标",
    "电子 物流 招标",
]

# 过滤关键词（货代同行，需要排除）
EXCLUDE_KEYWORDS = [
    "货代公司", "货运代理", "物流公司投标", "货代招标",
    "代理投标", "招商代理", "渠道代理",
]


async def send_to_dingtalk(tender_info: Dict[str, Any]) -> bool:
    """发送招标信息到钉钉群"""
    try:
        # 构造消息内容（必须包含"公司"关键词）
        content = f"""【公司招标信息】

标题: {tender_info.get('title', 'N/A')}
公司: {tender_info.get('company_name', 'N/A')}
行业: {tender_info.get('industry', 'N/A')}
日期: {tender_info.get('publish_date', 'N/A')}
链接: {tender_info.get('source_url', 'N/A')}
"""

        message = {
            "msgtype": "text",
            "text": {
                "content": content
            }
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(WEBHOOK_URL, json=message)

            if response.status_code == 200:
                result = response.json()
                if result.get('errcode') == 0:
                    print(f"✅ 推送成功: {tender_info.get('title', 'N/A')[:40]}...")
                    return True
                else:
                    print(f"❌ 推送失败: {result.get('errmsg', 'Unknown error')}")
                    return False
            else:
                print(f"❌ HTTP错误: {response.status_code}")
                return False

    except Exception as e:
        print(f"❌ 发送异常: {e}")
        return False


def should_exclude_tender(title: str, description: str) -> bool:
    """检查是否应该排除该招标信息"""
    text = (title + " " + description).lower()

    for keyword in EXCLUDE_KEYWORDS:
        if keyword.lower() in text:
            return True

    return False


async def search_and_collect(keyword: str) -> List[Dict[str, Any]]:
    """使用GLM搜索并提取招标信息"""
    try:
        print(f"\n🔍 搜索关键词: {keyword}")

        # 使用GLM搜索（注意：search_with_glm 是同步函数）
        search_results = search_with_glm(keyword, max_results=10)

        if not search_results:
            print(f"   未找到结果")
            return []

        print(f"   找到 {len(search_results)} 条搜索结果")

        # 获取提取器和验证器
        extractor = get_extractor()
        verifier = get_verifier()

        # 提取招标信息
        tenders = []
        urls = [r.get('url', '') for r in search_results if r.get('url')]

        # 验证URL
        if urls:
            print(f"   验证 {len(urls)} 个URL...")
            # Returns List[Tuple[str, bool, int]]
            valid_results = await verifier.verify_urls_batch(urls)

            for result, search_result in zip(valid_results, search_results):
                # result is (url, is_valid, status_code)
                is_valid = result[1]

                if is_valid:
                    # 使用提取器提取信息
                    tender = extractor.extract(search_result, search_query=keyword)

                    if tender and not should_exclude_tender(
                        tender.get('title', ''),
                        tender.get('description', '')
                    ):
                        # 行业分类
                        company_name = tender.get('company_name', '')
                        if company_name:
                            industry = classify_company(company_name)
                            tender['industry'] = industry.value

                        tenders.append(tender)

        print(f"   提取到 {len(tenders)} 条有效招标信息")
        return tenders

    except Exception as e:
        print(f"❌ 搜索失败: {e}")
        return []


async def main():
    """主循环"""
    print("=" * 70)
    print("🔄 持续搜索招标信息循环")
    print("=" * 70)

    target_success_count = 10
    max_iterations = 100
    success_count = 0
    iteration = 0
    keyword_index = 0

    print(f"\n🎯 目标: 成功推送 {target_success_count} 条招标信息")
    print(f"📊 最大迭代次数: {max_iterations}")
    print(f"🔑 可用关键词: {len(SEARCH_KEYWORDS)} 个")
    print()

    while success_count < target_success_count and iteration < max_iterations:
        iteration += 1

        print(f"\n{'=' * 70}")
        print(f"📍 第 {iteration} 轮 | 已成功推送: {success_count}/{target_success_count}")
        print(f"{'=' * 70}")

        # 获取当前搜索关键词
        keyword = SEARCH_KEYWORDS[keyword_index % len(SEARCH_KEYWORDS)]
        keyword_index += 1

        # 搜索并收集
        tenders = await search_and_collect(keyword)

        if not tenders:
            print("   本轮未找到有效招标信息")
            continue

        # 推送到钉钉
        for tender in tenders:
            if success_count >= target_success_count:
                break

            success = await send_to_dingtalk(tender)
            if success:
                success_count += 1

        # 如果达到目标，退出
        if success_count >= target_success_count:
            break

        # 短暂休息，避免请求过快
        if iteration < max_iterations:
            print(f"\n⏳ 休息3秒后继续...")
            await asyncio.sleep(3)

    print("\n" + "=" * 70)
    print("📊 循环完成")
    print("=" * 70)
    print(f"总迭代次数: {iteration}")
    print(f"成功推送: {success_count}/{target_success_count}")

    if success_count >= target_success_count:
        print("✅ 已达到目标！")
    else:
        print("⚠️  未达到目标，可能需要更多搜索关键词")

    print(f"\n完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
    except Exception as e:
        print(f"\n\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
