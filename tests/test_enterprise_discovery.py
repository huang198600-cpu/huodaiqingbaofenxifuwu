# tests/test_enterprise_discovery.py
"""企业发现器测试"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from src.collectors.enterprise_discovery import EnterpriseDiscovery


@pytest.fixture
def discovery():
    """创建企业发现器实例"""
    return EnterpriseDiscovery()


class TestIsManufacturingCompany:
    """测试制造企业判断"""

    def test_automotive_company(self, discovery):
        """测试汽车制造企业"""
        assert discovery.is_manufacturing_company("比亚迪股份有限公司") == True
        assert discovery.is_manufacturing_company("吉利汽车集团有限公司") == True

    def test_electronics_company(self, discovery):
        """测试电子科技企业"""
        assert discovery.is_manufacturing_company("华为技术有限公司") == True
        assert discovery.is_manufacturing_company("小米科技有限责任公司") == True

    def test_appliance_company(self, discovery):
        """测试家电制造企业"""
        assert discovery.is_manufacturing_company("美的集团") == True
        assert discovery.is_manufacturing_company("格力电器股份有限公司") == True

    def test_logistics_company_excluded(self, discovery):
        """测试物流公司应被排除"""
        assert discovery.is_manufacturing_company("XX物流有限公司") == False
        assert discovery.is_manufacturing_company("YY货运代理公司") == False
        assert discovery.is_manufacturing_company("ZZ供应链管理有限公司") == False

    def test_forwarder_company_excluded(self, discovery):
        """测试货代公司应被排除"""
        assert discovery.is_manufacturing_company("XX货代公司") == False
        assert discovery.is_manufacturing_company("国际货运代理有限公司") == False

    def test_empty_string(self, discovery):
        """测试空字符串"""
        assert discovery.is_manufacturing_company("") == False
        assert discovery.is_manufacturing_company(None) == False


class TestExtractCompanyInfo:
    """测试公司信息提取"""

    def test_extract_from_title(self, discovery):
        """测试从标题中提取公司信息"""
        info = discovery.extract_company_info(
            title="比亚迪2026年物流服务招标公告",
            content="比亚迪股份有限公司现面向社会招标..."
        )

        assert info.get("name") is not None
        assert "比亚迪" in info.get("name", "")

    def test_extract_full_company_name(self, discovery):
        """测试提取完整公司名称"""
        info = discovery.extract_company_info(
            title="华为技术有限公司采购公告",
            content=""
        )

        assert info.get("name") is not None

    def test_no_company_in_text(self, discovery):
        """测试无公司信息的文本"""
        info = discovery.extract_company_info(
            title="一般招标公告",
            content="这是一条普通信息"
        )

        assert info.get("name") is None

    def test_logistics_company_not_extracted(self, discovery):
        """测试物流公司不被提取"""
        info = discovery.extract_company_info(
            title="XX物流公司招标公告",
            content=""
        )

        # 物流公司应该被排除
        if info.get("name"):
            assert "物流" not in info.get("name", "")


class TestDiscover:
    """测试企业发现"""

    @pytest.mark.asyncio
    async def test_discover_new_companies(self, discovery):
        """测试发现新企业"""
        mock_results = [
            {"title": "吉利汽车物流招标", "url": "https://geely.com/1", "content": "吉利汽车集团有限公司"},
            {"title": "XX物流公司招聘", "url": "https://xxx.com/2", "content": "XX物流"},
        ]

        with patch.object(discovery, '_get_existing_company_names', new_callable=AsyncMock) as mock_existing:
            mock_existing.return_value = set()

            with patch('src.services.smart_searcher.smart_searcher') as mock_searcher:
                mock_searcher.search = AsyncMock(return_value=mock_results)

                companies = await discovery.discover(max_companies=10)

                # 第二个应该被过滤（物流公司）
                for c in companies:
                    assert "物流公司" not in c.get("name", "")

    @pytest.mark.asyncio
    async def test_discover_respects_max_companies(self, discovery):
        """测试尊重最大企业数限制"""
        mock_results = [
            {"title": f"测试公司{i}招标", "url": f"https://test.com/{i}", "content": f"测试公司{i}股份有限公司"}
            for i in range(20)
        ]

        with patch.object(discovery, '_get_existing_company_names', new_callable=AsyncMock) as mock_existing:
            mock_existing.return_value = set()

            with patch('src.services.smart_searcher.smart_searcher') as mock_searcher:
                mock_searcher.search = AsyncMock(return_value=mock_results)

                companies = await discovery.discover(max_companies=5)

                assert len(companies) <= 5


class TestSaveDiscoveredCompanies:
    """测试保存发现的企业"""

    @pytest.mark.asyncio
    async def test_save_companies(self, discovery):
        """测试保存企业"""
        companies = [
            {"name": "测试企业A", "industry": "automotive"},
            {"name": "测试企业B", "industry": "manufacturing"},
        ]

        with patch('src.collectors.enterprise_discovery.async_session_maker') as mock_session:
            mock_session_instance = MagicMock()
            mock_session.return_value.__aenter__ = AsyncMock(return_value=mock_session_instance)
            mock_session.return_value.__aexit__ = AsyncMock(return_value=None)

            # 模拟查询返回空（企业不存在）
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_session_instance.execute = AsyncMock(return_value=mock_result)
            mock_session_instance.commit = AsyncMock()

            saved = await discovery.save_discovered_companies(companies)

            assert saved == 2

    @pytest.mark.asyncio
    async def test_save_empty_list(self, discovery):
        """测试保存空列表"""
        saved = await discovery.save_discovered_companies([])
        assert saved == 0


class TestGetExistingCompanyNames:
    """测试获取现有企业名称"""

    @pytest.mark.asyncio
    async def test_get_existing_names(self, discovery):
        """测试获取现有企业名称"""
        mock_names = ["公司A", "公司B", "公司C"]

        with patch('src.collectors.enterprise_discovery.async_session_maker') as mock_session:
            mock_session_instance = MagicMock()
            mock_session.return_value.__aenter__ = AsyncMock(return_value=mock_session_instance)
            mock_session.return_value.__aexit__ = AsyncMock(return_value=None)

            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = mock_names
            mock_session_instance.execute = AsyncMock(return_value=mock_result)

            names = await discovery._get_existing_company_names()

            assert "公司A" in names
            assert "公司B" in names

    @pytest.mark.asyncio
    async def test_get_existing_names_on_error(self, discovery):
        """测试获取企业名称失败时返回空集合"""
        with patch('src.collectors.enterprise_discovery.async_session_maker') as mock_session:
            mock_session.side_effect = Exception("数据库错误")

            names = await discovery._get_existing_company_names()

            assert names == set()
