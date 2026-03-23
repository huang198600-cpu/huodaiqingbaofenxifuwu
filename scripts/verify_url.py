#!/usr/bin/env python3
"""
验证招标网址是否真实可访问
"""
import sys
import asyncio
import httpx
from urllib.parse import urlparse


async def verify_url(url, timeout=10):
    """验证单个URL是否可访问"""
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.head(url, follow_redirects=True)

            if response.status_code == 200:
                return True, f"HTTP {response.status_code}", "可访问"
            elif response.status_code == 404:
                return False, f"HTTP {response.status_code}", "页面不存在"
            else:
                return False, f"HTTP {response.status_code}", "无法访问"

    except httpx.TimeoutException:
        return False, "超时", "连接超时"
    except httpx.ConnectError:
        return False, "连接失败", "无法连接到服务器"
    except Exception as e:
        return False, "错误", str(e)


async def verify_urls_batch(urls):
    """批量验证URL"""
    print("=" * 80)
    print("招标网址验证工具")
    print("=" * 80)
    print(f"\n准备验证 {len(urls)} 个网址\n")

    results = []

    for i, url in enumerate(urls, 1):
        if not url or url.strip() == "" or url == "详见官网招标栏目":
            results.append((url, False, "跳过", "无网址"))
            print(f"{i}. {url}")
            print(f"   状态: ⊘ 跳过（无网址）\n")
            continue

        is_valid, status, message = await verify_url(url)

        results.append((url, is_valid, status, message))

        status_icon = "✅" if is_valid else "❌"
        print(f"{i}. {url}")
        print(f"   状态: {status_icon} {status} - {message}\n")

    # 汇总
    valid_count = sum(1 for r in results if r[1])
    invalid_count = len(results) - valid_count

    print("=" * 80)
    print("验证结果汇总")
    print("=" * 80)
    print(f"总计: {len(results)} 个网址")
    print(f"✅ 可访问: {valid_count} 个")
    print(f"❌ 不可访问: {invalid_count} 个")
    print("=" * 80)

    return results


async def interactive_verify():
    """交互式验证模式"""
    print("\n" + "=" * 80)
    print("交互式网址验证")
    print("=" * 80)
    print("\n请输入要验证的网址（输入 'quit' 退出）：\n")

    while True:
        url = input("网址: ").strip()

        if url.lower() == 'quit':
            print("\n退出验证")
            break

        if not url:
            continue

        print(f"\n正在验证: {url}")
        is_valid, status, message = await verify_url(url)

        if is_valid:
            print(f"✅ {status} - {message}")
            print("\n这是一个有效的招标网址，可以使用！")
        else:
            print(f"❌ {status} - {message}")
            print("\n请检查网址是否正确，或者寻找其他招标信息源。")

        print("\n" + "-" * 80 + "\n")


async def check_database_urls():
    """检查数据库中的网址"""
    import sys
    import os
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from sqlalchemy import select
    from src.database import AsyncSessionLocal
    from src.models.database import TenderTable

    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(TenderTable).order_by(TenderTable.publish_date.desc())
        )
        tenders = result.scalars().all()

    if not tenders:
        print("\n数据库为空")
        return

    print(f"\n数据库中共有 {len(tenders)} 条招标信息\n")

    # 提取所有URL
    urls = [t.source_url for t in tenders]

    # 验证
    results = await verify_urls_batch(urls)

    # 显示不可访问的网址
    invalid_results = [r for r in results if not r[1] and r[0] and r[0] != "详见官网招标栏目"]

    if invalid_results:
        print("\n" + "=" * 80)
        print("⚠️  以下网址不可访问，建议删除或更新：")
        print("=" * 80)
        for url, _, status, message in invalid_results:
            print(f"\n❌ {url}")
            print(f"   {status} - {message}")


def main():
    """主函数"""
    import sys

    print("\n招标网址验证工具")
    print("=" * 80)
    print("\n使用模式:")
    print("  1. 交互式验证（逐个输入网址验证）")
    print("  2. 检查数据库中的所有网址")
    print("  0. 退出")

    if len(sys.argv) > 1:
        mode = sys.argv[1]

        if mode == "1":
            loop = asyncio.get_event_loop()
            loop.run_until_complete(interactive_verify())
        elif mode == "2":
            loop = asyncio.get_event_loop()
            loop.run_until_complete(check_database_urls())
        else:
            print(f"\n未知模式: {mode}")
    else:
        choice = input("\n请选择 (0-2): ").strip()

        if choice == "1":
            loop = asyncio.get_event_loop()
            loop.run_until_complete(interactive_verify())
        elif choice == "2":
            loop = asyncio.get_event_loop()
            loop.run_until_complete(check_database_urls())
        else:
            print("\n退出")


if __name__ == "__main__":
    main()
