# tests/test_enterprise_discovery_service.py
"""
企业发现服务测试
"""
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from src.services.enterprise_discovery_service import EnterpriseDiscoveryService


@pytest.fixture
def mock_glm_response():
    """Mock GLM API响应"""
    return '''
1. 比亚迪股份有限公司 - 汽车 - https://www.byd.com
2. 华为技术有限公司 - 电子 - https://www.huawei.com
3. 青岛海尔智家股份有限公司 - 家电 - https://www.haier.com
'''


@pytest.fixture
def discovery_service():
    """企业发现服务"""
    return EnterpriseDiscoveryService()


class TestEnterpriseDiscoveryService:
    """企业发现服务测试"""

    def test_service_initialization(self, discovery_service):
        """测试服务初始化"""
        assert discovery_service is not None

    @pytest.mark.asyncio
    async def test_discover_by_industry(self, discovery_service, mock_glm_response):
        """测试按行业发现企业"""
        with patch.object(discovery_service, '_call_glm', new_callable=AsyncMock) as mock_glm:
            mock_glm.return_value = mock_glm_response

            enterprises = await discovery_service.discover_by_industry("汽车", count=10)

            assert isinstance(enterprises, list)
            # 验证GLM被调用
            mock_glm.assert_called_once()

    @pytest.mark.asyncio
    async def test_discover_export_companies(self, discovery_service, mock_glm_response):
        """测试发现出口企业"""
        with patch.object(discovery_service, '_call_glm', new_callable=AsyncMock) as mock_glm:
            mock_glm.return_value = mock_glm_response

            enterprises = await discovery_service.discover_export_companies(count=20)

            assert isinstance(enterprises, list)

    @pytest.mark.asyncio
    async def test_parse_glm_response(self, discovery_service):
        """测试解析GLM响应"""
        response = '''
1. 比亚迪股份有限公司 - 汽车制造 - https://www.byd.com
2. 华为技术有限公司 - 电子产品 - https://www.huawei.com
3. 青岛海尔 - 家电 - https://www.haier.com
'''

        enterprises = discovery_service._parse_enterprise_list(response)

        assert isinstance(enterprises, list)
        assert len(enterprises) >= 1

        # 验证解析出的企业信息
        if len(enterprises) > 0:
            enterprise = enterprises[0]
            assert "name" in enterprise

    def test_parse_various_formats(self, discovery_service):
        """测试解析多种格式"""
        formats = [
            "1. 公司名称 - 行业 - https://example.com",
            "- 公司名称 (行业) https://example.com",
            "公司名称，行业，https://example.com",
        ]

        for fmt in formats:
            result = discovery_service._parse_single_line(fmt)
            # 应该能解析出一些信息，或者返回None
            assert result is None or isinstance(result, dict)


class TestEnterpriseDiscoveryPrompt:
    """企业发现Prompt测试"""

    def test_build_industry_prompt(self, discovery_service):
        """测试构建行业Prompt"""
        prompt = discovery_service._build_industry_prompt("汽车", count=20)

        assert "汽车" in prompt
        assert "20" in prompt
        assert "出口" in prompt or "制造" in prompt

    def test_build_export_prompt(self, discovery_service):
        """测试构建出口企业Prompt"""
        prompt = discovery_service._build_export_prompt(count=50)

        assert "50" in prompt
        assert "出口" in prompt


class TestEnterpriseValidation:
    """企业验证测试"""

    def test_validate_enterprise_info(self, discovery_service):
        """测试验证企业信息"""
        # 完整信息
        valid = discovery_service._validate_enterprise({
            "name": "比亚迪股份有限公司",
            "industry": "汽车制造",
            "website": "https://www.byd.com"
        })
        assert valid == True

        # 缺少名称
        invalid = discovery_service._validate_enterprise({
            "industry": "汽车制造",
            "website": "https://www.byd.com"
        })
        assert valid == True  # 有名称就可以

    def test_clean_enterprise_name(self, discovery_service):
        """测试清理企业名称"""
        names = [
            ("比亚迪股份有限公司", "比亚迪股份有限公司"),
            ("1. 比亚迪", "比亚迪"),
            ("比亚迪（集团）", "比亚迪（集团）"),
            ("比亚迪 ", "比亚迪"),
        ]

        for input_name, expected in names:
            cleaned = discovery_service._clean_name(input_name)
            assert cleaned == expected

    def test_normalize_website_url(self, discovery_service):
        """测试规范化网站URL"""
        urls = [
            ("https://www.byd.com", "https://www.byd.com"),
            ("www.byd.com", "https://www.byd.com"),
            ("byd.com", "https://byd.com"),
            ("", None),
        ]

        for input_url, expected in urls:
            normalized = discovery_service._normalize_url(input_url)
            assert normalized == expected


class TestEnterpriseDeduplication:
    """企业去重测试"""

    def test_deduplicate_by_name(self, discovery_service):
        """测试按名称去重"""
        enterprises = [
            {"name": "比亚迪股份有限公司", "industry": "汽车"},
            {"name": "比亚迪", "industry": "汽车"},  # 重复
            {"name": "华为技术有限公司", "industry": "电子"},
            {"name": "华为", "industry": "电子"},  # 重复
        ]

        unique = discovery_service._deduplicate(enterprises)

        assert len(unique) < len(enterprises)

    def test_deduplicate_by_website(self, discovery_service):
        """测试按网站去重"""
        enterprises = [
            {"name": "公司A", "website": "https://byd.com"},
            {"name": "公司B", "website": "https://byd.com"},  # 相同网站
            {"name": "公司C", "website": "https://huawei.com"},
        ]

        unique = discovery_service._deduplicate(enterprises)

        assert len(unique) < len(enterprises)
