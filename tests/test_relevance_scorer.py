"""
相关性打分器测试

测试招标信息质量评估功能
"""
import pytest
from src.services.relevance_scorer import RelevanceScorer


class TestRelevanceScorer:
    """相关性打分器测试类"""

    def setup_method(self):
        """每个测试方法前初始化"""
        self.scorer = RelevanceScorer()

    def test_score_export_keywords(self):
        """测试出口相关关键词加分"""
        score = self.scorer.score(
            title="比亚迪出口海运招标",
            company="比亚迪股份有限公司",
            description="寻找国际物流供应商"
        )
        assert score >= 40  # 出口+海运+招标应得较高分

    def test_score_negative_keywords(self):
        """测试负面关键词减分"""
        score = self.scorer.score(
            title="货代公司招聘",
            company="XX货代有限公司",
            description="招聘业务员"
        )
        assert score < 0  # 应该是负分

    def test_score_manufacturing_company(self):
        """测试制造企业加分"""
        score = self.scorer.score(
            title="物流服务采购",
            company="比亚迪汽车工业有限公司",
            description="采购海运物流服务"
        )
        assert score >= 35  # 制造企业+物流采购

    def test_get_score_breakdown(self):
        """测试获取分数明细"""
        result = self.scorer.score_with_breakdown(
            title="出口物流招标",
            company="测试制造公司",
            description="需要海运服务"
        )
        assert "total" in result
        assert "breakdown" in result
        assert result["total"] >= 0

    def test_is_relevant_with_high_score(self):
        """测试高分数据判断为相关"""
        is_relevant = self.scorer.is_relevant(
            title="出口海运招标",
            company="比亚迪股份有限公司",
            description="国际物流服务采购"
        )
        assert is_relevant is True

    def test_is_relevant_with_low_score(self):
        """测试低分数据判断为不相关"""
        is_relevant = self.scorer.is_relevant(
            title="招聘信息",
            company="XX货代公司",
            description="招聘业务员"
        )
        assert is_relevant is False

    def test_empty_inputs(self):
        """测试空输入"""
        score = self.scorer.score("", "", "")
        assert score == 0

    def test_sea_freight_keywords(self):
        """测试海运关键词加分"""
        score = self.scorer.score(
            title="海运服务招标",
            company="测试公司",
            description="需要海运服务"
        )
        # 海运出现2次，每次+20
        assert score >= 20

    def test_international_keywords(self):
        """测试国际相关关键词加分"""
        score = self.scorer.score(
            title="国际物流服务采购",
            company="测试公司",
            description="需要国际货运"
        )
        # 国际+国际货运
        assert score >= 20

    def test_competitor_company_penalty(self):
        """测试同行公司名称减分"""
        score = self.scorer.score(
            title="招标公告",
            company="XX货代公司",
            description="物流服务"
        )
        # 货代公司应该被减分
        assert score < 0

    def test_recruitment_penalty(self):
        """测试招聘信息减分"""
        score = self.scorer.score(
            title="公司招聘公告",
            company="测试公司",
            description="招聘物流专员"
        )
        # 招聘应该被减分
        assert score < 0

    def test_tender_keywords(self):
        """测试招标相关关键词加分"""
        score = self.scorer.score(
            title="招标公告",
            company="测试公司",
            description=""
        )
        # 招标+20
        assert score >= 20

    def test_procurement_keywords(self):
        """测试采购关键词加分"""
        score = self.scorer.score(
            title="采购公告",
            company="测试公司",
            description=""
        )
        # 采购+15
        assert score >= 15

    def test_manufacturing_company_keywords(self):
        """测试制造企业关键词加分"""
        score = self.scorer.score(
            title="物流招标",
            company="XX制造有限公司",
            description=""
        )
        # 制造+15，招标+20
        assert score >= 30

    def test_known_manufacturing_company(self):
        """测试知名制造企业加分"""
        score = self.scorer.score(
            title="物流招标",
            company="比亚迪股份有限公司",
            description=""
        )
        # 比亚迪是知名制造企业，应该得到额外加分
        assert score >= 30

    def test_breakdown_structure(self):
        """测试分数明细结构"""
        result = self.scorer.score_with_breakdown(
            title="出口招标",
            company="制造公司",
            description="海运服务"
        )
        # 检查明细包含必要字段
        assert isinstance(result["breakdown"], list)
        # 检查每个明细项都有必要字段
        for item in result["breakdown"]:
            assert "keyword" in item
            assert "score" in item
            assert "source" in item  # title, company, or description

    def test_multiple_positive_keywords(self):
        """测试多个正向关键词累加"""
        score = self.scorer.score(
            title="出口招标",
            company="制造公司",
            description="海运服务采购"
        )
        # 出口+20，招标+20，制造+15，海运+20，采购+15 = 90
        assert score >= 70

    def test_multiple_negative_keywords(self):
        """测试多个负向关键词累加"""
        score = self.scorer.score(
            title="招聘信息",
            company="货代公司",
            description="招聘货代业务员"
        )
        # 多个负向关键词应该累加减分
        assert score < -30

    def test_case_insensitive(self):
        """测试大小写不敏感"""
        score1 = self.scorer.score(
            title="EXPORT TENDER",
            company="Test Company",
            description="SEA FREIGHT"
        )
        score2 = self.scorer.score(
            title="export tender",
            company="test company",
            description="sea freight"
        )
        # 大小写应该不影响分数
        assert score1 == score2

    def test_partial_keyword_no_match(self):
        """测试部分关键词不匹配"""
        # "出口"应该匹配，但"出"或"口"单独不应该
        score = self.scorer.score(
            title="出入口管理",
            company="测试公司",
            description=""
        )
        # "出入口"不应该匹配"出口"，分数应该较低
        assert score < 20

    def test_default_threshold(self):
        """测试默认阈值"""
        # 默认阈值应该是0，即分数>=0为相关
        assert self.scorer.threshold == 0

    def test_custom_threshold(self):
        """测试自定义阈值"""
        custom_scorer = RelevanceScorer(threshold=20)
        is_relevant = custom_scorer.is_relevant(
            title="普通公告",
            company="测试公司",
            description=""
        )
        # 没有正向关键词，分数为0，低于阈值20
        assert is_relevant is False

    def test_domestic_keywords_penalty(self):
        """测试国内业务关键词减分"""
        score = self.scorer.score(
            title="国内物流招标",
            company="测试公司",
            description="国内运输服务"
        )
        # 国内相关关键词应该减分
        assert score < 0

    def test_intermediary_keywords_penalty(self):
        """测试中间同行关键词减分"""
        score = self.scorer.score(
            title="物流公司招标",
            company="测试公司",
            description="货运代理服务"
        )
        # 物流公司、货运代理等应该减分
        assert score < 0

    def test_priority_customer_keywords(self):
        """测试优质客户关键词加分"""
        score = self.scorer.score(
            title="物流招标",
            company="世界500强企业",
            description=""
        )
        # 500强关键词应该加分
        assert score > 0

    def test_contact_info_bonus(self):
        """测试联系信息加分"""
        score = self.scorer.score(
            title="招标公告",
            company="测试公司",
            description="联系人：张先生 电话：13800138000"
        )
        # 包含联系信息应该有加分
        assert score >= 25  # 招标+20 + 联系信息加分


class TestScoringRules:
    """打分规则详细测试"""

    def setup_method(self):
        self.scorer = RelevanceScorer()

    def test_export_keyword_positions(self):
        """测试出口关键词在不同位置的得分"""
        # 在标题中
        score_title = self.scorer.score(
            title="出口招标",
            company="测试公司",
            description=""
        )
        # 在公司名中
        score_company = self.scorer.score(
            title="招标",
            company="出口贸易公司",
            description=""
        )
        # 在描述中
        score_desc = self.scorer.score(
            title="招标",
            company="测试公司",
            description="出口业务"
        )
        # 都应该得到相同的分数
        assert score_title == score_company == score_desc

    def test_negative_dominates_positive(self):
        """测试负向关键词优先级高于正向"""
        score = self.scorer.score(
            title="出口海运招标",
            company="货代公司",
            description="招聘业务员"
        )
        # 虽然有出口、海运、招标等正向词
        # 但货代公司、招聘的负分应该使总分<0
        assert score < 0

    def test_scoring_rule_coverage(self):
        """测试打分规则覆盖"""
        # 确保所有规则都有定义
        assert len(self.scorer.POSITIVE_RULES) > 0
        assert len(self.scorer.NEGATIVE_RULES) > 0

        # 检查规则结构
        for rule in self.scorer.POSITIVE_RULES:
            assert hasattr(rule, 'keyword')
            assert hasattr(rule, 'score')
            assert hasattr(rule, 'description')
            assert rule.score > 0  # 正向规则分数应该为正

        for rule in self.scorer.NEGATIVE_RULES:
            assert hasattr(rule, 'keyword')
            assert hasattr(rule, 'score')
            assert hasattr(rule, 'description')
            assert rule.score < 0  # 负向规则分数应该为负


class TestEdgeCases:
    """边界情况测试"""

    def setup_method(self):
        self.scorer = RelevanceScorer()

    def test_none_description(self):
        """测试描述为None"""
        score = self.scorer.score(
            title="招标",
            company="测试公司",
            description=None
        )
        # 应该正常处理，不抛异常
        assert isinstance(score, int)

    def test_very_long_text(self):
        """测试超长文本"""
        long_title = "出口" * 1000
        score = self.scorer.score(
            title=long_title,
            company="测试公司",
            description=""
        )
        # 应该正常处理
        assert isinstance(score, int)

    def test_special_characters(self):
        """测试特殊字符"""
        score = self.scorer.score(
            title="【出口】招标公告！@#$%",
            company="测试公司（制造）",
            description=""
        )
        # 应该正常处理特殊字符
        assert score >= 0

    def test_chinese_english_mixed(self):
        """测试中英文混合"""
        score = self.scorer.score(
            title="Export招标公告",
            company="测试公司",
            description=""
        )
        # 应该能识别英文关键词
        assert score >= 0
