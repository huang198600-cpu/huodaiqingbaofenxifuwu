#!/usr/bin/env python3
"""
测试Playwright动态采集器

支持JavaScript渲染的网站采集

使用方法：
python scripts/test_playwright.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from src.collectors.playwright_collector import (
    PlaywrightCollector,
    PageConfig,
    collect_with_playwright
)


async def test_single_page():
    """测试单页面采集"""
    print("=" * 70)
    print("🧪 测试Playwright单页面采集")
    print("=" * 70)

    # 测试URL列表（一些常见的招标网站）
    test_urls = [
        "https://www.bidcenter.com.cn",
        "https://www.chinabidding.cn",
    ]

    async with PlaywrightCollector(headless=True) as collector:
        for url in test_urls:
            print(f"\n正在测试: {url}")
            print("-" * 70)

            try:
                config = PageConfig(
                    url=url,
                    wait_for_selector="table, tbody, .list",
                    wait_for_timeout=10000,
                    screenshot=False
                )

                html = await collector._scrape_page(config)

                print(f"✅ 页面加载成功")
                print(f"   HTML长度: {len(html)} 字符")

                # 尝试解析
                tenders = collector._parse_html(html, url)

                if tenders:
                    print(f"   解析到 {len(tenders)} 条招标信息")

                    for i, tender in enumerate(tenders[:3], 1):
                        print(f"\n   {i}. {tender.title}")
                        print(f"      来源: {tender.source_url}")
                else:
                    print(f"   ⚠️ 未解析到招标信息")

            except Exception as e:
                print(f"   ❌ 采集失败: {e}")


async def test_multiple_pages():
    """测试多页面采集"""
    print("=" * 70)
    print("🧪 测试Playwright多页面采集")
    print("=" * 70)

    # 测试URL列表
    test_urls = [
        "https://www.bidcenter.com.cn/zbpage-1-1.html",
        "https://www.bidcenter.com.cn/zbpage-2-1.html",
    ]

    print(f"\n准备采集 {len(test_urls)} 个页面...")

    tenders = await collect_with_playwright(
        urls=test_urls,
        headless=True,
        timeout=30000
    )

    print(f"\n✅ 采集完成！")
    print(f"总计: {len(tenders)} 条招标信息")

    if tenders:
        print(f"\n前5条数据:")
        for i, tender in enumerate(tenders[:5], 1):
            print(f"\n{i}. {tender.title}")
            print(f"   公司: {tender.company_name}")
            print(f"   行业: {tender.industry.value}")
            print(f"   时间: {tender.publish_date}")


async def test_with_screenshot():
    """测试带截图的采集（用于调试）"""
    print("=" * 70)
    print("🧪 测试Playwright带截图采集")
    print("=" * 70)

    test_url = "https://www.bidcenter.com.cn"

    print(f"\n正在采集: {test_url}")
    print("（截图将保存到当前目录）")

    async with PlaywrightCollector(headless=False) as collector:  # 非无头模式，可以看到浏览器
        config = PageConfig(
            url=test_url,
            wait_for_timeout=5000,
            screenshot=True  # 启用截图
        )

        html = await collector._scrape_page(config)

        print(f"\n✅ 采集完成")
        print(f"   HTML长度: {len(html)} 字符")

        tenders = collector._parse_html(html, test_url)
        print(f"   解析到 {len(tenders)} 条招标信息")


async def test_interaction():
    """测试需要交互的页面"""
    print("=" * 70)
    print("🧪 测试Playwright交互采集")
    print("=" * 70)

    # 示例：处理需要点击才能加载内容的页面
    async with PlaywrightCollector(headless=True) as collector:
        from playwright.async_api import async_playwright

        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = await context.new_page()

        try:
            # 访问页面
            url = "https://www.bidcenter.com.cn"
            print(f"\n正在访问: {url}")

            await page.goto(url, wait_until='domcontentloaded', timeout=30000)

            # 等待内容加载
            await page.wait_for_timeout(3000)

            # 尝试查找并点击可能包含招标信息的元素
            # 这里需要根据实际页面结构调整
            try:
                # 查找可能包含"更多"、"下一页"等的按钮
                more_button = await page.query_selector('a:has-text("更多"), a:has-text("下一页"), .more')
                if more_button:
                    await more_button.click()
                    await page.wait_for_timeout(2000)
                    print("   ✅ 点击了'更多'按钮")
            except:
                print("   ℹ️ 未找到'更多'按钮，继续解析")

            # 获取HTML并解析
            html = await page.content()
            tenders = collector._parse_html(html, url)

            print(f"\n✅ 解析完成")
            print(f"   找到 {len(tenders)} 条招标信息")

            if tenders:
                for i, tender in enumerate(tenders[:3], 1):
                    print(f"\n   {i}. {tender.title}")

        finally:
            await page.close()
            await context.close()
            await browser.close()
            await playwright.stop()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="测试Playwright采集器")
    parser.add_argument(
        "--mode",
        choices=["single", "multiple", "screenshot", "interactive"],
        default="single",
        help="测试模式"
    )

    args = parser.parse_args()

    if args.mode == "multiple":
        asyncio.run(test_multiple_pages())
    elif args.mode == "screenshot":
        asyncio.run(test_with_screenshot())
    elif args.mode == "interactive":
        asyncio.run(test_interaction())
    else:
        asyncio.run(test_single_page())
