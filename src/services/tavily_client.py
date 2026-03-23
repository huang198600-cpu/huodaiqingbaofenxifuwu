"""Tavily Search API client for tender information collection."""
import os
from tavily import TavilyClient
from typing import List, Dict, Any

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY not found in environment variables")

tavily_client = TavilyClient(api_key=TAVILY_API_KEY)


def search_tenders(company_name: str = None, industry: str = None, keywords: str = None) -> List[Dict[str, Any]]:
    """
    Search for tender information using Tavily API.

    Args:
        company_name: Specific company to search for
        industry: Industry sector (e.g., "automotive", "manufacturing")
        keywords: Additional search keywords (e.g., "国际物流 招标")

    Returns:
        List of search results with raw content
    """
    # Build search query
    query_parts = []

    if company_name:
        query_parts.extend([
            u'"{} 招标采购"'.format(company_name),
            u'"{} 供应商平台"'.format(company_name),
            u'"{} 国际物流 招标"'.format(company_name),
            u'"{} 海运出口 招标"'.format(company_name),
            u'"{} 集装箱 招标"'.format(company_name),
            u'"{} 物流服务 招标"'.format(company_name)
        ])
    elif industry:
        query_parts.extend([
            u'"{} 国际物流 服务 招标 2026"'.format(industry),
            u'"{} 海运出口 招标"'.format(industry),
            u'"{} 集装箱 运输 招标"'.format(industry)
        ])
    elif keywords:
        # 添加海运相关关键字
        query_parts.extend([
            keywords,
            u'"{} 海运出口"'.format(keywords),
            u'"{} 集装箱"'.format(keywords)
        ])
    else:
        query_parts.extend([
            u"招标采购 国际物流 2026",
            u"海运出口 招标 集装箱",
            u"集装箱 运输 招标"
        ])

    query = u" OR ".join(query_parts)

    # Execute search
    try:
        results = tavily_client.search(
            query=query,
            search_depth="advanced",
            max_results=10,
            include_raw_content=True
        )
        return results.get("results", [])
    except Exception as e:
        print(u"Error searching Tavily: {}".format(e))
        return []
