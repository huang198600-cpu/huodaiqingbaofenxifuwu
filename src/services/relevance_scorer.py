"""
相关性打分器 - 评估招标信息的有效程度

根据招标信息的标题、公司名称、描述等字段，
计算相关性得分，用于评估数据质量。

打分规则：
1. 正向加分：出口、海运、招标、制造企业等关键词
2. 负向减分：货代公司、招聘、国内业务等关键词
"""
from typing import Dict, List, Optional
from dataclasses import dataclass
import re


@dataclass
class ScoringRule:
    """打分规则"""
    keyword: str
    score: int
    description: str


class RelevanceScorer:
    """
    招标信息相关性打分器

    用于评估招标信息对货代直客业务的价值。
    分数越高表示越可能是有效的直客招标信息。
    """

    # 正向加分规则
    POSITIVE_RULES: List[ScoringRule] = [
        # ===== 出口/国际相关 (+20) =====
        ScoringRule("出口", 20, "包含出口关键词"),
        ScoringRule("海运", 20, "包含海运关键词"),
        ScoringRule("国际物流", 20, "包含国际物流"),
        ScoringRule("国际货运", 20, "包含国际货运"),
        ScoringRule("外贸", 15, "包含外贸关键词"),
        ScoringRule("进出口", 15, "包含进出口关键词"),
        ScoringRule("跨境", 15, "包含跨境关键词"),
        ScoringRule("海外", 10, "包含海外关键词"),
        ScoringRule("global", 15, "包含global关键词"),
        ScoringRule("international", 15, "包含international关键词"),
        ScoringRule("export", 15, "包含export关键词"),

        # ===== 招标/采购相关 (+20) =====
        ScoringRule("招标", 20, "包含招标关键词"),
        ScoringRule("采购", 15, "包含采购关键词"),
        ScoringRule("投标", 15, "包含投标关键词"),
        ScoringRule("询价", 10, "包含询价关键词"),
        ScoringRule("比价", 10, "包含比价关键词"),
        ScoringRule("竞价", 10, "包含竞价关键词"),
        ScoringRule("tender", 15, "包含tender关键词"),
        ScoringRule("bidding", 15, "包含bidding关键词"),
        ScoringRule("procurement", 15, "包含procurement关键词"),

        # ===== 物流服务相关 (+15) =====
        ScoringRule("物流服务", 15, "包含物流服务"),
        ScoringRule("货运服务", 15, "包含货运服务"),
        ScoringRule("运输服务", 15, "包含运输服务"),
        ScoringRule("货代服务", 10, "包含货代服务"),
        ScoringRule("船务", 10, "包含船务关键词"),
        ScoringRule("fcl", 10, "包含FCL整箱"),
        ScoringRule("lcl", 10, "包含LCL拼箱"),
        ScoringRule("freight", 10, "包含freight关键词"),
        ScoringRule("shipping", 10, "包含shipping关键词"),
        ScoringRule("logistics", 10, "包含logistics关键词"),

        # ===== 制造企业特征 (+15) =====
        ScoringRule("制造", 15, "包含制造关键词"),
        ScoringRule("实业", 15, "包含实业关键词"),
        ScoringRule("工业", 15, "包含工业关键词"),
        ScoringRule("科技", 10, "包含科技关键词"),
        ScoringRule("集团", 10, "包含集团关键词"),
        ScoringRule("股份", 10, "包含股份关键词"),
        ScoringRule("控股", 10, "包含控股关键词"),
        ScoringRule("manufacturing", 15, "包含manufacturing关键词"),
        ScoringRule("industrial", 10, "包含industrial关键词"),
        ScoringRule("industry", 10, "包含industry关键词"),

        # ===== 知名制造企业 (+25) =====
        ScoringRule("比亚迪", 25, "比亚迪是优质直客"),
        ScoringRule("BYD", 25, "BYD是优质直客"),
        ScoringRule("华为", 25, "华为是优质直客"),
        ScoringRule("Huawei", 25, "Huawei是优质直客"),
        ScoringRule("小米", 25, "小米是优质直客"),
        ScoringRule("Xiaomi", 25, "Xiaomi是优质直客"),
        ScoringRule("格力", 25, "格力是优质直客"),
        ScoringRule("海尔", 25, "海尔是优质直客"),
        ScoringRule("美的", 25, "美的是优质直客"),
        ScoringRule("联想", 25, "联想是优质直客"),
        ScoringRule("吉利", 25, "吉利是优质直客"),
        ScoringRule("长城汽车", 25, "长城汽车是优质直客"),
        ScoringRule("长安汽车", 25, "长安汽车是优质直客"),
        ScoringRule("上汽", 25, "上汽是优质直客"),
        ScoringRule("东风", 20, "东风是优质直客"),
        ScoringRule("一汽", 20, "一汽是优质直客"),

        # ===== 优质客户特征 (+15) =====
        ScoringRule("世界500强", 15, "世界500强企业"),
        ScoringRule("500强", 15, "500强企业"),
        ScoringRule("上市公司", 10, "上市公司"),
        ScoringRule("龙头企业", 10, "龙头企业"),
        ScoringRule("大型企业", 8, "大型企业"),

        # ===== 联系信息 (+5) =====
        ScoringRule("联系人", 5, "包含联系信息"),
        ScoringRule("联系电话", 5, "包含联系电话"),
        ScoringRule("邮箱", 3, "包含邮箱"),
        ScoringRule("电话", 3, "包含电话"),
    ]

    # 负向减分规则
    NEGATIVE_RULES: List[ScoringRule] = [
        # ===== 同行公司 (-50) =====
        ScoringRule("货代公司", -50, "包含货代公司"),
        ScoringRule("货运代理公司", -50, "包含货运代理公司"),
        ScoringRule("freight forwarder", -50, "包含freight forwarder"),
        ScoringRule("物流公司投标", -50, "物流公司投标"),
        ScoringRule("货运公司投标", -50, "货运公司投标"),
        ScoringRule("3PL", -45, "第三方物流"),
        ScoringRule("货代有限公司", -50, "货代有限公司"),
        ScoringRule("国际货运代理", -45, "国际货运代理"),
        ScoringRule("国际物流公司", -45, "国际物流公司"),
        ScoringRule("物流公司", -40, "物流公司"),
        ScoringRule("货运代理", -40, "货运代理"),

        # ===== 招聘相关 (-40) =====
        ScoringRule("招聘", -40, "包含招聘关键词"),
        ScoringRule("招工", -40, "包含招工关键词"),
        ScoringRule("求职", -40, "包含求职关键词"),
        ScoringRule("应聘", -40, "包含应聘关键词"),
        ScoringRule("recruit", -40, "包含recruit关键词"),
        ScoringRule("hiring", -40, "包含hiring关键词"),
        ScoringRule("job", -35, "包含job关键词"),
        ScoringRule("招人", -35, "包含招人关键词"),
        ScoringRule("诚聘", -35, "包含诚聘关键词"),
        ScoringRule("急聘", -35, "包含急聘关键词"),

        # ===== 国内业务 (-35) =====
        ScoringRule("国内物流", -35, "国内物流业务"),
        ScoringRule("国内运输", -35, "国内运输业务"),
        ScoringRule("国内货运", -35, "国内货运业务"),
        ScoringRule("公路运输", -25, "公路运输业务"),
        ScoringRule("铁路运输", -25, "铁路运输业务"),
        ScoringRule("陆运", -25, "陆运业务"),
        ScoringRule("省内", -20, "省内业务"),
        ScoringRule("市内", -20, "市内业务"),
        ScoringRule("同城", -20, "同城业务"),
        ScoringRule("国内配送", -35, "国内配送业务"),
        ScoringRule("最后一公里", -35, "最后一公里"),
        ScoringRule("干线运输", -25, "干线运输"),
        ScoringRule("支线运输", -25, "支线运输"),

        # ===== 中间同行 (-40) =====
        ScoringRule("报关公司", -40, "报关公司"),
        ScoringRule("清关公司", -40, "清关公司"),
        ScoringRule("报关行", -40, "报关行"),
        ScoringRule("拖车公司", -35, "拖车公司"),
        ScoringRule("仓储公司", -35, "仓储公司"),
        ScoringRule("供应链公司", -35, "供应链公司"),
        ScoringRule("快递公司", -35, "快递公司"),
        ScoringRule("速运公司", -35, "速运公司"),

        # ===== 船司相关 (-50) =====
        ScoringRule("船公司", -50, "船公司"),
        ScoringRule("船东", -50, "船东"),
        ScoringRule("carrier", -50, "carrier"),
        ScoringRule("无船承运人", -50, "无船承运人"),
        ScoringRule("NVOCC", -50, "NVOCC"),
        ScoringRule("中远海运", -50, "中远海运"),
        ScoringRule("马士基", -50, "马士基"),
        ScoringRule("maersk", -50, "maersk"),
        ScoringRule("msc", -45, "MSC"),
        ScoringRule("达飞轮船", -50, "达飞轮船"),
        ScoringRule("cma cgm", -50, "CMA CGM"),
        ScoringRule("长荣海运", -50, "长荣海运"),
        ScoringRule("evergreen", -45, "evergreen"),
        ScoringRule("赫伯罗特", -50, "赫伯罗特"),
        ScoringRule("hapag-lloyd", -50, "hapag-lloyd"),
        ScoringRule("海洋网联", -50, "海洋网联"),
        ScoringRule("东方海外", -50, "东方海外"),
        ScoringRule("oocl", -45, "OOCL"),

        # ===== 集装箱业务 (-35) =====
        ScoringRule("集装箱运输", -35, "集装箱运输"),
        ScoringRule("集装箱租赁", -35, "集装箱租赁"),
        ScoringRule("集装箱船", -35, "集装箱船"),
        ScoringRule("集装箱码头", -35, "集装箱码头"),

        # ===== 无关信息 (-25) =====
        ScoringRule("培训", -25, "培训信息"),
        ScoringRule("咨询", -20, "咨询服务"),
        ScoringRule("软件", -20, "软件相关"),
        ScoringRule("系统", -15, "系统相关"),
        ScoringRule("平台", -15, "平台相关"),
    ]

    def __init__(self, threshold: int = 0):
        """
        初始化打分器

        Args:
            threshold: 相关性阈值，分数 >= threshold 视为相关
        """
        self.threshold = threshold
        # 预编译正则表达式以提高性能
        self._positive_patterns = self._compile_patterns(self.POSITIVE_RULES)
        self._negative_patterns = self._compile_patterns(self.NEGATIVE_RULES)

    def _compile_patterns(self, rules: List[ScoringRule]) -> Dict[str, re.Pattern]:
        """编译正则表达式模式"""
        patterns = {}
        for rule in rules:
            # 使用 word boundary 或直接匹配
            # 对于中文，直接匹配；对于英文，使用 word boundary
            if re.match(r'^[a-zA-Z0-9]+$', rule.keyword):
                # 英文关键词，使用 word boundary
                pattern = re.compile(r'\b' + re.escape(rule.keyword) + r'\b', re.IGNORECASE)
            else:
                # 中文关键词，直接匹配
                pattern = re.compile(re.escape(rule.keyword), re.IGNORECASE)
            patterns[rule.keyword] = pattern
        return patterns

    def score(self, title: str, company: str, description: str = "") -> int:
        """
        计算总分

        Args:
            title: 标题
            company: 公司名称
            description: 描述

        Returns:
            总分
        """
        result = self.score_with_breakdown(title, company, description)
        return result["total"]

    def score_with_breakdown(self, title: str, company: str, description: str = "") -> Dict:
        """
        计算总分并返回明细

        Args:
            title: 标题
            company: 公司名称
            description: 描述

        Returns:
            包含总分和明细的字典
        """
        # 处理空输入
        title = title or ""
        company = company or ""
        description = description or ""

        # 统一转换为小写进行匹配
        text_sources = {
            "title": title,
            "company": company,
            "description": description
        }

        breakdown = []
        total_score = 0
        matched_keywords = set()  # 避免重复计算同一关键词

        # 计算正向分数
        for rule in self.POSITIVE_RULES:
            if rule.keyword in matched_keywords:
                continue

            pattern = self._positive_patterns[rule.keyword]
            for source_name, source_text in text_sources.items():
                if pattern.search(source_text):
                    breakdown.append({
                        "keyword": rule.keyword,
                        "score": rule.score,
                        "description": rule.description,
                        "source": source_name,
                        "type": "positive"
                    })
                    total_score += rule.score
                    matched_keywords.add(rule.keyword)
                    break  # 同一关键词只计算一次

        # 计算负向分数
        for rule in self.NEGATIVE_RULES:
            if rule.keyword in matched_keywords:
                continue

            pattern = self._negative_patterns[rule.keyword]
            for source_name, source_text in text_sources.items():
                if pattern.search(source_text):
                    breakdown.append({
                        "keyword": rule.keyword,
                        "score": rule.score,
                        "description": rule.description,
                        "source": source_name,
                        "type": "negative"
                    })
                    total_score += rule.score
                    matched_keywords.add(rule.keyword)
                    break  # 同一关键词只计算一次

        return {
            "total": total_score,
            "breakdown": breakdown
        }

    def is_relevant(self, title: str, company: str, description: str = "") -> bool:
        """
        判断是否相关（分数 >= 阈值）

        Args:
            title: 标题
            company: 公司名称
            description: 描述

        Returns:
            是否相关
        """
        score = self.score(title, company, description)
        return score >= self.threshold

    def get_score_level(self, score: int) -> str:
        """
        获取分数等级

        Args:
            score: 分数

        Returns:
            等级描述
        """
        if score >= 80:
            return "优秀"
        elif score >= 50:
            return "良好"
        elif score >= 30:
            return "一般"
        elif score >= 0:
            return "较差"
        else:
            return "无效"

    def get_positive_keywords(self) -> List[str]:
        """获取所有正向关键词列表"""
        return [rule.keyword for rule in self.POSITIVE_RULES]

    def get_negative_keywords(self) -> List[str]:
        """获取所有负向关键词列表"""
        return [rule.keyword for rule in self.NEGATIVE_RULES]


# 单例实例
relevance_scorer = RelevanceScorer()
