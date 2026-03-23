"""
物流关键词过滤器

专门为货代公司设计，筛选包含物流、海运、货运等关键词的招标信息
"""
from typing import List, Set
from src.models.tender import TenderInfo


class LogisticsKeywordFilter:
    """
    物流关键词过滤器

    筛选包含物流相关关键词的招标信息，帮助货代公司找到潜在客户
    """

    # 物流相关关键词
    LOGISTICS_KEYWORDS = {
        # 核心关键词
        '物流', '货运', '货代', '运输', '配送',

        # 海运相关
        '海运', '海运', '船运', '航运', '集装箱', '柜', '码头', '港口',
        '进口', '出口', '外贸', '跨境', '清关', '报关', '报检',

        # 空运相关
        '空运', '航空', '机场', '航班',

        # 铁路相关
        '铁路', '高铁', '班列', '中欧班列',

        # 仓储相关
        '仓储', '仓库', '仓储服务', '库存', '配送中心',

        # 快递相关
        '快递', '快运', '速递',

        # 供应链相关
        '供应链', '采购物流', '生产物流', '销售物流',

        # 英文关键词
        'logistics', 'shipping', 'freight', 'cargo', 'transport',
        'warehouse', 'supply chain', 'forwarding', 'customs',

        # 相关服务
        '拖车', '运输服务', '运输公司', '承运商', '承运',
        '物流服务商', '物流公司', '货运代理',
    }

    # 排除关键词（货代同行等不需要的）
    EXCLUDE_KEYWORDS = {
        '货代招聘', '货代公司招聘', '物流招聘', '运输招聘',
        '招聘货代', '招聘物流', '招聘司机', '招聘快递',
        '货代培训', '物流培训', '司机培训',
        '货代软件', '物流软件', '物流系统',
        '货代展会', '物流展会',
        '物流地产', '仓库出租', '仓库租赁',
    }

    @classmethod
    def matches_logistics(cls, tender: TenderInfo) -> tuple[bool, str]:
        """
        判断招标信息是否匹配物流关键词

        Args:
            tender: 招标信息

        Returns:
            tuple: (是否匹配, 匹配的关键词)
        """
        # 合并标题和描述进行搜索
        text = f"{tender.title} {tender.description or ''}".lower()

        # 检查排除关键词
        for exclude_kw in cls.EXCLUDE_KEYWORDS:
            if exclude_kw in text:
                return False, f"排除: {exclude_kw}"

        # 检查匹配关键词
        matched_keywords = set()
        for keyword in cls.LOGISTICS_KEYWORDS:
            if keyword.lower() in text:
                matched_keywords.add(keyword)

        if matched_keywords:
            return True, ", ".join(list(matched_keywords)[:5])  # 最多显示5个关键词

        return False, "无匹配关键词"

    @classmethod
    def filter_tenders(cls, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """
        过滤招标信息，只保留物流相关的

        Args:
            tenders: 招标信息列表

        Returns:
            List[TenderInfo]: 过滤后的招标信息列表
        """
        filtered = []
        for tender in tenders:
            matches, reason = cls.matches_logistics(tender)
            if matches:
                filtered.append(tender)

        return filtered

    @classmethod
    def filter_with_details(cls, tenders: List[TenderInfo]) -> List[dict]:
        """
        过滤招标信息并返回详细匹配信息

        Args:
            tenders: 招标信息列表

        Returns:
            List[dict]: 包含招标信息和匹配详情的字典列表
        """
        results = []
        for tender in tenders:
            matches, reason = cls.matches_logistics(tender)
            if matches:
                results.append({
                    'tender': tender,
                    'matched_keywords': reason,
                    'relevance': cls._calculate_relevance(tender, reason)
                })

        # 按相关性排序
        results.sort(key=lambda x: x['relevance'], reverse=True)
        return results

    @classmethod
    def _calculate_relevance(cls, tender: TenderInfo, matched_keywords: str) -> float:
        """
        计算相关性评分

        Args:
            tender: 招标信息
            matched_keywords: 匹配的关键词

        Returns:
            float: 相关性评分 (0-100)
        """
        score = 0.0
        text = tender.title.lower()

        # 核心关键词权重更高
        core_keywords = ['海运', '空运', '铁路', '物流', '货运', '货代',
                        'shipping', 'logistics', 'freight']
        for kw in core_keywords:
            if kw in text:
                score += 30

        # 集装箱、报关等中等权重
        medium_keywords = ['集装箱', '报关', '清关', '进口', '出口',
                          'warehouse', 'customs', 'container']
        for kw in medium_keywords:
            if kw in text:
                score += 15

        # 其他关键词低权重
        keyword_count = len(matched_keywords.split(', '))
        score += min(keyword_count * 5, 20)

        return min(score, 100.0)
