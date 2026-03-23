# tests/test_tender_model_extended.py
"""
扩展数据模型测试 - AI分析字段
"""
import pytest
from datetime import datetime
from src.models.tender import TenderInfo, TenderAnalysis, IndustryType, SourceType


class TestTenderAnalysis:
    """TenderAnalysis模型测试"""

    def test_tender_analysis_model_exists(self):
        """测试TenderAnalysis模型存在"""
        analysis = TenderAnalysis(
            is_logistics_company=False,
            industry="汽车制造",
            contact_name="张三",
            contact_phone="13800138000",
            contact_email="test@test.com",
            deadline=datetime(2026, 4, 15),
            relevance_score=85,
            confidence=90,
            summary="比亚迪寻找海运物流服务商"
        )

        assert analysis.is_logistics_company == False
        assert analysis.industry == "汽车制造"
        assert analysis.confidence == 90
        assert analysis.relevance_score == 85

    def test_tender_analysis_defaults(self):
        """测试TenderAnalysis默认值"""
        analysis = TenderAnalysis()

        assert analysis.is_logistics_company == False
        assert analysis.industry == "未知"
        assert analysis.contact_name is None
        assert analysis.contact_phone is None
        assert analysis.contact_email is None
        assert analysis.deadline is None
        assert analysis.relevance_score == 0
        assert analysis.confidence == 0
        assert analysis.summary == ""

    def test_tender_analysis_with_partial_fields(self):
        """测试部分字段的TenderAnalysis"""
        analysis = TenderAnalysis(
            is_logistics_company=True,
            industry="物流",
            relevance_score=30
        )

        assert analysis.is_logistics_company == True
        assert analysis.industry == "物流"
        assert analysis.contact_name is None


class TestTenderInfoExtended:
    """TenderInfo扩展字段测试"""

    def test_tender_info_has_analysis_fields(self):
        """测试TenderInfo包含AI分析字段"""
        tender = TenderInfo(
            title="测试招标",
            company_name="测试公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url="https://example.com/001",
            publish_date=datetime.now(),
            # AI分析字段
            is_logistics_company=False,
            ai_industry="汽车制造",
            ai_confidence=90,
            ai_relevance_score=85,
            quality_level="A"
        )

        assert tender.is_logistics_company == False
        assert tender.ai_confidence == 90
        assert tender.quality_level == "A"
        assert tender.ai_industry == "汽车制造"

    def test_tender_info_with_raw_content(self):
        """测试TenderInfo包含原始内容"""
        raw_content = "这是原始网页内容..."
        tender = TenderInfo(
            title="测试招标",
            company_name="测试公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url="https://example.com/001",
            publish_date=datetime.now(),
            raw_content=raw_content
        )

        assert tender.raw_content == raw_content

    def test_tender_info_with_analyzed_at(self):
        """测试TenderInfo包含分析时间"""
        analyzed_at = datetime(2026, 3, 23, 10, 30, 0)
        tender = TenderInfo(
            title="测试招标",
            company_name="测试公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url="https://example.com/001",
            publish_date=datetime.now(),
            analyzed_at=analyzed_at
        )

        assert tender.analyzed_at == analyzed_at

    def test_tender_info_ai_summary(self):
        """测试TenderInfo AI摘要"""
        tender = TenderInfo(
            title="测试招标",
            company_name="测试公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url="https://example.com/001",
            publish_date=datetime.now(),
            ai_summary="比亚迪寻找海运物流服务商"
        )

        assert tender.ai_summary == "比亚迪寻找海运物流服务商"

    def test_tender_info_quality_levels(self):
        """测试不同质量等级"""
        for level in ["A", "B", "C"]:
            tender = TenderInfo(
                title="测试招标",
                company_name="测试公司",
                industry=IndustryType.AUTOMOTIVE,
                source_type=SourceType.OFFICIAL,
                source_url=f"https://example.com/{level}",
                publish_date=datetime.now(),
                quality_level=level
            )
            assert tender.quality_level == level

    def test_tender_info_backward_compatible(self):
        """测试向后兼容 - 不提供AI字段也能创建"""
        tender = TenderInfo(
            title="测试招标",
            company_name="测试公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url="https://example.com/001",
            publish_date=datetime.now()
        )

        # 新字段应该是可选的
        assert tender.is_logistics_company is None
        assert tender.ai_industry is None
        assert tender.ai_confidence is None
        assert tender.ai_relevance_score is None
        assert tender.quality_level is None
        assert tender.ai_summary is None
        assert tender.analyzed_at is None
        assert tender.raw_content is None
