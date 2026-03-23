#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Tavily 持续搜索招标信息循环
使用 Tavily API 搜索并推送到钉钉群，直到达到目标数量

特性：
- 日期过滤：只推送 2026-01-01 之后的招标信息
- 货代同行过滤
- URL 验证
- 去重推送：跳过数据库中已存在的 URL
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.tavily_client import search_tenders
from src.services.tender_extractor import get_extractor
from src.services.url_verifier import get_verifier
from src.services.company_classifier import classify_company
from src.models.database import async_session_maker, TenderTable
from sqlalchemy import select
import httpx


# 已推送的 URL 缓存（避免重复查询数据库）
pushed_urls_cache: set = set()


# 钉钉 Webhook 配置
WEBHOOK_URL = "https://oapi.dingtalk.com/robot/send?access_token=db8efa925e18fb59fa4bd34434eed1de120c024e8bb3f9f5fb0cc8e7a334ed13"

# 搜索关键词配置
SEARCH_KEYWORDS = [
    "2026年 国际物流 招标",
    "海运 集装箱 招标 2026",
    "制造业 物流服务 招标",
    "汽车 物流 招标 2026",
    "电子制造 物流 招标",
    "新能源车 海运 招标",
    "出口企业 国际运输 招标",
    "外贸公司 物流 招标",
    "机械设备 国际货运 招标",
    "化工 物流 招标 2026",
]

# 排除关键词（货代同行）
EXCLUDE_KEYWORDS = [
    "货代公司", "货运代理", "物流公司投标", "货代招标",
    "代理投标", "招商代理", "渠道代理", "诚招代理",
]

# 日期过滤：只推送指定日期之后的招标信息
MIN_PUBLISH_DATE = datetime(2026, 1, 1)
MIN_YEAR = 2026  # 标题中最小年份


async def send_to_dingtalk(tender_info: Dict[str, Any]) -> bool:
    """发送招标信息到钉钉群"""
    try:
        # 构造消息内容（必须包含"公司"关键词）
        content = f"""【公司招标通知】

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
            print(f"   排除: {keyword}")
            return True

    return False


def meets_date_requirement(tender: Dict[str, Any]) -> bool:
    """检查招标发布日期是否满足要求"""
    publish_date = tender.get('publish_date')

    # 1. 检查发布日期字段
    if publish_date is None:
        # 没有日期信息，继续检查标题中的年份
        pass
    else:
        if isinstance(publish_date, str):
            try:
                # 尝试解析日期字符串
                publish_date = datetime.strptime(publish_date, '%Y-%m-%d')
            except ValueError:
                # 解析失败，继续检查标题中的年份
                pass

        if isinstance(publish_date, datetime):
            if publish_date < MIN_PUBLISH_DATE:
                print(f"   ⏰ 过滤历史数据: {tender.get('title', 'N/A')[:40]}... (日期: {publish_date.strftime('%Y-%m-%d')})")
                return False

    # 2. 检查标题和描述中的年份（过滤 2019-2025 年的数据）
    import re
    title = tender.get('title', '')
    description = tender.get('description', '')
    text = title + ' ' + description

    # 查找所有年份 (1900-2099) - 使用非捕获组匹配完整年份
    years_in_text = re.findall(r'\b(?:19|20)\d{2}\b', text)

    for year_str in years_in_text:
        year = int(year_str)
        # 过滤 2019-2025 年的数据（保留 2026 年及以后）
        if 2019 <= year <= 2025:
            print(f"   ⏰ 过滤历史数据: {tender.get('title', 'N/A')[:40]}... (标题含年份: {year})")
            return False

    return True


async def is_already_pushed(url: str) -> bool:
    """检查 URL 是否已经推送过"""
    global pushed_urls_cache

    # 先检查缓存
    if url in pushed_urls_cache:
        return True

    # 查询数据库
    async with async_session_maker() as session:
        stmt = select(TenderTable).where(TenderTable.source_url == url)
        result = await session.execute(stmt)
        exists = result.first() is not None

        if exists:
            # 加入缓存
            pushed_urls_cache.add(url)
            return True

        return False


async def save_tender_to_db(tender: Dict[str, Any]) -> bool:
    """保存招标信息到数据库"""
    try:
        async with async_session_maker() as session:
            # 处理 publish_date - 确保是 datetime 对象
            publish_date = tender.get('publish_date')
            if publish_date is None:
                publish_date = datetime.now()
            elif isinstance(publish_date, str):
                try:
                    # 尝试解析各种日期格式
                    for fmt in ['%Y-%m-%d', '%Y-%m-%d %H:%M:%S', '%Y/%m/%d']:
                        try:
                            publish_date = datetime.strptime(publish_date.split('T')[0].split(' ')[0], fmt)
                            break
                        except ValueError:
                            continue
                    else:
                        publish_date = datetime.now()
                except Exception:
                    publish_date = datetime.now()
            elif not isinstance(publish_date, datetime):
                publish_date = datetime.now()

            # 创建数据库记录
            db_tender = TenderTable(
                title=str(tender.get('title', ''))[:500],
                company_name=str(tender.get('company_name', '未知公司'))[:200],
                industry=str(tender.get('industry', 'other'))[:50],
                source_type=str(tender.get('source_type', 'tavily'))[:50],
                source_url=str(tender.get('source_url', ''))[:1000],
                publish_date=publish_date,
                description=str(tender.get('description', ''))[:5000],
                contact_info=str(tender.get('contact_info', ''))[:500],
            )

            session.add(db_tender)
            await session.commit()
            return True
    except Exception as e:
        print(f"   ⚠️  保存到数据库失败: {e}")
        return False


async def search_and_collect(keyword: str) -> List[Dict[str, Any]]:
    """使用Tavily搜索并提取招标信息"""
    try:
        print(f"\n🔍 搜索关键词: {keyword}")

        # 使用Tavily搜索
        search_results = search_tenders(keywords=keyword)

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
            valid_results = await verifier.verify_urls_batch(urls)

            for result, search_result in zip(valid_results, search_results):
                is_valid = result[1]

                if is_valid:
                    # 使用提取器提取信息
                    tender = extractor.extract(search_result, search_query=keyword)

                    if tender and not should_exclude_tender(
                        tender.get('title', ''),
                        tender.get('description', '')
                    ):
                        # 日期过滤
                        if not meets_date_requirement(tender):
                            continue

                        # 行业分类
                        company_name = tender.get('company_name', '')
                        if company_name:
                            industry = classify_company(company_name)
                            tender['industry'] = industry  # classify_company returns string

                        tenders.append(tender)

        print(f"   提取到 {len(tenders)} 条有效招标信息")
        return tenders

    except Exception as e:
        print(f"❌ 搜索失败: {e}")
        import traceback
        traceback.print_exc()
        return []


async def main():
    """主循环"""
    print("=" * 70)
    print("🔄 Tavily 持续搜索招标信息循环（带日期过滤 + 去重）")
    print("=" * 70)

    target_success_count = 10
    max_iterations = 100
    success_count = 0
    iteration = 0
    keyword_index = 0

    print(f"\n🎯 目标: 成功推送 {target_success_count} 条招标信息")
    print(f"📊 最大迭代次数: {max_iterations}")
    print(f"🔑 可用关键词: {len(SEARCH_KEYWORDS)} 个")
    print(f"📅 日期过滤: 只推送 {MIN_PUBLISH_DATE.strftime('%Y-%m-%d')} 之后的数据")
    print(f"🔁 去重: 跳过数据库中已存在的 URL")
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

            # 检查是否已推送过
            source_url = tender.get('source_url', '')
            if await is_already_pushed(source_url):
                print(f"   ⏭️ 跳过已推送: {tender.get('title', 'N/A')[:40]}...")
                continue

            success = await send_to_dingtalk(tender)
            if success:
                success_count += 1
                # 成功推送后，将 URL 加入缓存
                pushed_urls_cache.add(source_url)
                # 保存到数据库
                await save_tender_to_db(tender)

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
