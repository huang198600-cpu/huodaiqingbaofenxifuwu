# tests/test_e2e_pipeline.py
"""
端到端测试 - 验证完整数据流水线

测试流程:
1. 采集 → AI分析 → 质量过滤 → 推送
"""

import pytest
from datetime import datetime
from unittest.mock import MagicMock, patch, AsyncMock
from src.processors.analysis_pipeline import AnalysisPipeline
from src.processors.quality_filter import QualityFilter, QualityLevel
from src.services.ai_analyzer import AIAnalyzer, TenderAnalysisResult, ContactInfo


class TestE2EPipeline:
    """端到端测试"""

    @pytest.fixture
    def sample_tenders(self):
        """示例招标数据"""
        return [
            {
                "title": "比亚迪国际物流招标公告",
                "source_url": "https://www.byd.com/tender/001",
                "content": "比亚迪股份有限公司现面向社会招标国际物流服务商，主要负责出口欧洲市场的海运业务。联系人：张三，电话：13800138000，邮箱：zhangsan@byd.com。截止日期：2026-04-15。",
                "company_name": "比亚迪股份有限公司",
                "industry": "automotive",
                "source_type": "official"
            },
            {
                "title": "某货代公司招聘物流专员",
                "source_url": "https://example.com/tender/002",
                "content": "某某国际货运代理有限公司，专业提供海运、空运服务，现招聘物流专员。",
                "company_name": "某某国际货运代理有限公司",
                "industry": "logistics",
                "source_type": "search"
            },
            {
                "title": "华为技术有限公司物流服务采购",
                "source_url": "https://www.huawei.com/purchase/003",
                "content": "华为技术有限公司现采购国际物流服务，要求有电子产品运输经验。",
                "company_name": "华为技术有限公司",
                "industry": "it",
                "source_type": "official"
            }
        ]

    @pytest.mark.asyncio
    async def test_e2e_high_quality_tender_passes(self, sample_tenders):
        """测试高质量招标通过完整流水线"""
        tender = sample_tenders[0]  # 比亚迪招标

        # Mock AI分析
        mock_analyzer = MagicMock(spec=AIAnalyzer)
        mock_analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
            is_logistics_company=False,
            industry="汽车制造",
            contact=ContactInfo(name="张三", phone="13800138000", email="zhangsan@byd.com"),
            deadline=datetime(2026, 4, 15),
            relevance_score=90,
            confidence=95,
            summary="比亚迪寻找海运物流服务商"
        ))

        pipeline = AnalysisPipeline(analyzer=mock_analyzer)
        result = await pipeline.process(tender)

        assert result["passed"] == True
        assert result["level"] == "A"
        assert result["analysis"].is_logistics_company == False

    @pytest.mark.asyncio
    async def test_e2e_logistics_company_rejected(self, sample_tenders):
        """测试货代公司被拒绝"""
        tender = sample_tenders[1]  # 货代公司

        # Mock AI分析
        mock_analyzer = MagicMock(spec=AIAnalyzer)
        mock_analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
            is_logistics_company=True,
            industry="物流",
            contact=None,
            deadline=None,
            relevance_score=70,
            confidence=80,
            summary="货代公司招聘"
        ))

        pipeline = AnalysisPipeline(analyzer=mock_analyzer)
        result = await pipeline.process(tender)

        assert result["passed"] == False
        assert "货代" in str(result["reject_reasons"]) or "物流" in str(result["reject_reasons"])

    @pytest.mark.asyncio
    async def test_e2e_missing_contact_downgrades(self, sample_tenders):
        """测试缺少联系方式降级为B级"""
        tender = sample_tenders[2]  # 华为招标（无联系方式）

        # Mock AI分析
        mock_analyzer = MagicMock(spec=AIAnalyzer)
        mock_analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
            is_logistics_company=False,
            industry="电子",
            contact=None,  # 无联系方式
            deadline=None,
            relevance_score=85,
            confidence=88,
            summary="华为采购物流服务"
        ))

        pipeline = AnalysisPipeline(analyzer=mock_analyzer)
        result = await pipeline.process(tender)

        assert result["passed"] == True
        assert result["level"] == "B"  # 降级
        assert "联系方式缺失" in result["warnings"]

    @pytest.mark.asyncio
    async def test_e2e_batch_processing(self, sample_tenders):
        """测试批量处理"""
        # Mock AI分析返回不同结果
        mock_analyzer = MagicMock(spec=AIAnalyzer)

        results = [
            TenderAnalysisResult(
                is_logistics_company=False,
                industry="汽车制造",
                contact=ContactInfo(phone="13800138000"),
                deadline=datetime(2026, 4, 15),
                relevance_score=90,
                confidence=95,
                summary="优质招标"
            ),
            TenderAnalysisResult(
                is_logistics_company=True,
                industry="物流",
                contact=None,
                deadline=None,
                relevance_score=70,
                confidence=80,
                summary="货代公司"
            ),
            TenderAnalysisResult(
                is_logistics_company=False,
                industry="电子",
                contact=None,
                deadline=None,
                relevance_score=85,
                confidence=88,
                summary="缺少联系方式"
            )
        ]

        mock_analyzer.analyze = AsyncMock(side_effect=results)

        pipeline = AnalysisPipeline(analyzer=mock_analyzer)
        batch_result = await pipeline.process_batch(sample_tenders)

        assert batch_result["total"] == 3
        assert batch_result["passed"] == 2  # 比亚迪(A) + 华为(B)
        assert batch_result["rejected"] == 1  # 货代
        assert batch_result["level_a"] == 1
        assert batch_result["level_b"] == 1

    @pytest.mark.asyncio
    async def test_e2e_quality_filter_rules(self):
        """测试质量过滤规则"""
        filter_instance = QualityFilter()

        # 规则1: 货代公司直接拒绝
        result1 = TenderAnalysisResult(
            is_logistics_company=True,
            industry="物流",
            contact=ContactInfo(phone="13800138000"),
            deadline=datetime(2026, 12, 31),
            relevance_score=90,
            confidence=95,
            summary="货代公司"
        )
        assert filter_instance.filter(result1).passed == False

        # 规则2: 相关性过低拒绝
        result2 = TenderAnalysisResult(
            is_logistics_company=False,
            industry="其他",
            contact=ContactInfo(phone="13800138000"),
            deadline=datetime(2026, 12, 31),
            relevance_score=50,  # < 60
            confidence=90,
            summary="不相关"
        )
        assert filter_instance.filter(result2).passed == False

        # 规则3: 已过期拒绝
        from datetime import timedelta
        result3 = TenderAnalysisResult(
            is_logistics_company=False,
            industry="汽车",
            contact=ContactInfo(phone="13800138000"),
            deadline=datetime.now() - timedelta(days=1),  # 昨天
            relevance_score=90,
            confidence=95,
            summary="已过期"
        )
        assert filter_instance.filter(result3).passed == False

        # 规则4: 高质量通过
        result4 = TenderAnalysisResult(
            is_logistics_company=False,
            industry="汽车制造",
            contact=ContactInfo(name="张三", phone="13800138000", email="test@test.com"),
            deadline=datetime.now() + timedelta(days=30),
            relevance_score=90,
            confidence=95,
            summary="优质招标"
        )
        filter_result = filter_instance.filter(result4)
        assert filter_result.passed == True
        assert filter_result.level == QualityLevel.A


class TestE2EIntegration:
    """端到端集成测试"""

    @pytest.mark.asyncio
    async def test_full_pipeline_flow(self):
        """测试完整流水线流程"""
        # 模拟完整流程：采集 → 分析 → 过滤 → 存储

        # 1. 采集数据
        raw_tenders = [
            {"title": "招标1", "source_url": "url1", "content": "内容1"},
            {"title": "招标2", "source_url": "url2", "content": "内容2"}
        ]

        # 2. Mock AI分析
        mock_analyzer = MagicMock(spec=AIAnalyzer)
        mock_analyzer.analyze = AsyncMock(return_value=TenderAnalysisResult(
            is_logistics_company=False,
            industry="汽车制造",
            contact=ContactInfo(phone="13800138000"),
            deadline=datetime(2026, 12, 31),
            relevance_score=85,
            confidence=90,
            summary="测试摘要"
        ))

        pipeline = AnalysisPipeline(analyzer=mock_analyzer)
        result = await pipeline.process_batch(raw_tenders)

        assert result["total"] == 2
        assert result["passed"] >= 0

    @pytest.mark.asyncio
    async def test_error_handling(self):
        """测试错误处理"""
        # Mock AI分析抛出异常
        mock_analyzer = MagicMock(spec=AIAnalyzer)
        mock_analyzer.analyze = AsyncMock(side_effect=Exception("API Error"))

        pipeline = AnalysisPipeline(analyzer=mock_analyzer)
        result = await pipeline.process({
            "title": "测试招标",
            "source_url": "https://example.com",
            "content": "测试内容"
        })

        # 应该返回失败结果而不是抛出异常
        assert result["passed"] == False
        assert "异常" in str(result["reject_reasons"]) or "Error" in str(result["reject_reasons"])
