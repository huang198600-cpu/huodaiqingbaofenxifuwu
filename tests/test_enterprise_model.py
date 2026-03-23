# tests/test_enterprise_model.py
"""
企业库数据模型测试
"""
import pytest
from datetime import datetime
from src.models.enterprise import Enterprise, EnterprisePriority, EnterpriseStatus


class TestEnterprisePriority:
    """企业优先级测试"""

    def test_priority_values(self):
        """测试优先级枚举值"""
        assert EnterprisePriority.A.value == "A"
        assert EnterprisePriority.B.value == "B"
        assert EnterprisePriority.C.value == "C"

    def test_priority_check_frequency(self):
        """测试优先级对应的检查频率"""
        assert EnterprisePriority.A.check_frequency_hours == 2
        assert EnterprisePriority.B.check_frequency_hours == 6
        assert EnterprisePriority.C.check_frequency_hours == 12


class TestEnterpriseStatus:
    """企业状态测试"""

    def test_status_values(self):
        """测试状态枚举值"""
        assert EnterpriseStatus.ACTIVE.value == "active"
        assert EnterpriseStatus.INACTIVE.value == "inactive"
        assert EnterpriseStatus.ERROR.value == "error"


class TestEnterprise:
    """企业模型测试"""

    def test_enterprise_basic(self):
        """测试基本企业信息"""
        enterprise = Enterprise(
            name="比亚迪股份有限公司",
            industry="汽车制造",
            official_website="https://www.byd.com",
            tender_page_url="https://www.byd.com/purchase/",
            is_export_enterprise=True,
            priority=EnterprisePriority.A
        )

        assert enterprise.name == "比亚迪股份有限公司"
        assert enterprise.industry == "汽车制造"
        assert enterprise.official_website == "https://www.byd.com"
        assert enterprise.tender_page_url == "https://www.byd.com/purchase/"
        assert enterprise.is_export_enterprise == True
        assert enterprise.priority == EnterprisePriority.A

    def test_enterprise_check_frequency(self):
        """测试企业检查频率根据优先级计算"""
        enterprise_a = Enterprise(name="A公司", priority=EnterprisePriority.A)
        enterprise_b = Enterprise(name="B公司", priority=EnterprisePriority.B)
        enterprise_c = Enterprise(name="C公司", priority=EnterprisePriority.C)

        assert enterprise_a.check_frequency_hours == 2
        assert enterprise_b.check_frequency_hours == 6
        assert enterprise_c.check_frequency_hours == 12

    def test_enterprise_should_check(self):
        """测试是否应该检查"""
        enterprise = Enterprise(
            name="测试公司",
            priority=EnterprisePriority.A,
            last_checked_at=datetime.now() - __import__('datetime').timedelta(hours=3)
        )

        # 3小时前检查过，A级2小时检查一次，应该检查
        assert enterprise.should_check() == True

    def test_enterprise_should_not_check(self):
        """测试不应该检查"""
        enterprise = Enterprise(
            name="测试公司",
            priority=EnterprisePriority.A,
            last_checked_at=datetime.now() - __import__('datetime').timedelta(minutes=30)
        )

        # 30分钟前检查过，A级2小时检查一次，不应该检查
        assert enterprise.should_check() == False

    def test_enterprise_never_checked(self):
        """测试从未检查过的企业"""
        enterprise = Enterprise(name="新公司", priority=EnterprisePriority.A)

        # 从未检查过，应该检查
        assert enterprise.should_check() == True

    def test_enterprise_status_default(self):
        """测试默认状态"""
        enterprise = Enterprise(name="测试公司")
        assert enterprise.status == EnterpriseStatus.ACTIVE

    def test_enterprise_with_discovery_info(self):
        """测试发现来源信息"""
        enterprise = Enterprise(
            name="测试公司",
            discovery_source="glm_generated",
            discovered_at=datetime(2026, 3, 23, 10, 0, 0)
        )

        assert enterprise.discovery_source == "glm_generated"
        assert enterprise.discovered_at == datetime(2026, 3, 23, 10, 0, 0)

    def test_enterprise_statistics(self):
        """测试统计信息"""
        enterprise = Enterprise(
            name="测试公司",
            total_tenders_found=10,
            valid_tenders_found=8
        )

        assert enterprise.total_tenders_found == 10
        assert enterprise.valid_tenders_found == 8
        assert enterprise.valid_rate == 0.8

    def test_enterprise_statistics_zero_total(self):
        """测试总数为0时的统计"""
        enterprise = Enterprise(name="新公司")

        assert enterprise.valid_rate == 0.0

    def test_enterprise_mark_checked(self):
        """测试标记已检查"""
        enterprise = Enterprise(name="测试公司")

        before = datetime.now()
        enterprise.mark_checked(tenders_found=5, valid_found=3)
        after = datetime.now()

        assert enterprise.last_checked_at >= before
        assert enterprise.last_checked_at <= after
        assert enterprise.last_tender_count == 5
        assert enterprise.last_valid_count == 3

    def test_enterprise_update_statistics(self):
        """测试更新统计"""
        enterprise = Enterprise(name="测试公司")

        enterprise.update_statistics(tenders_found=10, valid_found=8)

        assert enterprise.total_tenders_found == 10
        assert enterprise.valid_tenders_found == 8

        # 第二次更新应该累加
        enterprise.update_statistics(tenders_found=5, valid_found=4)

        assert enterprise.total_tenders_found == 15
        assert enterprise.valid_tenders_found == 12

    def test_enterprise_to_dict(self):
        """测试序列化"""
        enterprise = Enterprise(
            name="测试公司",
            industry="汽车制造",
            official_website="https://example.com",
            priority=EnterprisePriority.A
        )

        data = enterprise.to_dict()

        assert data["name"] == "测试公司"
        assert data["industry"] == "汽车制造"
        assert data["priority"] == "A"
        assert "check_frequency_hours" in data

    def test_enterprise_from_dict(self):
        """测试反序列化"""
        data = {
            "name": "测试公司",
            "industry": "汽车制造",
            "official_website": "https://example.com",
            "priority": "A",
            "is_export_enterprise": True
        }

        enterprise = Enterprise.from_dict(data)

        assert enterprise.name == "测试公司"
        assert enterprise.industry == "汽车制造"
        assert enterprise.priority == EnterprisePriority.A


class TestEnterpriseValidation:
    """企业验证测试"""

    def test_enterprise_website_validation(self):
        """测试网站URL验证"""
        enterprise = Enterprise(
            name="测试公司",
            official_website="https://www.example.com"
        )

        assert enterprise.is_valid_website() == True

    def test_enterprise_invalid_website(self):
        """测试无效网站"""
        enterprise = Enterprise(
            name="测试公司",
            official_website="not-a-url"
        )

        assert enterprise.is_valid_website() == False

    def test_enterprise_no_website(self):
        """测试无网站"""
        enterprise = Enterprise(name="测试公司")

        assert enterprise.is_valid_website() == False
