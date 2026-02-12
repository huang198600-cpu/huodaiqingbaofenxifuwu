"""
智能搜索器 - 使用精调查询词发现招标机会

功能:
- 构建精准的搜索查询词
- 调用 Tavily API 执行搜索
- 使用 RelevanceScorer 过滤和打分结果
- 支持按公司、项目类型搜索

使用方式:
    searcher = SmartSearcher()
    results = await searcher.search_by_company("比亚迪")
"""
from typing import List, Dict, Optional
from datetime import datetime
import asyncio

from src.services.relevance_scorer import relevance_scorer


class SmartSearcher:
    """智能搜索器 - 精准查询 + 自动过滤"""

    # 查询词模板
    QUERY_TEMPLATES = {
        "export": [
            "{company} 出口 物流 招标",
            "{company} 海运 集装箱 招标",
            "{company} 国际物流 供应商",
            "{company} 海外运输 招标",
            "{company} 进出口 物流服务",
        ],
        "project": [
            "一带一路 物流 招标 {year}",
            "海外建厂 物流 招标",
            "海外项目 国际物流 询价",
            "国际工程 物流 招标 {year}",
            "跨境项目 货运服务 招标",
        ],
        "general": [
            "{company} 物流 招标 {year}",
            "{company} 采购 海运服务",
            "{company} 货运 供应商招募",
            "{company} 国际运输 招标",
        ],
    }

    # 排除词（减少噪音）
    EXCLUDE_TERMS = [
        # 同行公司
        "货代公司", "货运代理", "物流公司投标",
        "货代有限公司", "国际货运代理",
        # 招聘相关
        "招聘", "求职", "诚聘", "急聘", "招工", "待遇",
        # 国内业务
        "国内物流", "公路运输", "铁路运输", "陆运", "省内", "市内", "同城",
        # 其他噪音
        "培训", "咨询", "软件", "系统平台",
    ]

    def __init__(self, tavily_client=None):
        """
        初始化智能搜索器

        Args:
            tavily_client: Tavily 客户端实例（可选，用于测试注入）
        """
        self.client = tavily_client
        self.current_year = datetime.now().year
        self._scorer = relevance_scorer

    def build_query(self, company: Optional[str] = None,
                    query_type: str = "general",
                    extra_keywords: Optional[List[str]] = None) -> str:
        """
        构建搜索查询

        Args:
            company: 公司名称（可选）
            query_type: 查询类型 (export, project, general)
            extra_keywords: 额外关键词列表

        Returns:
            构建好的搜索查询字符串
        """
        # 获取查询模板
        templates = self.QUERY_TEMPLATES.get(query_type, self.QUERY_TEMPLATES["general"])

        # 构建查询部分
        query_parts = []
        for template in templates:
            # 替换模板变量
            query = template.format(
                company=company or "",
                year=self.current_year
            )
            # 如果没有公司名，移除多余空格
            if not company:
                query = " ".join(query.split())
            query_parts.append(query)

        # 添加额外关键词
        if extra_keywords:
            for keyword in extra_keywords:
                # 创建带额外关键词的变体
                if company:
                    query_parts.append(f"{company} {keyword} 招标")
                else:
                    query_parts.append(f"{keyword} 物流 招标")

        # 使用 OR 连接查询
        # 同时添加排除词（NOT 语法）
        base_query = " OR ".join([f'"{q}"' for q in query_parts[:3]])  # 限制查询数量

        # 添加排除词
        exclude_parts = [f'-{term}' for term in self.EXCLUDE_TERMS[:5]]  # 限制排除词数量
        full_query = f"{base_query} {' '.join(exclude_parts)}"

        return full_query.strip()

    def get_exclude_terms(self) -> List[str]:
        """
        获取排除词列表

        Returns:
            排除词列表的副本
        """
        return self.EXCLUDE_TERMS.copy()

    async def search(self, query: str, apply_filters: bool = True,
                     min_score: int = 40) -> List[Dict]:
        """
        执行搜索并过滤结果

        Args:
            query: 搜索查询
            apply_filters: 是否应用过滤器
            min_score: 最小分数阈值

        Returns:
            搜索结果列表，每个结果包含 score 字段
        """
        # 调用 Tavily API
        raw_results = await self._call_tavily(query)

        if not raw_results or "results" not in raw_results:
            return []

        results = []
        for item in raw_results.get("results", []):
            title = item.get("title", "")
            url = item.get("url", "")
            content = item.get("content", "")

            # 计算相关性分数
            score_result = self._scorer.score_with_breakdown(
                title=title,
                company="",  # 从标题中提取
                description=content
            )
            score = score_result["total"]

            result = {
                "title": title,
                "url": url,
                "content": content,
                "score": score,
                "score_breakdown": score_result.get("breakdown", []),
            }

            # 应用过滤器
            if apply_filters:
                if score >= min_score:
                    results.append(result)
            else:
                results.append(result)

        # 按分数排序
        results.sort(key=lambda x: x.get("score", 0), reverse=True)

        return results

    async def search_by_company(self, company: str) -> List[Dict]:
        """
        按公司搜索

        Args:
            company: 公司名称

        Returns:
            合并后的搜索结果
        """
        all_results = []
        seen_urls = set()

        # 使用所有查询类型进行搜索
        for query_type in ["export", "general"]:
            query = self.build_query(company=company, query_type=query_type)
            results = await self.search(query, apply_filters=True)

            # 去重
            for result in results:
                url = result.get("url", "")
                if url and url not in seen_urls:
                    seen_urls.add(url)
                    all_results.append(result)

        return all_results

    async def _call_tavily(self, query: str) -> Dict:
        """
        调用 Tavily API

        Args:
            query: 搜索查询

        Returns:
            API 响应字典
        """
        if self.client is None:
            # 延迟导入，避免在没有 API Key 时报错
            try:
                from tavily import TavilyClient
                import os
                api_key = os.getenv("TAVILY_API_KEY")
                if not api_key:
                    return {"results": []}
                self.client = TavilyClient(api_key=api_key)
            except Exception:
                return {"results": []}

        try:
            results = self.client.search(
                query=query,
                search_depth="advanced",
                max_results=10,
                include_raw_content=True
            )
            return results
        except Exception as e:
            print(f"Error calling Tavily API: {e}")
            return {"results": []}


# 单例实例
smart_searcher = SmartSearcher()
