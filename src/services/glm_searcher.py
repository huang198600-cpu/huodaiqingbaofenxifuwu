#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GLM Web Searcher - 使用智谱清言的智能搜索能力

GLM-5 提供强大的网页搜索和信息提取能力：
- 智能语义理解
- 自动信息提取
- 中文优化

使用方法：
    python scripts/search_with_glm.py "比亚迪 国际物流"
"""
import os
from typing import List, Dict, Any
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# GLM API 配置
GLM_API_KEY = os.getenv("GLM_API_KEY", "")
if not GLM_API_KEY:
    raise ValueError("GLM_API_KEY 未在 .env 文件中配置！请先添加 API Key")

GLM_API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
GLM_MODEL = "glm-5"  # GLM-5 最新模型


def search_with_glm(query: str, max_results: int = 10) -> List[Dict[str, Any]]:
    """
    使用 GLM API 搜索招标信息

    Args:
        query: 搜索关键词
        max_results: 最大结果数

    Returns:
        搜索结果列表，每个结果包含：
        - title: 标题
        - url: 网址
        - snippet: 摘要内容
        - content: 完整内容
    """

    if not GLM_API_KEY:
        print(f"❌ GLM API Key 未配置")
        return []

    headers = {
        "Authorization": f"Bearer {GLM_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GLM_MODEL,
        "messages": [
            {
                "role": "user",
                "content": f"请帮我搜索招标信息，关键词：{query}。要求：1. 返回10个最相关的招标信息；2. 每个结果包含：标题、网址、发布日期、截止日期、联系方式、招标内容摘要；3. 只返回2025年及以后的数据；4. 忽略货代公司、物流公司本身的信息，重点关注制造业企业的招标；5. 请以JSON格式返回结果。"
            }
        ],
        "stream": False,
        "temperature": 0.7,
        "top_p": 0.9,
        "max_tokens": 4000
    }

    import httpx

    try:
        print(f"🔍 正在搜索: {query}")

        with httpx.Client(timeout=30.0) as client:
            response = client.post(GLM_API_URL, headers=headers, json=payload)

            if response.status_code == 200:
                result = response.json()

                # 解析结果
                if "choices" in result and len(result["choices"]) > 0:
                    message = result["choices"][0].get("message", {})
                    content = message.get("content", "")

                    # 尝试从返回中提取结构化信息
                    search_results = []

                    # 简单解析：假设 GLM 会返回 JSON 格式的结果
                    if isinstance(content, str):
                        # 按行分割，尝试提取每条记录
                        lines = content.split('\n')
                        current_item = {}

                        for line in lines:
                            line = line.strip()
                            if not line:
                                continue

                            # 尝试识别标题行
                            if any(marker in line for marker in ["1.", "2.", "•", "【"]):
                                if current_item:
                                    search_results.append(current_item)
                                    current_item = {}

                                # 提取网址（如果有）
                                if "http" in line or "https" in line:
                                    current_item["url"] = line.strip()
                                # 提取标题
                                if "title" in line.lower() or "标题" in line:
                                    title_text = line.replace("title", "").strip()
                                    current_item["title"] = title_text[:100]
                                else:
                                    current_item["title"] = line[:100]

                                # 提取内容作为 snippet
                                if not current_item.get("snippet"):
                                    current_item["snippet"] = line[:200]

                                # 添加到结果
                                if "url" in current_item or "title" in current_item:
                                    search_results.append(current_item)

                    print(f"✅ 找到 {len(search_results)} 条相关信息")

                    # 限制结果数量
                    return search_results[:max_results]
                else:
                    print(f"⚠️ API 返回格式异常: {result}")
                    return []

            else:
                print(f"❌ API 请求失败: {response.status_code}")
                if response.text:
                    print(f"   错误信息: {response.text[:200]}")
                return []

    except httpx.TimeoutException:
        print(f"⏱ 请求超时")
        return []
    except Exception as e:
        print(f"❌ 发生错误: {e}")
        return []


def main():
    """主函数"""
    import sys

    if len(sys.argv) < 2:
        print("=" * 70)
        print("GLM 智能搜索")
        print("=" * 70)
        print("\n使用方法:")
        print("  python scripts/search_with_glm.py \"搜索关键词\"")
        print("\n功能:")
        print("  使用 GLM-5 智能搜索")
        print("  智能理解招标内容")
        print("  自动提取结构化信息")
        print("  中文优化：针对招标场景")
        print("\n示例:")
        print("  python scripts/search_with_glm.py \"比亚迪 国际物流\"")
        print("  python scripts/search_with_glm.py \"新能源车 海运\"")
        sys.exit(1)

    query = sys.argv[1]
    max_results = int(sys.argv[2]) if len(sys.argv) > 2 else 10

    print(f"\n{'='*70}")
    print(f"🔍 GLM 智能搜索")
    print(f"查询: {query}")
    print(f"最大结果: {max_results}")
    print(f"模型: {GLM_MODEL}")
    print(f"{'='*70}\n")

    # 执行搜索
    results = search_with_glm(query, max_results)

    if not results:
        print("❌ 未找到相关结果")
        return

    # 显示结果
    print(f"\n✅ 找到 {len(results)} 条结果:\n")
    print("=" * 70)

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
