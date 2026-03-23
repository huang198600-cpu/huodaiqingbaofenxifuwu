#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用 GLM 智能搜索招标信息

使用方法：
    python scripts/search_with_glm.py "比亚迪 国际物流"
"""
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.services.glm_searcher import search_with_glm


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("=" * 70)
        print("GLM 智能搜索")
        print("=" * 70)
        print("\n使用方法:")
        print("  python scripts/search_with_glm.py \"搜索关键词\"")
        print("\n说明:")
        print("  使用 GLM-5 的智能搜索能力")
        print("  比企业官网采集更精准、更智能")
        print("\n示例:")
        print("  python scripts/search_with_glm.py \"比亚迪 国际物流 招标\"")
        print("  python scripts/search_with_glm.py \"新能源车 海运 出口\"")
        print("  python scripts/search_with_glm.py \"集装箱 运输 招标\"")
        sys.exit(1)

    query = sys.argv[1]
    max_results = int(sys.argv[2]) if len(sys.argv) > 2 else 10

    print(f"\n{'='*70}")
    print(f"🔍 搜索关键词: {query}")
    print(f"最大结果数: {max_results}")
    print(f"{'='*70}\n")

    # 执行搜索
    results = search_with_glm(query, max_results)

    if not results:
        print("❌ 未找到相关结果")
        return

    # 显示结果
    print(f"\n✅ 找到 {len(results)} 条结果:\n")

    for i, item in enumerate(results, 1):
        title = item.get('title', 'N/A')[:70]
        url = item.get('url', 'N/A')[:80]
        snippet = item.get('snippet', '')[:150]

        print(f"\n{i}. {title}")
        if url != 'N/A':
            print(f"   网址: {url}")
        if snippet:
            print(f"   摘要: {snippet}")

    print("\n" + "=" * 70)
    print(f"✅ 搜索完成！共 {len(results)} 条结果")


if __name__ == "__main__":
    main()
