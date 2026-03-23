# tests/test_optimization_suggester.py
"""
优化建议生成器测试
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, AsyncMock
from src.services.optimization_suggester import (
    OptimizationSuggester,
    Suggestion,
    SuggestionCategory,
    SuggestionPriority
)


class TestSuggestion:
    """测试建议模型"""

    def test_suggestion_creation(self):
        """测试建议创建"""
        suggestion = Suggestion(
            category=SuggestionCategory.KEYWORDS,
            priority=SuggestionPriority.HIGH,
            title="添加汽车行业关键词",
            description="当前采集缺少汽车制造相关关键词",
            action="添加'汽车'、'车辆'、'新能源'等关键词",
            expected_impact="预计提高通过率10%"
        )

        assert suggestion.category == SuggestionCategory.KEYWORDS
        assert suggestion.priority == SuggestionPriority.HIGH
        assert suggestion.title == "添加汽车行业关键词"

    def test_suggestion_to_dict(self):
        """测试建议序列化"""
        suggestion = Suggestion(
            category=SuggestionCategory.SOURCES,
            priority=SuggestionPriority.MEDIUM,
            title="增加官网采集",
            description="当前官网采集覆盖不足",
            action="添加更多企业官网到监控列表",
            expected_impact="提高数据质量"
        )

        result = suggestion.to_dict()

        assert result["category"] == "sources"
        assert result["priority"] == "medium"
        assert "官网采集" in result["title"]


class TestSuggestionCategory:
    """测试建议类别"""

    def test_category_values(self):
        """测试类别值"""
        assert SuggestionCategory.KEYWORDS.value == "keywords"
        assert SuggestionCategory.SOURCES.value == "sources"
        assert SuggestionCategory.FILTERS.value == "filters"
        assert SuggestionCategory.TIMING.value == "timing"


class TestSuggestionPriority:
    """测试建议优先级"""

    def test_priority_order(self):
        """测试优先级排序"""
        priorities = [
            SuggestionPriority.LOW,
            SuggestionPriority.MEDIUM,
            SuggestionPriority.HIGH,
            SuggestionPriority.CRITICAL
        ]
        sorted_priorities = sorted(priorities, key=lambda p: p.order)
        assert sorted_priorities[0] == SuggestionPriority.LOW
        assert sorted_priorities[-1] == SuggestionPriority.CRITICAL


class TestOptimizationSuggester:
    """测试优化建议生成器"""

    @pytest.fixture
    def suggester(self):
        """创建生成器实例"""
        return OptimizationSuggester()

    def test_suggester_creation(self, suggester):
        """测试生成器创建"""
        assert suggester is not None

    @pytest.mark.asyncio
    async def test_generate_suggestions_returns_list(self, suggester):
        """测试生成建议返回列表"""
        with patch.object(suggester, '_get_stats', new_callable=AsyncMock) as mock_stats:
            mock_stats.return_value = {
                "total_processed": 100,
                "pass_rate": 60,
                "avg_confidence": 80,
                "logistics_company_ratio": 30
            }

            with patch.object(suggester, '_get_keyword_suggestions', new_callable=AsyncMock) as mock_kw:
                mock_kw.return_value = []

                suggestions = await suggester.generate_suggestions()

                assert isinstance(suggestions, list)

    @pytest.mark.asyncio
    async def test_suggest_high_logistics_ratio(self, suggester):
        """测试高货代比例建议"""
        with patch.object(suggester, '_get_stats', new_callable=AsyncMock) as mock_stats:
            mock_stats.return_value = {
                "total_processed": 100,
                "pass_rate": 50,
                "avg_confidence": 75,
                "logistics_company_ratio": 60  # 高货代比例
            }

            with patch.object(suggester, '_get_keyword_suggestions', new_callable=AsyncMock) as mock_kw:
                mock_kw.return_value = []

                suggestions = await suggester.generate_suggestions()

                # 应该有关于货代过滤的建议
                keywords_suggestions = [s for s in suggestions if s.category == SuggestionCategory.KEYWORDS]
                assert len(keywords_suggestions) > 0

    @pytest.mark.asyncio
    async def test_suggest_low_pass_rate(self, suggester):
        """测试低通过率建议"""
        with patch.object(suggester, '_get_stats', new_callable=AsyncMock) as mock_stats:
            mock_stats.return_value = {
                "total_processed": 100,
                "pass_rate": 20,  # 低通过率
                "avg_confidence": 65,
                "logistics_company_ratio": 30
            }

            with patch.object(suggester, '_get_keyword_suggestions', new_callable=AsyncMock) as mock_kw:
                mock_kw.return_value = []

                suggestions = await suggester.generate_suggestions()

                # 应该有关于采集策略的建议
                assert len(suggestions) > 0

    @pytest.mark.asyncio
    async def test_prioritize_suggestions(self, suggester):
        """测试建议优先级排序"""
        suggestions = [
            Suggestion(
                category=SuggestionCategory.KEYWORDS,
                priority=SuggestionPriority.LOW,
                title="低优先级",
                description="test",
                action="test",
                expected_impact="test"
            ),
            Suggestion(
                category=SuggestionCategory.KEYWORDS,
                priority=SuggestionPriority.HIGH,
                title="高优先级",
                description="test",
                action="test",
                expected_impact="test"
            )
        ]

        sorted_suggestions = suggester._prioritize(suggestions)

        assert sorted_suggestions[0].priority == SuggestionPriority.HIGH
        assert sorted_suggestions[-1].priority == SuggestionPriority.LOW

    def test_format_suggestion_report(self, suggester):
        """测试格式化建议报告"""
        suggestions = [
            Suggestion(
                category=SuggestionCategory.KEYWORDS,
                priority=SuggestionPriority.HIGH,
                title="测试建议1",
                description="描述1",
                action="动作1",
                expected_impact="影响1"
            ),
            Suggestion(
                category=SuggestionCategory.SOURCES,
                priority=SuggestionPriority.MEDIUM,
                title="测试建议2",
                description="描述2",
                action="动作2",
                expected_impact="影响2"
            )
        ]

        report = suggester.format_report(suggestions)

        assert "测试建议1" in report
        assert "测试建议2" in report
        assert "high" in report  # 优先级使用小写

    @pytest.mark.asyncio
    async def test_get_keyword_suggestions(self, suggester):
        """测试获取关键词建议"""
        # Mock 数据库会话
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.all.return_value = [("汽车制造", 10), ("电子", 5)]
        mock_session.execute.return_value = mock_result
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch.object(suggester, '_get_session', return_value=mock_session):
            suggestions = await suggester._get_keyword_suggestions()

            assert isinstance(suggestions, list)
