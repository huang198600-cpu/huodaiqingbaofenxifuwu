"""
招标信息过滤器
根据业务要求过滤招标信息
核心原则：只采集直客招标，过滤中间同行
"""
from typing import List
from datetime import datetime, timedelta
from src.models.tender import TenderInfo


class TenderFilter:
    """招标信息过滤器 - 专注直客招标，过滤中间同行"""

    # ✅ 直客类型 - 制造企业关键词
    DIRECT_CUSTOMER_KEYWORDS = [
        "制造", "实业", "股份", "有限", "集团",
        "食品", "化工", "能源", "汽车", "电子",
        "贸易", "进出口", "外贸", "科技", "工业",
        "材料", "器械", "设备", "制品", "控股"
    ]

    # ✅ 直客行业 - 优先采集的行业
    DIRECT_CUSTOMER_INDUSTRIES = [
        "automotive",      # 汽车
        "manufacturing",   # 制造
        "energy",          # 能源
        "new_energy",      # 新能源
        "it",              # 科技
    ]

    # ❌ 中间同行 - 必须过滤
    INTERMEDIARY_KEYWORDS = [
        "货代公司", "货运代理公司", "freight forwarder",
        "物流公司投标", "货运公司投标", "3PL",
        "船公司", "船东", "carrier",
        "无船承运人", "NVOCC",
        "供应链公司", "供应链管理",
        "仓储公司", "快递公司", "速运公司",
        "报关公司", "清关公司",
        # 船司相关
        "中远海运", "中国远洋海运", "cosco", "中远",
        "中海集运", "中海集装箱", "cscl", "中海",
        "中集集团", "中国国际海运集装箱", "cimc", "中集",
        "马士基", "maersk", "msc",
        "达飞轮船", "cma cgm",
        "长荣海运", "evergreen",
        "赫伯罗特", "hapag-lloyd",
        "海洋网联", "one",
        "韩进海运", "hanjin",
        "东方海外", "oocl", "中远海运",
        "汉堡南美", "hamburg sud",
        "日本邮船", "nyk",
        "川崎汽船", "kawasaki k line",
        "商船三井", "mitsui osk",
        "太平船务", "pil",
        "高丽海运", "kmtc",
        "森罗商船", "sinokor",
        "宏海箱运", "rende",
        "海丰国际", "sitc",
        "中外运", "sinotrans",
        "中波公司", "chipolbrok",
        "安通控股", "安通物流",
        "信风海运", "信风",
        "海速航运",
        # 集装箱业务相关
        "集装箱", "container",
        "海运集装箱", "货柜",
        "冷藏集装箱", "罐式集装箱",
        "集装箱运输", "集装箱船",
        "集装箱租赁", "集装箱贸易",
        "集装箱码头", "集装箱堆场",
        "多式联运", "铁海联运",
        "江海联运", "陆海联运"
    ]

    # ❌ 国内业务 - 不采集
    DOMESTIC_KEYWORDS = [
        "国内物流", "国内运输", "国内货运",
        "公路运输", "铁路运输", "陆运",
        "省内", "市内", "同城",
        "国内配送", "最后一公里",
        "干线运输", "支线运输"
    ]

    def __init__(self, days_threshold: int = 5):
        """
        Args:
            days_threshold: 截止日期阈值（天），只保留截止日期 > 当前日期 + days_threshold 的数据
        """
        self.days_threshold = days_threshold
        self.deadline_threshold = datetime.now() + timedelta(days=days_threshold)

    def filter_tenders(self, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """综合过滤招标信息 - 只保留直客"""
        filtered = []

        for tender in tenders:
            if not self._check_deadline(tender):
                print(f"✗ 过滤（临近过期）: {tender.title[:50]}...")
                continue

            if self._is_domestic_business(tender):
                print(f"✗ 过滤（国内业务）: {tender.title[:50]}...")
                continue

            if self._is_intermediary(tender):
                print(f"✗ 过滤（中间同行）: {tender.company_name} - {tender.title[:40]}...")
                continue

            if self._is_direct_customer(tender):
                print(f"✓ 保留（直客）: {tender.company_name} - {tender.title[:40]}...")
            else:
                print(f"✓ 保留（一般）: {tender.company_name} - {tender.title[:40]}...")

            filtered.append(tender)

        return filtered

    def _check_deadline(self, tender: TenderInfo) -> bool:
        """检查截止日期是否在阈值之后"""
        if not tender.deadline:
            return True  # 无截止日期，保留

        return tender.deadline > self.deadline_threshold

    def _is_direct_customer(self, tender: TenderInfo) -> bool:
        """判断是否为直客（制造企业、贸易公司等）"""
        company = tender.company_name.lower()
        title = tender.title.lower()

        # 检查是否包含直客关键词
        for keyword in self.DIRECT_CUSTOMER_KEYWORDS:
            if keyword in company:
                # 排除物流相关的"XX物流集团"
                if "物流" not in company and "货代" not in company:
                    return True

        # 检查行业是否为直客行业
        if tender.industry.value in self.DIRECT_CUSTOMER_INDUSTRIES:
            # 排除物流公司
            if "物流" not in company and "货代" not in company:
                return True

        # 检查标题是否为直客招标
        for keyword in ["出口", "外贸", "制造"]:
            if keyword in title:
                return True

        return False

    def _is_intermediary(self, tender: TenderInfo) -> bool:
        """
        判断是否为中间同行（货代、物流公司、船司等）
        这是核心过滤逻辑！
        """
        company = tender.company_name.lower()
        title = f"{tender.title} {tender.description or ''}".lower()

        # 检查中间同行关键词
        for keyword in self.INTERMEDIARY_KEYWORDS:
            if keyword.lower() in company:
                return True

        # 检查是否为纯物流服务企业
        if any(x in company for x in ["物流有限公司", "货代", "货运代理", "供应链"]):
            return True

        # 检查是否为船司或集装箱业务
        # 特殊处理：检查公司名称中是否包含船司或集装箱相关关键词
        if any(x in company for x in ["海运", "集装箱", "container", "船务", "航运"]):
            # 排除制造业公司的海运部门（如"比亚迪海运"）
            # 如果公司名称以制造业公司开头，则不算同行
            mfg_prefixes = ["比亚迪", "华为", "小米", "格力", "海尔", "美的", "联想", "tcl", "中兴"]
            if not any(prefix in company for prefix in mfg_prefixes):
                # 进一步检查：如果包含"国际海运"、"集装箱"等，很可能是船司
                if any(x in company for x in ["国际海运", "集装箱", "集装", "海运集", "航运公司", "船务"]):
                    return True

        # 检查标题是否为同行招标
        for keyword in ["物流公司投标", "货运公司投标", "货代招标", "集装箱招标", "海运招标"]:
            if keyword in title:
                return True

        # 检查描述中是否明确是船司或集装箱业务
        description = (tender.description or "").lower()
        if any(x in description for x in ["集装箱运输", "集装箱租赁", "集装箱服务", "船司", "航运服务"]):
            # 如果标题或公司名不包含直客关键词，则认为是同行
            if not self._is_direct_customer(tender):
                return True

        return False

    def _is_domestic_business(self, tender: TenderInfo) -> bool:
        """判断是否为国内业务（需要过滤）"""
        text = f"{tender.title} {tender.description or ''}".lower()

        for keyword in self.DOMESTIC_KEYWORDS:
            if keyword.lower() in text:
                return True

        return False


# 旧版过滤器，保持兼容性
class KeywordFilter(TenderFilter):
    """关键词过滤器 - 过滤货代同行信息（旧版，兼容）"""

    COMPETITOR_KEYWORDS = [
        "货代", "货运代理", "物流公司", "供应链",
        "报关行", "报关公司", "清关", "拖车",
        "仓储", "配送", "快递", "速运"
    ]

    def filter_competitors(self, tenders: List[TenderInfo]) -> List[TenderInfo]:
        """过滤货代同行信息"""
        return self.filter_tenders(tenders)

    def _is_competitor(self, tender: TenderInfo) -> bool:
        """判断是否为货代同行"""
        text = f"{tender.title} {tender.company_name} {tender.description or ''}".lower()

        for keyword in self.COMPETITOR_KEYWORDS:
            if keyword.lower() in text:
                return True

        return False
