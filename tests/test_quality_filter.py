# tests/test_quality_filter.py
"""
质量过滤器测试
"""
import pytest
from datetime import datetime, timedelta
from src.processors.quality_filter import QualityFilter, FilterResult, QualityLevel
from src.services.ai_analyzer import TenderAnalysisResult, ContactInfo


@pytest.fixture
def filter_instance():
    return QualityFilter()


@pytest.fixture
def high_quality_result():
    """高质量分析结果"""
    return TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(name="张三", phone="13800138000", email="test@test.com"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=85,
        confidence=90,
        summary="比亚迪寻找海运物流服务商"
    )


@pytest.fixture
def logistics_company_result():
    """货代公司结果"""
    return TenderAnalysisResult(
        is_logistics_company=True,
        industry="物流",
        contact=ContactInfo(name="李四", phone="13900139000"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=70,
        confidence=85,
        summary="某某货代公司招标"
    )


@pytest.fixture
def low_relevance_result():
    """低相关性结果"""
    return TenderAnalysisResult(
        is_logistics_company=False,
        industry="电子",
        contact=None,
        deadline=None,
        relevance_score=30,
        confidence=60,
        summary="某公司采购办公用品"
    )


@pytest.fixture
def expired_result():
    """已过期结果"""
    return TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(phone="13800138000"),
        deadline=datetime.now() - timedelta(days=1),  # 昨天过期
        relevance_score=80,
        confidence=85,
        summary="已过期招标"
    )


@pytest.fixture
def low_confidence_result():
    """低置信度结果"""
    return TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=ContactInfo(phone="13800138000"),
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=80,
        confidence=75,  # 70-80之间
        summary="置信度较低"
    )


@pytest.fixture
def missing_contact_result():
    """缺少联系方式结果"""
    return TenderAnalysisResult(
        is_logistics_company=False,
        industry="汽车制造",
        contact=None,  # 无联系方式
        deadline=datetime.now() + timedelta(days=30),
        relevance_score=85,
        confidence=85,
        summary="无联系方式招标"
    )


class TestQualityFilter:
    """质量过滤器测试"""

    def test_filter_returns_structured_result(self, filter_instance, high_quality_result):
        """测试过滤器返回结构化结果"""
        result = filter_instance.filter(high_quality_result)

        assert isinstance(result, FilterResult)
        assert result.level == QualityLevel.A
        assert result.passed == True
        assert len(result.reject_reasons) == 0

    def test_filter_rejects_logistics_company(self, filter_instance, logistics_company_result):
        """测试过滤货代公司"""
        result = filter_instance.filter(logistics_company_result)

        assert result.passed == False
        assert result.level == QualityLevel.C
        assert any("货代" in reason or "物流公司" in reason for reason in result.reject_reasons)

    def test_filter_rejects_low_relevance(self, filter_instance, low_relevance_result):
        """测试过滤低相关性"""
        result = filter_instance.filter(low_relevance_result)

        assert result.passed == False
        assert result.level == QualityLevel.C
        assert any("相关性" in reason for reason in result.reject_reasons)

    def test_filter_rejects_expired(self, filter_instance, expired_result):
        """测试过滤已过期"""
        result = filter_instance.filter(expired_result)

        assert result.passed == False
        assert result.level == QualityLevel.C
        assert any("过期" in reason for reason in result.reject_reasons)

    def test_filter_classifies_level_b_for_missing_contact(self, filter_instance, missing_contact_result):
        """测试缺少联系方式降级为B级"""
        result = filter_instance.filter(missing_contact_result)

        assert result.passed == True
        assert result.level == QualityLevel.B
        assert any("联系方式" in warning for warning in result.warnings)

    def test_filter_classifies_level_b_for_low_confidence(self, filter_instance, low_confidence_result):
        """测试低置信度降级为B级"""
        result = filter_instance.filter(low_confidence_result)

        assert result.passed == True
        assert result.level == QualityLevel.B
        assert any("置信度" in warning for warning in result.warnings)

    def test_filter_level_a_requires_all_conditions(self, filter_instance):
        """测试A级需要满足所有条件"""
        # 满足所有A级条件
        result = TenderAnalysisResult(
            is_logistics_company=False,
            industry="汽车制造",
            contact=ContactInfo(phone="13800138000"),  # 有联系方式
            deadline=datetime.now() + timedelta(days=30),  # 未过期
            relevance_score=85,  # 高相关性
            confidence=90,  # 高置信度
            summary="完美招标"
        )

        filter_result = filter_instance.filter(result)

        assert filter_result.passed == True
        assert filter_result.level == QualityLevel.A
        assert len(filter_result.warnings) == 0


class TestQualityFilterBatch:
    """批量过滤测试"""

    def test_filter_batch_returns_statistics(self, filter_instance):
        """测试批量过滤返回统计"""
        results = [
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
        ]

        batch_result = filter_instance.filter_batch(results)

        assert batch_result["total"] == 4
        assert batch_result["passed"] == 2
        assert batch_result["rejected"] == 2
        assert batch_result["level_a"] == 1
        assert batch_result["level_b"] == 1


class TestQualityLevel:
    """质量等级测试"""

    def test_quality_level_values(self):
        """测试质量等级枚举值"""
        assert QualityLevel.A.value == "A"
        assert QualityLevel.B.value == "B"
        assert QualityLevel.C.value == "C"

    def test_quality_level_string_conversion(self):
        """测试质量等级字符串转换"""
        assert str(QualityLevel.A) == "QualityLevel.A"
        assert QualityLevel.A == "A"  # str enum 行为


class TestFilterResult:
    """过滤结果测试"""

    def test_filter_result_defaults(self):
        """测试过滤结果默认值"""
        result = FilterResult(
            passed=True,
            level=QualityLevel.A
        )

        assert result.passed == True
        assert result.level == QualityLevel.A
        assert result.reject_reasons == []
        assert result.warnings == []

    def test_filter_result_with_reasons(self):
        """测试带原因的过滤结果"""
        result = FilterResult(
            passed=False,
            level=QualityLevel.C,
            reject_reasons=["是货代/物流公司", "相关性过低(30<60)"],
            warnings=[]
        )

        assert result.passed == False
        assert len(result.reject_reasons) == 2
