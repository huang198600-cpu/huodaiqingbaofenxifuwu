# tests/test_analysis_pipeline.py
"""
分析流水线测试
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from src.processors.analysis_pipeline import AnalysisPipeline
from src.services.ai_analyzer import TenderAnalysisResult, ContactInfo


@pytest.fixture
def mock_analyzer_high_quality():
    """Mock高质量分析器"""
    analyzer = MagicMock()
    analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(name="张三", phone="13800138000", email="test@test.com"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=85,
        confidence=90,
        summary="比亚迪寻找海运物流服务商"
    ))
    return analyzer


@pytest.fixture
def mock_analyzer_logistics_company():
    """Mock货代公司分析器"""
    analyzer = MagicMock()
    analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
        is_logistics_company=True,
        industry="物流",
        contact=ContactInfo(name="李四", phone="13900139000"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=70,
        confidence=85,
        summary="某某货代公司招标"
    ))
    return analyzer


@pytest.fixture
def mock_analyzer_low_confidence():
    """Mock低置信度分析器"""
    analyzer = MagicMock()
    analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(phone="13800138000"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=80,
        confidence=75,  # 70-80之间，B级
        summary="置信度较低"
    ))
    return analyzer


@pytest.fixture
def mock_analyzer_error():
    """Mock错误分析器"""
    analyzer = MagicMock()
    analyzer.analyze = AsyncMock(side_effect=Exception("API错误"))
    return analyzer


class TestAnalysisPipeline:
    """分析流水线测试"""

    @pytest.mark.asyncio
    async def test_pipeline_processes_tender(self, mock_analyzer_high_quality):
        """测试流水线处理单条招标"""
        pipeline = AnalysisPipeline(analyzer=mock_analyzer_high_quality)

        tender = {
            "title": "比亚迪国际物流招标",
            "source_url": "https://byd.com/001",
            "content": "招标内容..."
        }

        result = await pipeline.process(tender)

        assert result["passed"] == True
        assert result["level"] == "A"
        assert "analysis" in result
        assert result["analysis"].industry == "汽车制造"
        assert len(result["reject_reasons"]) == 0

    @pytest.mark.asyncio
    async def test_pipeline_rejects_logistics_company(self, mock_analyzer_logistics_company):
        """测试流水线拒绝货代公司"""
        pipeline = AnalysisPipeline(analyzer=mock_analyzer_logistics_company)

        tender = {
            "title": "货代招标",
            "source_url": "https://example.com/001",
            "content": "招标内容..."
        }

        result = await pipeline.process(tender)

        assert result["passed"] == False
        assert result["level"] == "C"
        assert len(result["reject_reasons"]) > 0
        assert any("货代" in reason or "物流" in reason for reason in result["reject_reasons"])

    @pytest.mark.asyncio
    async def test_pipeline_classifies_level_b(self, mock_analyzer_low_confidence):
        """测试流水线分类为B级"""
        pipeline = AnalysisPipeline(analyzer=mock_analyzer_low_confidence)

        tender = {
            "title": "低置信度招标",
            "source_url": "https://example.com/002",
            "content": "招标内容..."
        }

        result = await pipeline.process(tender)

        assert result["passed"] == True
        assert result["level"] == "B"
        assert len(result["warnings"]) > 0

    @pytest.mark.asyncio
    async def test_pipeline_handles_error(self, mock_analyzer_error):
        """测试流水线处理错误"""
        pipeline = AnalysisPipeline(analyzer=mock_analyzer_error)

        tender = {
            "title": "会出错的招标",
            "source_url": "https://example.com/003",
            "content": "招标内容..."
        }

        result = await pipeline.process(tender)

        assert result["passed"] == False
        assert result["level"] == "C"
        assert len(result["reject_reasons"]) > 0
        assert "异常" in result["reject_reasons"][0]

    @pytest.mark.asyncio
    async def test_pipeline_includes_processed_at(self, mock_analyzer_high_quality):
        """测试流水线包含处理时间"""
        pipeline = AnalysisPipeline(analyzer=mock_analyzer_high_quality)

        tender = {
            "title": "测试招标",
            "source_url": "https://example.com/004",
            "content": "招标内容..."
        }

        result = await pipeline.process(tender)

        assert "processed_at" in result
        assert isinstance(result["processed_at"], datetime)


class TestAnalysisPipelineBatch:
    """批量处理测试"""

    @pytest.mark.asyncio
    async def test_pipeline_processes_batch(self, mock_analyzer_high_quality):
        """测试批量处理"""
        pipeline = AnalysisPipeline(analyzer=mock_analyzer_high_quality)

        tenders = [
            {"title": "招标1", "source_url": "url1", "content": "内容1"},
            {"title": "招标2", "source_url": "url2", "content": "内容2"},
            {"title": "招标3", "source_url": "url3", "content": "内容3"},
        ]

        result = await pipeline.process_batch(tenders)

        assert result["total"] == 3
        assert result["passed"] == 3
        assert result["rejected"] == 0
        assert result["level_a"] == 3
        assert len(result["results"]) == 3

    @pytest.mark.asyncio
    async def test_pipeline_batch_mixed_results(self, mock_analyzer_high_quality, mock_analyzer_logistics_company):
        """测试批量处理混合结果"""
        pipeline = AnalysisPipeline(analyzer=mock_analyzer_high_quality)

        tenders = [
            {"title": "招标1", "source_url": "url1", "content": "内容1"},
        ]

        # 先用高质量分析器处理
        result1 = await pipeline.process_batch(tenders)

        # 切换到货代公司分析器
        pipeline.analyzer = mock_analyzer_logistics_company
        result2 = await pipeline.process(tenders[0])

        assert result1["passed"] == 1
        assert result2["passed"] == False

    @pytest.mark.asyncio
    async def test_pipeline_batch_statistics(self):
        """测试批量处理统计"""
        # 创建一个返回不同结果的mock分析器
        analyzer = MagicMock()

        results_sequence = [
            # A级
            TenderAnalysisResult(
                is_logistics_company=False, industry="汽车", contact=ContactInfo(phone="1"),
                deadline=datetime.now() + timedelta(days=30), relevance_score=85, confidence=90, summary="A1"
            ),
            # B级（低置信度）
            TenderAnalysisResult(
                is_logistics_company=False, industry="汽车", contact=ContactInfo(phone="2"),
                deadline=datetime.now() + timedelta(days=30), relevance_score=80, confidence=75, summary="B1"
            ),
            # C级（货代）
            TenderAnalysisResult(
                is_logistics_company=True, industry="物流", contact=None,
                deadline=datetime.now() + timedelta(days=30), relevance_score=70, confidence=80, summary="C1"
            ),
            # C级（低相关性）
            TenderAnalysisResult(
                is_logistics_company=False, industry="电子", contact=None,
                deadline=None, relevance_score=30, confidence=60, summary="C2"
            ),
            # A级
            TenderAnalysisResult(
                is_logistics_company=False, industry="化工", contact=ContactInfo(phone="3"),
                deadline=datetime.now() + timedelta(days=30), relevance_score=90, confidence=95, summary="A2"
            ),
        ]

        analyzer.analyze = AsyncMock(side_effect=results_sequence)

        pipeline = AnalysisPipeline(analyzer=analyzer)

        tenders = [
            {"title": f"招标{i}", "source_url": f"url{i}", "content": f"内容{i}"}
            for i in range(5)
        ]

        result = await pipeline.process_batch(tenders)

        assert result["total"] == 5
        assert result["passed"] == 3  # 2 A级 + 1 B级
        assert result["rejected"] == 2  # 2 C级
        assert result["level_a"] == 2
        assert result["level_b"] == 1


class TestAnalysisPipelineIntegration:
    """集成测试"""

    @pytest.mark.asyncio
    async def test_pipeline_with_custom_filter(self):
        """测试使用自定义过滤器"""
        from src.processors.quality_filter import QualityFilter

        # 创建自定义过滤器（更高的置信度阈值）
        custom_filter = QualityFilter()
        custom_filter.HIGH_CONFIDENCE = 95  # 提高A级门槛

        analyzer = MagicMock()
        analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
            is_logistics_company=False,
            industry="汽车制造",
            contact=ContactInfo(phone="13800138000"),
            deadline=datetime.now() + timedelta(days=30),
            relevance_score=85,
            confidence=90,  # 低于95，应该是B级
            summary="测试"
        ))

        pipeline = AnalysisPipeline(analyzer=analyzer, filter_instance=custom_filter)

        result = await pipeline.process({"title": "test", "source_url": "url", "content": "content"})

        assert result["level"] == "B"  # 因为置信度90 < 95
