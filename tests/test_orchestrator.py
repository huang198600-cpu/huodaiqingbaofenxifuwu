# tests/test_orchestrator.py
"""采集调度器测试"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime

from src.orchestrator import CollectionOrchestrator


@pytest.fixture
def orchestrator():
    """创建调度器实例"""
    return CollectionOrchestrator()


class TestScheduleConfig:
    """测试调度配置"""

    def test_get_schedule_config(self, orchestrator):
        """测试获取调度配置"""
        config = orchestrator.get_schedule_config()

        assert "official_sites" in config
        assert "smart_search" in config
        assert "discovery" in config

    def test_schedule_config_has_times(self, orchestrator):
        """测试调度配置包含时间"""
        config = orchestrator.get_schedule_config()

        for task_name, task_config in config.items():
            assert "times" in task_config
            assert "description" in task_config


class TestRunOfficialCollection:
    """测试官网采集"""

    @pytest.mark.asyncio
    async def test_run_official_collection(self, orchestrator):
        """测试运行官网采集"""
        with patch.object(orchestrator.official_collector, 'collect', new_callable=AsyncMock) as mock_collect:
            mock_collect.return_value = []

            result = await orchestrator.run_official_collection()

            assert "tenders_count" in result
            assert "duration" in result

    @pytest.mark.asyncio
    async def test_run_official_collection_with_tenders(self, orchestrator):
        """测试运行官网采集（有数据）"""
        from src.models.tender import TenderInfo, IndustryType, SourceType

        mock_tender = TenderInfo(
            title="测试招标",
            company_name="测试公司",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url="https://test.com/1",
            publish_date=datetime.now()
        )

        with patch.object(orchestrator.official_collector, 'collect', new_callable=AsyncMock) as mock_collect:
            mock_collect.return_value = [mock_tender]

            with patch.object(orchestrator.filter, 'filter_tenders') as mock_filter:
                mock_filter.return_value = [mock_tender]

                with patch.object(orchestrator, '_save_tenders', new_callable=AsyncMock) as mock_save:
                    mock_save.return_value = 1

                    result = await orchestrator.run_official_collection()

                    assert result["tenders_count"] == 1


class TestRunSmartSearch:
    """测试智能搜索"""

    @pytest.mark.asyncio
    async def test_run_smart_search(self, orchestrator):
        """测试运行智能搜索"""
        with patch.object(orchestrator.smart_searcher, 'search', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = []

            result = await orchestrator.run_smart_search()

            assert "results_count" in result
            assert "duration" in result

    @pytest.mark.asyncio
    async def test_run_smart_search_with_companies(self, orchestrator):
        """测试按公司搜索"""
        with patch.object(orchestrator.smart_searcher, 'search_by_company', new_callable=AsyncMock) as mock_search:
            mock_search.return_value = [{"title": "测试", "url": "https://test.com"}]

            with patch.object(orchestrator, '_convert_to_tenders') as mock_convert:
                mock_convert.return_value = []

                result = await orchestrator.run_smart_search(companies=["比亚迪"])

                assert result["results_count"] == 1


class TestRunEnterpriseDiscovery:
    """测试企业发现"""

    @pytest.mark.asyncio
    async def test_run_enterprise_discovery(self, orchestrator):
        """测试运行企业发现"""
        with patch.object(orchestrator.enterprise_discovery, 'discover', new_callable=AsyncMock) as mock_discover:
            mock_discover.return_value = []

            with patch.object(orchestrator.enterprise_discovery, 'save_discovered_companies', new_callable=AsyncMock) as mock_save:
                mock_save.return_value = 0

                result = await orchestrator.run_enterprise_discovery()

                assert "discovered_count" in result
                assert "duration" in result


class TestRunFullPipeline:
    """测试完整流水线"""

    @pytest.mark.asyncio
    async def test_full_pipeline(self, orchestrator):
        """测试完整流水线"""
        with patch.object(orchestrator.official_collector, 'collect', new_callable=AsyncMock) as mock_official, \
             patch.object(orchestrator.smart_searcher, 'search_by_company', new_callable=AsyncMock) as mock_search, \
             patch.object(orchestrator, '_push_pending_tenders', new_callable=AsyncMock) as mock_push:

            mock_official.return_value = []
            mock_search.return_value = []
            mock_push.return_value = {"webhook": True, "spreadsheet": True}

            result = await orchestrator.run_full_pipeline()

            assert "official_count" in result
            assert "search_count" in result
            assert "push_result" in result


class TestSaveTenders:
    """测试保存招标信息"""

    @pytest.mark.asyncio
    async def test_save_tenders_empty_list(self, orchestrator):
        """测试保存空列表"""
        saved = await orchestrator._save_tenders([])
        assert saved == 0


class TestConvertToTenders:
    """测试转换为TenderInfo"""

    def test_convert_to_tenders(self, orchestrator):
        """测试转换搜索结果"""
        results = [
            {"title": "测试招标", "url": "https://test.com/1", "content": "测试内容"}
        ]

        tenders = orchestrator._convert_to_tenders(results)

        assert len(tenders) == 1
        assert tenders[0].title == "测试招标"

    def test_convert_to_tenders_empty(self, orchestrator):
        """测试转换空结果"""
        tenders = orchestrator._convert_to_tenders([])
        assert len(tenders) == 0

    def test_convert_to_tenders_invalid_item(self, orchestrator):
        """测试转换无效项"""
        results = [
            {"title": "", "url": ""}  # 无效项
        ]

        tenders = orchestrator._convert_to_tenders(results)

        # 无效项也会被转换（使用默认值）
        assert len(tenders) == 1
