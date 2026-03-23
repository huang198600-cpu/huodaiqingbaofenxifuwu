"""
测试 EnterpriseConfig 数据类
"""
import pytest
from src.collectors.enterprise_official import EnterpriseConfig, TARGET_ENTERPRISES
from src.models.tender import IndustryType


def test_enterprise_config_creation():
    """测试创建企业配置"""
    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase"],
        encoding="utf-8"
    )

    assert config.name == "测试企业"
    assert config.base_url == "https://example.com"
    assert config.industry == IndustryType.AUTOMOTIVE
    assert config.tender_paths == ["/supplier", "/purchase"]
    assert config.encoding == "utf-8"


def test_enterprise_config_default_encoding():
    """测试默认编码"""
    config = EnterpriseConfig(
        name="测试企业",
        base_url="https://example.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier"]
    )

    assert config.encoding == "utf-8"  # 默认值


def test_target_enterprises_list():
    """测试目标企业列表"""
    # 验证列表不为空
    assert len(TARGET_ENTERPRISES) > 0

    # 验证每个配置都是 EnterpriseConfig 实例
    for enterprise in TARGET_ENTERPRISES:
        assert isinstance(enterprise, EnterpriseConfig)
        assert enterprise.name  # 企业名称非空
        assert enterprise.base_url.startswith("http")  # URL格式正确
        assert enterprise.tender_paths  # 有招标路径配置

    # 验证至少包含汽车制造企业
    automotive_count = sum(
        1 for e in TARGET_ENTERPRISES
        if e.industry == IndustryType.AUTOMOTIVE
    )
    assert automotive_count >= 3  # 至少3家汽车企业


