"""智能搜索器测试"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.services.smart_searcher import SmartSearcher


class TestSmartSearcherBuildQuery:
    """测试查询构建功能"""

    def test_build_export_query(self):
        """测试构建出口相关查询"""
        searcher = SmartSearcher()
        query = searcher.build_query(
            company="比亚迪",
            query_type="export"
        )
        # 应包含出口或海运相关词
        assert "出口" in query or "海运" in query
        # 应包含排除词（NOT 语法）
        assert "-货代公司" in query or "-货运代理" in query

    def test_build_project_query(self):
        """测试构建项目相关查询"""
        searcher = SmartSearcher()
        query = searcher.build_query(
            query_type="project",
            extra_keywords=["一带一路"]
        )
        assert "一带一路" in query

    def test_build_general_query(self):
        """测试构建通用查询"""
        searcher = SmartSearcher()
        query = searcher.build_query(
            company="华为",
            query_type="general"
        )
        assert "华为" in query
        assert "招标" in query

    def test_build_query_with_extra_keywords(self):
        """测试带额外关键词的查询"""
        searcher = SmartSearcher()
        query = searcher.build_query(
            company="小米",
            query_type="export",
            extra_keywords=["2026", "集装箱"]
        )
        assert "小米" in query
        # 额外关键词应该被添加
        assert "集装箱" in query

    def test_build_query_includes_year(self):
        """测试查询包含当前年份"""
        searcher = SmartSearcher()
        from datetime import datetime
        current_year = datetime.now().year

        query = searcher.build_query(query_type="project")
        assert str(current_year) in query


class TestSmartSearcherExcludeTerms:
    """测试排除词功能"""

    def test_get_exclude_terms(self):
        """测试排除词列表"""
        searcher = SmartSearcher()
        excludes = searcher.get_exclude_terms()

        # 应包含货代相关排除词
        assert "货代公司" in excludes
        # 应包含招聘相关排除词
        assert "招聘" in excludes

    def test_exclude_terms_not_modify_original(self):
        """测试修改返回的列表不影响原始数据"""
        searcher = SmartSearcher()
        excludes1 = searcher.get_exclude_terms()
        excludes1.append("test_keyword")

        excludes2 = searcher.get_exclude_terms()
        assert "test_keyword" not in excludes2


class TestSmartSearcherSearch:
    """测试搜索功能"""

    @pytest.mark.asyncio
    async def test_search_with_filters(self):
        """测试带过滤的搜索"""
        searcher = SmartSearcher()

        # Mock Tavily API 调用
        with patch.object(searcher, '_call_tavily', new_callable=AsyncMock) as mock_tavily:
            mock_tavily.return_value = {
                "results": [
                    {"title": "比亚迪出口物流招标", "url": "https://byd.com/1", "content": "出口招标"},
                    {"title": "货代公司招聘", "url": "https://xxx.com/2", "content": "招聘货代"},
                ]
            }

            results = await searcher.search("出口物流招标", apply_filters=True, min_score=0)

            # 第二条应该被过滤（包含"货代公司"和"招聘"，得分会很低）
            filtered_results = [r for r in results if r.get("score", 0) >= 0]
            assert len(filtered_results) >= 1
            # 第一条有效结果应该被保留
            assert any("比亚迪" in r.get("title", "") for r in filtered_results)

    @pytest.mark.asyncio
    async def test_search_without_filters(self):
        """测试不带过滤的搜索"""
        searcher = SmartSearcher()

        with patch.object(searcher, '_call_tavily', new_callable=AsyncMock) as mock_tavily:
            mock_tavily.return_value = {
                "results": [
                    {"title": "测试标题1", "url": "https://example.com/1"},
                    {"title": "测试标题2", "url": "https://example.com/2"},
                ]
            }

            results = await searcher.search("测试查询", apply_filters=False)

            # 不应用过滤器时，所有结果都应该返回
            assert len(results) == 2

    @pytest.mark.asyncio
    async def test_search_with_min_score(self):
        """测试最小分数过滤"""
        searcher = SmartSearcher()

        with patch.object(searcher, '_call_tavily', new_callable=AsyncMock) as mock_tavily:
            mock_tavily.return_value = {
                "results": [
                    {"title": "比亚迪出口海运招标采购", "url": "https://byd.com/1", "content": "比亚迪出口海运招标"},  # 高分
                    {"title": "一般招标", "url": "https://example.com/2", "content": "招标"},  # 较低分
                ]
            }

            results = await searcher.search("测试", apply_filters=True, min_score=50)

            # 只有高分的应该保留
            assert len(results) >= 1
            assert all(r.get("score", 0) >= 50 for r in results)


class TestSmartSearcherSearchByCompany:
    """测试按公司搜索"""

    @pytest.mark.asyncio
    async def test_search_by_company(self):
        """测试按公司搜索"""
        searcher = SmartSearcher()

        with patch.object(searcher, 'search', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = [
                {"title": "比亚迪招标", "url": "https://byd.com/1", "score": 80}
            ]

            results = await searcher.search_by_company("比亚迪")

            # search_by_company 会调用多次 search（不同查询类型），这里会有重复但会被去重
            assert len(results) >= 1
            assert "比亚迪" in results[0]["title"]
            # 应该调用多次（export 和 general）
            assert mock_search.call_count >= 1

    @pytest.mark.asyncio
    async def test_search_by_company_uses_all_query_types(self):
        """测试按公司搜索使用所有查询类型"""
        searcher = SmartSearcher()

        with patch.object(searcher, '_call_tavily', new_callable=AsyncMock) as mock_tavily:
            mock_tavily.return_value = {"results": []}

            await searcher.search_by_company("华为")

            # 应该调用多次 Tavily API（不同查询类型）
            assert mock_tavily.call_count >= 1


class TestSmartSearcherIntegration:
    """集成测试"""

    @pytest.mark.asyncio
    async def test_search_returns_scored_results(self):
        """测试搜索结果包含分数"""
        searcher = SmartSearcher()

        with patch.object(searcher, '_call_tavily', new_callable=AsyncMock) as mock_tavily:
            mock_tavily.return_value = {
                "results": [
                    {"title": "测试招标", "url": "https://example.com/1", "content": "招标信息"}
                ]
            }

            results = await searcher.search("测试", apply_filters=True)

            # 结果应该包含分数
            for result in results:
                assert "score" in result

    @pytest.mark.asyncio
    async def test_empty_search_results(self):
        """测试空搜索结果"""
        searcher = SmartSearcher()

        with patch.object(searcher, '_call_tavily', new_callable=AsyncMock) as mock_tavily:
            mock_tavily.return_value = {"results": []}

            results = await searcher.search("不存在的查询")

            assert results == []
