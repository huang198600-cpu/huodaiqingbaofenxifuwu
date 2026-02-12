# tests/test_domain_trust.py
import pytest
from src.services.domain_trust import DomainTrustManager

def test_get_trust_level_high():
    """测试高信任度域名"""
    manager = DomainTrustManager()
    assert manager.get_trust_level("https://www.byd.com/bidding") == "high"
    assert manager.get_trust_level("https://geely.com/purchase") == "high"

def test_get_trust_level_medium():
    """测试中信任度域名"""
    manager = DomainTrustManager()
    assert manager.get_trust_level("https://www.chinabidding.cn/detail") == "medium"
    assert manager.get_trust_level("https://bidding.gov.cn/tender") == "medium"

def test_get_trust_level_low():
    """测试低信任度域名"""
    manager = DomainTrustManager()
    assert manager.get_trust_level("https://unknown-site.com/article") == "low"

def test_extract_domain():
    """测试域名提取"""
    manager = DomainTrustManager()
    assert manager.extract_domain("https://www.byd.com.cn/bidding/123") == "byd.com.cn"
    assert manager.extract_domain("https://geely.com/path") == "geely.com"

def test_is_trusted_source():
    """测试是否为可信来源"""
    manager = DomainTrustManager()
    assert manager.is_trusted_source("byd.com") == True
    assert manager.is_trusted_source("unknown.com") == False
