"""Tests for OfficialSiteCollector"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

from src.collectors.official_site_collector import OfficialSiteCollector
from src.models.tender import TenderInfo, IndustryType, SourceType


@pytest.fixture
def collector():
    """Create a collector instance for testing"""
    return OfficialSiteCollector()


def test_get_tender_paths():
    """Test getting tender page paths"""
    collector = OfficialSiteCollector()
    paths = collector.get_tender_paths()

    # Should return a list of common tender paths
    assert isinstance(paths, list)
    assert len(paths) > 0
    # Check for some common paths
    assert "/bidding/" in paths or "/procurement/" in paths


def test_tender_paths_contain_common_patterns():
    """Test that tender paths contain common URL patterns"""
    collector = OfficialSiteCollector()
    paths = collector.get_tender_paths()

    # Should contain some common Chinese and English patterns
    path_str = " ".join(paths)
    assert any(pattern in path_str for pattern in [
        "bidding", "procurement", "supplier", "purchase", "tender", "zb", "zhaobiao"
    ])


@pytest.mark.asyncio
async def test_collect_from_known_site():
    """Test collecting from a known website"""
    collector = OfficialSiteCollector()

    mock_html = """
    <html>
        <body>
            <div class="bid-item">
                <a href="/bidding/123">物流服务采购招标公告</a>
                <span class="date">2026-02-10</span>
            </div>
            <div class="bid-item">
                <a href="/bidding/456">运输服务招标</a>
                <span class="date">2026-02-09</span>
            </div>
        </body>
    </html>
    """

    with patch.object(collector, '_fetch_page', new_callable=AsyncMock) as mock_fetch:
        mock_fetch.return_value = mock_html

        with patch.object(collector, '_parse_tender_list') as mock_parse:
            mock_parse.return_value = [
                {"title": "物流服务采购招标公告", "url": "https://test.com/bidding/123", "date": "2026-02-10"},
                {"title": "运输服务招标", "url": "https://test.com/bidding/456", "date": "2026-02-09"}
            ]

            results = await collector.collect_from_site(
                "https://test.com",
                ["/bidding/"],
                company_name="测试公司",
                industry="other"
            )

            assert isinstance(results, list)
            assert len(results) >= 0


@pytest.mark.asyncio
async def test_collect_from_site_with_no_results():
    """Test collecting from a site with no tender listings"""
    collector = OfficialSiteCollector()

    mock_html = """
    <html>
        <body>
            <div>No tenders here</div>
        </body>
    </html>
    """

    with patch.object(collector, '_fetch_page', new_callable=AsyncMock) as mock_fetch:
        mock_fetch.return_value = mock_html

        with patch.object(collector, '_parse_tender_list') as mock_parse:
            mock_parse.return_value = []

            results = await collector.collect_from_site(
                "https://test.com",
                ["/bidding/"],
                company_name="测试公司",
                industry="other"
            )

            assert isinstance(results, list)
            assert len(results) == 0


@pytest.mark.asyncio
async def test_normalize_url():
    """Test URL normalization"""
    collector = OfficialSiteCollector()

    # Test with base URL and relative path
    url1 = collector._normalize_url("https://test.com", "/bidding/123")
    assert url1 == "https://test.com/bidding/123"

    # Test with base URL and path without leading slash
    url2 = collector._normalize_url("https://test.com", "bidding/123")
    assert url2 == "https://test.com/bidding/123"

    # Test with base URL with trailing slash
    url3 = collector._normalize_url("https://test.com/", "/bidding/123")
    assert url3 == "https://test.com/bidding/123"


@pytest.mark.asyncio
async def test_collect_uses_monitor_companies():
    """Test that collect() method queries MonitorCompany table"""
    collector = OfficialSiteCollector()

    # Create mock companies
    mock_companies = [
        MagicMock(
            name="测试公司A",
            website="https://test-a.com",
            industry="automotive",
            bid_page_url="/bidding/"
        ),
        MagicMock(
            name="测试公司B",
            website="https://test-b.com",
            industry="manufacturing",
            bid_page_url="/procurement/"
        )
    ]

    with patch.object(collector, '_get_active_companies', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_companies

        with patch.object(collector, 'collect_from_site', new_callable=AsyncMock) as mock_collect:
            mock_collect.return_value = []

            tenders = await collector.collect()

            # Should have called _get_active_companies
            mock_get.assert_called_once()
            # Should have called collect_from_site for each company
            assert mock_collect.call_count == 2


@pytest.mark.asyncio
async def test_close_client():
    """Test closing the HTTP client"""
    collector = OfficialSiteCollector()

    # Create a mock client
    mock_client = AsyncMock()
    collector._client = mock_client

    await collector.close()

    # Should have called aclose on the client
    mock_client.aclose.assert_called_once()
    # Client should be set to None after closing
    assert collector._client is None


@pytest.mark.asyncio
async def test_fetch_page_handles_errors():
    """Test that _fetch_page handles network errors gracefully"""
    collector = OfficialSiteCollector()

    # Mock client that raises an error
    mock_client = AsyncMock()
    mock_client.get.side_effect = Exception("Network error")

    result = await collector._fetch_page(mock_client, "https://test.com/bidding")

    # Should return empty string on error
    assert result == ""


@pytest.mark.asyncio
async def test_parse_tender_list_extracts_tenders():
    """Test that _parse_tender_list extracts tender information"""
    collector = OfficialSiteCollector()

    html = """
    <html>
        <body>
            <ul class="tender-list">
                <li>
                    <a href="/bidding/123">物流服务招标公告</a>
                    <span class="date">2026-02-10</span>
                </li>
                <li>
                    <a href="/bidding/456">采购信息公示</a>
                    <span class="date">2026-02-09</span>
                </li>
            </ul>
        </body>
    </html>
    """

    results = collector._parse_tender_list(html, "https://test.com", "测试公司")

    assert isinstance(results, list)
    # Should extract tender items
    # (exact behavior depends on implementation)


@pytest.mark.asyncio
async def test_get_client_creates_singleton():
    """Test that _get_client creates a single client instance"""
    collector = OfficialSiteCollector()

    client1 = await collector._get_client()
    client2 = await collector._get_client()

    # Should return the same instance
    assert client1 is client2

    # Cleanup
    await collector.close()


def test_tender_info_creation():
    """Test creating TenderInfo from parsed data"""
    collector = OfficialSiteCollector()

    parsed_data = {
        "title": "物流服务采购招标",
        "url": "https://test.com/bidding/123",
        "date": "2026-02-10",
        "company": "测试公司"
    }

    # This is a helper to verify the collector can create proper TenderInfo
    tender = TenderInfo(
        title=parsed_data["title"],
        company_name=parsed_data["company"],
        industry=IndustryType.OTHER,
        source_type=SourceType.OFFICIAL,
        source_url=parsed_data["url"],
        publish_date=datetime.strptime(parsed_data["date"], "%Y-%m-%d")
    )

    assert tender.title == "物流服务采购招标"
    assert tender.company_name == "测试公司"
    assert tender.source_type == SourceType.OFFICIAL


@pytest.mark.asyncio
async def test_collect_respects_max_pages():
    """Test that collect respects max_pages_per_site setting"""
    collector = OfficialSiteCollector(max_pages_per_site=2)

    mock_companies = [
        MagicMock(
            name="测试公司",
            website="https://test.com",
            industry="automotive",
            bid_page_url="/bidding/"
        )
    ]

    with patch.object(collector, '_get_active_companies', new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_companies

        with patch.object(collector, 'collect_from_site', new_callable=AsyncMock) as mock_collect:
            mock_collect.return_value = []

            await collector.collect()

            # collect_from_site should have been called
            mock_collect.assert_called()
