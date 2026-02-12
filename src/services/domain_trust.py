"""域名信任度管理器"""
from urllib.parse import urlparse
from typing import Literal

TrustLevel = Literal["high", "medium", "low"]


class DomainTrustManager:
    """管理域名的信任等级"""

    # 高信任度：已知制造企业官网
    HIGH_TRUST_DOMAINS = {
        # 汽车制造
        "byd.com", "byd.com.cn", "geely.com", "gwm.com.cn",
        "saicmotor.com", "faw.com.cn", "dfmg.com.cn",
        "guangqi.com", "changan.com.cn", "baicmotor.com",
        "chery.cn", "xpeng.com", "nio.com", "lixiang.com",
        # 装备制造
        "sanygroup.com", "zoomlion.com", "xcmg.com",
        "midea.com", "gree.com", "haier.com",
        # 新能源
        "catl.com", "longi.com", "jinkoenergy.com",
        # 电子科技
        "huawei.com", "xiaomi.com", "lenovo.com", "zte.com.cn",
    }

    # 中信任度：招标平台、政府网站
    MEDIUM_TRUST_DOMAINS = {
        "chinabidding.cn", "bidcenter.com.cn", "bidding.cn",
        "ccgp.gov.cn", "cebpubservice.com",
        "ggzy.gov.cn", "ggzyjy.cn",
        "bidding.gov.cn",  # 政府招标网站
    }

    # 低信任度域名后缀
    LOW_TRUST_SUFFIXES = (
        ".weibo.com", ".toutiao.com", ".zhihu.com",
        ".baidu.com", ".sohu.com", ".sina.com.cn",
    )

    def get_trust_level(self, url: str) -> TrustLevel:
        """获取URL的信任等级"""
        domain = self.extract_domain(url)
        domain_lower = domain.lower()

        for trusted in self.HIGH_TRUST_DOMAINS:
            if domain_lower == trusted or domain_lower.endswith("." + trusted):
                return "high"

        for trusted in self.MEDIUM_TRUST_DOMAINS:
            if domain_lower == trusted or domain_lower.endswith("." + trusted):
                return "medium"

        for suffix in self.LOW_TRUST_SUFFIXES:
            if domain_lower.endswith(suffix):
                return "low"

        return "low"

    def extract_domain(self, url: str) -> str:
        """从URL提取主域名"""
        if not url.startswith(("http://", "https://")):
            url = "https://" + url

        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        if domain.startswith("www."):
            domain = domain[4:]

        return domain

    def is_trusted_source(self, domain: str) -> bool:
        """检查是否为可信来源"""
        for trusted in self.HIGH_TRUST_DOMAINS:
            if domain == trusted or domain.endswith("." + trusted):
                return True
        return False

    def get_filter_requirements(self, trust_level: TrustLevel) -> dict:
        """根据信任等级获取过滤要求"""
        if trust_level == "high":
            return {
                "skip_layer1": True,
                "min_score": 20,
                "require_ai_validation": False,
            }
        elif trust_level == "medium":
            return {
                "skip_layer1": False,
                "min_score": 40,
                "require_ai_validation": False,
            }
        else:
            return {
                "skip_layer1": False,
                "min_score": 60,
                "require_ai_validation": True,
            }


# 单例
domain_trust_manager = DomainTrustManager()
