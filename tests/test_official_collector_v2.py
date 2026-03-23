# tests/test_official_collector_v2.py
"""
官网采集器v2测试
"""
import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch
from src.collectors.official_collector_v2 import OfficialSiteCollectorV2
from src.models.enterprise import Enterprise, EnterprisePriority


@pytest.fixture
def sample_enterprise():
    """示例企业"""
    return Enterprise(
        name="比亚迪股份有限公司",
        industry="汽车制造",
        official_website="https://www.byd.com",
        tender_page_url="https://www.byd.com/purchase/",
        is_export_enterprise=True,
        priority=EnterprisePriority.A
    )


@pytest.fixture
def sample_html():
    """示例HTML内容"""
    return """
    <html>
    <body>
        <div class="tender-list">
            <div class="tender-item">
                <h3><a href="/purchase/detail/001">国际物流招标公告</a></h3>
                <p class="date">2026-03-20</p>
                <p class="summary">比亚迪股份有限公司现招标国际物流服务商...</p>
            </div>
            <div class="tender-item">
                <h3><a href="/purchase/detail/002">海运代理招标</a></h3>
                <p class="date">2026-03-21</p>
                <p class="summary">寻找海运代理合作伙伴...</p>
            </div>
        </div>
    </body>
    </html>
    """


@pytest.fixture
def mock_http_client(sample_html):
    """Mock HTTP客户端"""
    client = MagicMock()
    client.get = AsyncMock(return_value=MagicMock(
        status_code=200,
        text=sample_html,
        raise_for_status=MagicMock()
    ))
    return client


class TestOfficialSiteCollectorV2:
    """官网采集器测试"""

    def test_collector_initialization(self):
        """测试采集器初始化"""
        collector = OfficialSiteCollectorV2()

        assert collector.name == "官网采集器v2"
        assert collector.timeout == 30

    @pytest.mark.asyncio
    async def test_collect_from_enterprise(self, sample_enterprise, mock_http_client):
        """测试从单个企业采集"""
        collector = OfficialSiteCollectorV2()

        with patch.object(collector, '_create_client', return_value=mock_http_client):
            tenders = await collector.collect_from_enterprise(sample_enterprise)

        assert isinstance(tenders, list)
        # 根据HTML解析结果验证

    @pytest.mark.asyncio
    async def test_collect_handles_http_error(self, sample_enterprise):
        """测试处理HTTP错误"""
        collector = OfficialSiteCollectorV2()

        mock_client = MagicMock()
        mock_client.get = AsyncMock(side_effect=Exception("HTTP Error"))

        with patch.object(collector, '_create_client', return_value=mock_client):
            tenders = await collector.collect_from_enterprise(sample_enterprise)

        # 错误时返回空列表
        assert tenders == []

    @pytest.mark.asyncio
    async def test_collect_handles_empty_page(self, sample_enterprise):
        """测试处理空页面"""
        collector = OfficialSiteCollectorV2()

        mock_client = MagicMock()
        mock_client.get = AsyncMock(return_value=MagicMock(
            status_code=200,
            text="<html><body></body></html>",
            raise_for_status=MagicMock()
        ))

        with patch.object(collector, '_create_client', return_value=mock_client):
            tenders = await collector.collect_from_enterprise(sample_enterprise)

        assert isinstance(tenders, list)
        assert len(tenders) == 0

    @pytest.mark.asyncio
    async def test_collect_batch(self, sample_enterprise, mock_http_client):
        """测试批量采集"""
        collector = OfficialSiteCollectorV2()

        enterprises = [
            sample_enterprise,
            Enterprise(name="测试公司2", official_website="https://example2.com")
        ]

        with patch.object(collector, '_create_client', return_value=mock_http_client):
            results = await collector.collect_batch(enterprises)

        assert isinstance(results, dict)
        assert "total" in results
        assert "success" in results
        assert "failed" in results
        assert "tenders" in results


class TestTenderParsing:
    """招标信息解析测试"""

    @pytest.mark.asyncio
    async def test_parse_tender_info(self):
        """测试解析招标信息"""
        from bs4 import BeautifulSoup
        from src.models.enterprise import Enterprise

        collector = OfficialSiteCollectorV2()

        html = """
        <div class="tender-item">
            <h3><a href="/detail/001">国际物流招标公告</a></h3>
            <p class="date">2026-03-20</p>
            <p class="content">招标内容详情...</p>
        </div>
        """

        soup = BeautifulSoup(html, 'html.parser')
        item = soup.select_one('div.tender-item')

        enterprise = Enterprise(name="测试公司", industry="汽车")
        tender = collector._parse_tender_item(
            item,
            enterprise,
            "https://example.com",
            'h3 a',
            '.date',
            '.content'
        )

        # 验证解析结果
        assert tender is not None
        assert "国际物流" in tender["title"]

    def test_extract_links_from_html(self):
        """测试从HTML提取链接"""
        collector = OfficialSiteCollectorV2()

        html = """
        <a href="/detail/001">招标1</a>
        <a href="/detail/002">招标2</a>
        <a href="https://other.com">外部链接</a>
        """

        links = collector._extract_tender_links(html, "https://example.com")

        assert isinstance(links, list)

    def test_build_absolute_url(self):
        """测试构建绝对URL"""
        collector = OfficialSiteCollectorV2()

        # 相对路径
        url1 = collector._build_absolute_url("/detail/001", "https://example.com")
        assert url1 == "https://example.com/detail/001"

        # 绝对路径
        url2 = collector._build_absolute_url("https://other.com/page", "https://example.com")
        assert url2 == "https://other.com/page"


class TestDateExtraction:
    """日期提取测试"""

    def test_extract_date_from_text(self):
        """测试从文本提取日期"""
        collector = OfficialSiteCollectorV2()

        texts = [
            "发布日期：2026-03-20",
            "截止时间：2026年4月15日",
            "2026/03/25 发布",
        ]

        for text in texts:
            date = collector._extract_date(text)
            assert date is not None

    def test_extract_date_returns_none_for_invalid(self):
        """测试无效日期返回None"""
        collector = OfficialSiteCollectorV2()

        invalid_texts = [
            "无日期信息",
            "",
            "12345",
        ]

        for text in invalid_texts:
            date = collector._extract_date(text)
            assert date is None


class TestContactExtraction:
    """联系方式提取测试"""

    def test_extract_phone(self):
        """测试提取电话"""
        collector = OfficialSiteCollectorV2()

        text = "联系人：张三，电话：13800138000，邮箱：test@test.com"

        contact = collector._extract_contact(text)

        assert contact is not None
        assert "13800138000" in contact.get("phone", "")

    def test_extract_email(self):
        """测试提取邮箱"""
        collector = OfficialSiteCollectorV2()

        text = "联系邮箱：zhangsan@company.com"

        contact = collector._extract_contact(text)

        assert contact is not None
        assert "zhangsan@company.com" in contact.get("email", "")

    def test_extract_contact_returns_none_for_empty(self):
        """测试无联系方式返回None"""
        collector = OfficialSiteCollectorV2()

        text = "这是一段没有联系方式的文本"

        contact = collector._extract_contact(text)

        # 可能返回空字典或None
        assert contact is None or contact == {}
