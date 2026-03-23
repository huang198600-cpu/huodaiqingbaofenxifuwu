# tests/test_log_analyzer.py
"""
日志分析服务测试
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch, AsyncMock
from src.services.log_analyzer import (
    LogAnalyzer,
    AnalysisStats,
    RejectionPattern,
    OptimizationSuggestion
)


class TestAnalysisStats:
    """测试分析统计"""

    def test_stats_creation(self):
        """测试统计创建"""
        stats = AnalysisStats(
            total_processed=100,
            total_passed=60,
            total_rejected=40,
            level_a_count=50,
            level_b_count=10,
            avg_confidence=82.5,
            avg_relevance=75.0
        )

        assert stats.total_processed == 100
        assert stats.total_passed == 60
        assert stats.total_rejected == 40
        assert stats.pass_rate == 60.0

    def test_stats_pass_rate_calculation(self):
        """测试通过率计算"""
        stats = AnalysisStats(
            total_processed=200,
            total_passed=150,
            total_rejected=50,
            level_a_count=120,
            level_b_count=30,
            avg_confidence=85.0,
            avg_relevance=70.0
        )

        assert stats.pass_rate == 75.0

    def test_stats_zero_total(self):
        """测试零总数"""
        stats = AnalysisStats(
            total_processed=0,
            total_passed=0,
            total_rejected=0,
            level_a_count=0,
            level_b_count=0,
            avg_confidence=0,
            avg_relevance=0
        )

        assert stats.pass_rate == 0.0


class TestRejectionPattern:
    """测试拒绝模式"""

    def test_rejection_pattern_creation(self):
        """测试拒绝模式创建"""
        pattern = RejectionPattern(
            reason="是货代/物流公司",
            count=25,
            percentage=62.5,
            trend="stable"
        )

        assert pattern.reason == "是货代/物流公司"
        assert pattern.count == 25
        assert pattern.percentage == 62.5

    def test_rejection_pattern_trend(self):
        """测试拒绝模式趋势"""
        increasing = RejectionPattern(
            reason="相关性过低",
            count=10,
            percentage=25.0,
            trend="increasing"
        )
        assert increasing.trend == "increasing"


class TestOptimizationSuggestion:
    """测试优化建议"""

    def test_suggestion_creation(self):
        """测试建议创建"""
        suggestion = OptimizationSuggestion(
            category="关键词优化",
            priority="high",
            description="增加汽车制造行业关键词",
            impact="预计提高通过率5%",
            action="添加'汽车'、'车辆'等关键词"
        )

        assert suggestion.category == "关键词优化"
        assert suggestion.priority == "high"
        assert suggestion.impact == "预计提高通过率5%"

    def test_suggestion_priorities(self):
        """测试建议优先级"""
        for priority in ["high", "medium", "low"]:
            suggestion = OptimizationSuggestion(
                category="test",
                priority=priority,
                description="test",
                impact="test",
                action="test"
            )
            assert suggestion.priority == priority


class TestLogAnalyzer:
    """测试日志分析器"""

    @pytest.fixture
    def analyzer(self):
        """创建分析器实例"""
        return LogAnalyzer()

    def test_analyzer_creation(self, analyzer):
        """测试分析器创建"""
        assert analyzer is not None

    @pytest.mark.asyncio
    async def test_analyze_period(self, analyzer):
        """测试分析时间段"""
        # Mock 数据库会话
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute.return_value = mock_result
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch.object(analyzer, '_get_session', return_value=mock_session):
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=24)

            stats = await analyzer.analyze_period(start_time, end_time)

            assert stats is not None
            assert isinstance(stats, AnalysisStats)

    @pytest.mark.asyncio
    async def test_get_rejection_patterns(self, analyzer):
        """测试获取拒绝模式"""
        # Mock 数据库会话
        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_tender = MagicMock()
        mock_tender.is_logistics_company = True
        mock_tender.ai_relevance_score = 50
        mock_tender.ai_confidence = 65
        mock_result.scalars.return_value.all.return_value = [mock_tender]
        mock_session.execute.return_value = mock_result
        mock_session.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session.__aexit__ = AsyncMock(return_value=None)

        with patch.object(analyzer, '_get_session', return_value=mock_session):
            patterns = await analyzer.get_rejection_patterns(hours=24)

            assert isinstance(patterns, list)

    @pytest.mark.asyncio
    async def test_generate_suggestions(self, analyzer):
        """测试生成优化建议"""
        with patch.object(analyzer, 'analyze_period', new_callable=AsyncMock) as mock_analyze:
            mock_analyze.return_value = AnalysisStats(
                total_processed=100,
                total_passed=50,
                total_rejected=50,
                level_a_count=40,
                level_b_count=10,
                avg_confidence=75.0,
                avg_relevance=65.0
            )

            with patch.object(analyzer, 'get_rejection_patterns', new_callable=AsyncMock) as mock_patterns:
                mock_patterns.return_value = [
                    RejectionPattern(
                        reason="是货代/物流公司",
                        count=30,
                        percentage=60.0,
                        trend="stable"
                    )
                ]

                suggestions = await analyzer.generate_suggestions()

                assert isinstance(suggestions, list)

    def test_calculate_trend(self, analyzer):
        """测试趋势计算"""
        # 增长趋势
        assert analyzer._calculate_trend([10, 15, 20, 25]) == "increasing"
        # 下降趋势
        assert analyzer._calculate_trend([25, 20, 15, 10]) == "decreasing"
        # 稳定
        assert analyzer._calculate_trend([10, 10, 10, 10]) == "stable"
