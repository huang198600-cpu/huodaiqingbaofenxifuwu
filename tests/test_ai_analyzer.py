# tests/test_ai_analyzer.py
"""
AI分析服务测试 - 使用mock避免真实API调用
"""
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, patch, MagicMock
from src.services.ai_analyzer import AIAnalyzer, TenderAnalysisResult, ContactInfo


@pytest.fixture
def mock_glm_response_high_quality():
    """Mock高质量响应"""
    return '''{"is_logistics_company": false, "industry": "汽车制造", "contact": {"name": "张三", "phone": "13800138000", "email": "zhangsan@byd.com"}, "deadline": "2026-04-15", "relevance_score": 85, "confidence": 90, "summary": "比亚迪寻找海运物流服务商"}'''


@pytest.fixture
def mock_glm_response_logistics_company():
    """Mock货代公司响应"""
    return '''{"is_logistics_company": true, "industry": "物流", "contact": {"name": "李四", "phone": "13900139000", "email": null}, "deadline": "2026-04-20", "relevance_score": 70, "confidence": 85, "summary": "某某货代公司招标"}'''


@pytest.fixture
def mock_glm_response_missing_fields():
    """Mock缺失字段响应"""
    return '''{"is_logistics_company": false, "industry": "未知", "contact": null, "deadline": null, "relevance_score": 50, "confidence": 40, "summary": "信息不完整"}'''


class TestAIAnalyzer:
    """AI分析器测试"""

    def test_analyzer_init_with_api_key(self):
        """测试使用API Key初始化"""
        analyzer = AIAnalyzer(api_key="test_key")
        assert analyzer.api_key == "test_key"

    def test_analyzer_init_without_api_key(self):
        """测试没有API Key时抛出异常"""
        with patch.dict('os.environ', {'GLM_API_KEY': ''}, clear=True):
            with pytest.raises(ValueError, match="GLM_API_KEY 未配置"):
                AIAnalyzer()

    @pytest.mark.asyncio
    async def test_analyze_tender_returns_structured_result(self, mock_glm_response_high_quality):
        """测试AI分析返回结构化结果"""
        analyzer = AIAnalyzer(api_key="test_key")

        tender_data = {
            "title": "比亚迪国际物流招标公告",
            "source_url": "https://www.byd.com/purchase/001",
            "content": "比亚迪股份有限公司现面向社会招标国际物流服务商，主要负责出口欧洲市场的海运业务。联系人：张三，电话：13800138000，邮箱：zhangsan@byd.com。截止日期：2026-04-15。"
        }

        # Mock _call_glm 方法
        with patch.object(analyzer, '_call_glm', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = mock_glm_response_high_quality

            result = await analyzer.analyze(tender_data)

        assert isinstance(result, TenderAnalysisResult)
        assert result.is_logistics_company == False
        assert result.industry == "汽车制造"
        assert result.contact is not None
        assert result.contact.phone == "13800138000"
        assert result.contact.email == "zhangsan@byd.com"
        assert result.relevance_score == 85
        assert result.confidence == 90
        assert result.summary == "比亚迪寻找海运物流服务商"

    @pytest.mark.asyncio
    async def test_analyze_tender_detects_logistics_company(self, mock_glm_response_logistics_company):
        """测试AI识别货代公司"""
        analyzer = AIAnalyzer(api_key="test_key")

        tender_data = {
            "title": "某某货代公司招聘",
            "source_url": "https://example.com/001",
            "content": "某某国际货运代理有限公司，专业提供海运、空运服务..."
        }

        with patch.object(analyzer, '_call_glm', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = mock_glm_response_logistics_company

            result = await analyzer.analyze(tender_data)

        assert result.is_logistics_company == True
        assert result.industry == "物流"

    @pytest.mark.asyncio
    async def test_analyze_tender_returns_null_for_missing_fields(self, mock_glm_response_missing_fields):
        """测试AI对缺失字段返回null，不编造"""
        analyzer = AIAnalyzer(api_key="test_key")

        tender_data = {
            "title": "某公司招标",
            "source_url": "https://example.com/002",
            "content": "某公司现招标物流服务商"  # 无联系方式、无截止日期
        }

        with patch.object(analyzer, '_call_glm', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = mock_glm_response_missing_fields

            result = await analyzer.analyze(tender_data)

        assert result.contact is None
        assert result.deadline is None
        assert result.confidence == 40  # 置信度较低
        assert result.relevance_score == 50

    @pytest.mark.asyncio
    async def test_analyze_batch_processes_multiple_tenders(self, mock_glm_response_high_quality):
        """测试批量分析"""
        analyzer = AIAnalyzer(api_key="test_key")

        tenders = [
            {"title": "招标1", "source_url": "url1", "content": "内容1"},
            {"title": "招标2", "source_url": "url2", "content": "内容2"},
        ]

        with patch.object(analyzer, '_call_glm', new_callable=AsyncMock) as mock_call:
            mock_call.return_value = mock_glm_response_high_quality

            results = await analyzer.analyze_batch(tenders)

        assert len(results) == 2
        assert all(isinstance(r, TenderAnalysisResult) for r in results)

    def test_parse_response_handles_markdown_code_block(self):
        """测试解析markdown代码块格式的响应"""
        analyzer = AIAnalyzer(api_key="test_key")

        markdown_response = '''```json
{"is_logistics_company": false, "industry": "电子", "contact": {"phone": "13800000000"}, "deadline": null, "relevance_score": 70, "confidence": 80, "summary": "测试"}
```'''

        result = analyzer._parse_response(markdown_response)

        assert result.industry == "电子"
        assert result.contact.phone == "13800000000"

    def test_parse_response_handles_invalid_json(self):
        """测试解析无效JSON时返回低置信度结果"""
        analyzer = AIAnalyzer(api_key="test_key")

        invalid_response = "这不是JSON"

        result = analyzer._parse_response(invalid_response)

        assert result.confidence == 0
        assert result.relevance_score == 0
        assert result.summary == "解析失败"


class TestContactInfo:
    """联系方式模型测试"""

    def test_contact_info_with_all_fields(self):
        """测试完整联系方式"""
        contact = ContactInfo(name="张三", phone="13800138000", email="test@test.com")
        assert contact.name == "张三"
        assert contact.phone == "13800138000"
        assert contact.email == "test@test.com"

    def test_contact_info_with_partial_fields(self):
        """测试部分联系方式"""
        contact = ContactInfo(phone="13800138000")
        assert contact.name is None
        assert contact.phone == "13800138000"
        assert contact.email is None


class TestTenderAnalysisResult:
    """分析结果模型测试"""

    def test_result_with_all_fields(self):
        """测试完整分析结果"""
        contact = ContactInfo(name="张三", phone="13800138000")
        result = TenderAnalysisResult(
            is_logistics_company=False,
            industry="汽车制造",
            contact=contact,
            deadline=datetime(2026, 4, 15),
            relevance_score=85,
            confidence=90,
            summary="测试摘要"
        )

        assert result.is_logistics_company == False
        assert result.industry == "汽车制造"
        assert result.confidence == 90

    def test_result_with_minimal_fields(self):
        """测试最小分析结果"""
        result = TenderAnalysisResult(
            is_logistics_company=False,
            industry="未知",
            relevance_score=0,
            confidence=0,
            summary=""
        )

        assert result.contact is None
        assert result.deadline is None
