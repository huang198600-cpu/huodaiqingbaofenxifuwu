"""
测试推送分发器
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.services.push_dispatcher import PushDispatcher
from src.models.tender import TenderInfo, IndustryType, SourceType
from datetime import datetime


@pytest.fixture
def sample_tender():
    """创建测试招标数据"""
    return TenderInfo(
        title="测试招标",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.OFFICIAL,
        source_url="https://test.com/1",
        publish_date=datetime.now()
    )


@pytest.fixture
def sample_tenders():
    """创建多个测试招标数据"""
    return [
        TenderInfo(
            title=f"测试招标{i}",
            company_name=f"测试公司{i}",
            industry=IndustryType.AUTOMOTIVE,
            source_type=SourceType.OFFICIAL,
            source_url=f"https://test.com/{i}",
            publish_date=datetime.now()
        )
        for i in range(3)
    ]


@pytest.mark.asyncio
async def test_dispatch_to_both_channels(sample_tender):
    """测试双渠道推送"""
    dispatcher = PushDispatcher(
        enable_webhook=True,
        enable_spreadsheet=True
    )

    with patch.object(dispatcher, '_push_to_webhook', new_callable=AsyncMock) as mock_webhook, \
         patch.object(dispatcher, '_push_to_spreadsheet', new_callable=AsyncMock) as mock_spreadsheet:

        mock_webhook.return_value = True
        mock_spreadsheet.return_value = True

        result = await dispatcher.dispatch([sample_tender])

        assert result["webhook"] == True
        assert result["spreadsheet"] == True
        mock_webhook.assert_called_once()
        mock_spreadsheet.assert_called_once()


@pytest.mark.asyncio
async def test_dispatch_webhook_only(sample_tender):
    """测试仅推送webhook"""
    dispatcher = PushDispatcher(
        enable_webhook=True,
        enable_spreadsheet=False
    )

    with patch.object(dispatcher, '_push_to_webhook', new_callable=AsyncMock) as mock_webhook:
        mock_webhook.return_value = True

        result = await dispatcher.dispatch([sample_tender])

        assert result["webhook"] == True
        assert result["spreadsheet"] is None


@pytest.mark.asyncio
async def test_dispatch_spreadsheet_only(sample_tender):
    """测试仅推送AI表格"""
    dispatcher = PushDispatcher(
        enable_webhook=False,
        enable_spreadsheet=True
    )

    with patch.object(dispatcher, '_push_to_spreadsheet', new_callable=AsyncMock) as mock_spreadsheet:
        mock_spreadsheet.return_value = True

        result = await dispatcher.dispatch([sample_tender])

        assert result["webhook"] is None
        assert result["spreadsheet"] == True


@pytest.mark.asyncio
async def test_dispatch_both_disabled(sample_tender):
    """测试双渠道都禁用"""
    dispatcher = PushDispatcher(
        enable_webhook=False,
        enable_spreadsheet=False
    )

    result = await dispatcher.dispatch([sample_tender])

    assert result["webhook"] is None
    assert result["spreadsheet"] is None


@pytest.mark.asyncio
async def test_dispatch_empty_list():
    """测试空列表推送"""
    dispatcher = PushDispatcher(
        enable_webhook=True,
        enable_spreadsheet=True
    )

    result = await dispatcher.dispatch([])

    assert result["webhook"] is None
    assert result["spreadsheet"] is None


@pytest.mark.asyncio
async def test_dispatch_webhook_failure(sample_tender):
    """测试webhook推送失败"""
    dispatcher = PushDispatcher(
        enable_webhook=True,
        enable_spreadsheet=True
    )

    with patch.object(dispatcher, '_push_to_webhook', new_callable=AsyncMock) as mock_webhook, \
         patch.object(dispatcher, '_push_to_spreadsheet', new_callable=AsyncMock) as mock_spreadsheet:

        mock_webhook.return_value = False
        mock_spreadsheet.return_value = True

        result = await dispatcher.dispatch([sample_tender])

        assert result["webhook"] == False
        assert result["spreadsheet"] == True


@pytest.mark.asyncio
async def test_dispatch_spreadsheet_failure(sample_tender):
    """测试AI表格推送失败"""
    dispatcher = PushDispatcher(
        enable_webhook=True,
        enable_spreadsheet=True
    )

    with patch.object(dispatcher, '_push_to_webhook', new_callable=AsyncMock) as mock_webhook, \
         patch.object(dispatcher, '_push_to_spreadsheet', new_callable=AsyncMock) as mock_spreadsheet:

        mock_webhook.return_value = True
        mock_spreadsheet.return_value = False

        result = await dispatcher.dispatch([sample_tender])

        assert result["webhook"] == True
        assert result["spreadsheet"] == False


@pytest.mark.asyncio
async def test_push_to_webhook_success(sample_tenders):
    """测试webhook推送成功"""
    dispatcher = PushDispatcher(enable_webhook=True)

    with patch('src.services.dingtalk_webhook.DingTalkWebhookPublisher') as MockWebhookPublisher:
        mock_instance = MagicMock()
        mock_instance.send_tenders_sync.return_value = True
        MockWebhookPublisher.return_value = mock_instance

        result = await dispatcher._push_to_webhook(sample_tenders)

        assert result == True
        mock_instance.send_tenders_sync.assert_called_once()


@pytest.mark.asyncio
async def test_push_to_spreadsheet_success(sample_tenders):
    """测试AI表格推送成功"""
    dispatcher = PushDispatcher(enable_spreadsheet=True)

    with patch('src.services.publisher.DingTalkPublisher') as MockPublisher:
        mock_instance = MagicMock()
        mock_instance.publish_tenders_sync.return_value = {
            "success": True,
            "count": len(sample_tenders)
        }
        MockPublisher.return_value = mock_instance

        result = await dispatcher._push_to_spreadsheet(sample_tenders)

        assert result == True
        mock_instance.publish_tenders_sync.assert_called_once()


@pytest.mark.asyncio
async def test_push_to_spreadsheet_failure(sample_tenders):
    """测试AI表格推送失败"""
    dispatcher = PushDispatcher(enable_spreadsheet=True)

    with patch('src.services.publisher.DingTalkPublisher') as MockPublisher:
        mock_instance = MagicMock()
        mock_instance.publish_tenders_sync.return_value = {
            "success": False,
            "count": 0
        }
        MockPublisher.return_value = mock_instance

        result = await dispatcher._push_to_spreadsheet(sample_tenders)

        assert result == False


def test_format_webhook_message(sample_tender):
    """测试格式化webhook消息"""
    dispatcher = PushDispatcher()

    message = dispatcher._format_webhook_message(sample_tender)

    assert sample_tender.title in message
    assert sample_tender.company_name in message
    assert sample_tender.source_url in message


def test_format_webhook_message_with_all_fields():
    """测试格式化包含所有字段的webhook消息"""
    dispatcher = PushDispatcher()

    tender = TenderInfo(
        title="完整测试招标",
        company_name="完整测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.OFFICIAL,
        source_url="https://test.com/full",
        publish_date=datetime(2026, 2, 12),
        deadline=datetime(2026, 3, 12),
        description="这是一个完整的测试描述",
        contact_info="张经理 13800138000"
    )

    message = dispatcher._format_webhook_message(tender)

    assert "完整测试招标" in message
    assert "完整测试公司" in message
    assert "https://test.com/full" in message


def test_tender_to_dict(sample_tender):
    """测试将TenderInfo转换为字典"""
    dispatcher = PushDispatcher()

    tender_dict = dispatcher._tender_to_dict(sample_tender)

    assert tender_dict["title"] == sample_tender.title
    assert tender_dict["company_name"] == sample_tender.company_name
    assert tender_dict["source_url"] == sample_tender.source_url


def test_tender_to_dict_with_optional_fields():
    """测试转换包含可选字段的TenderInfo"""
    dispatcher = PushDispatcher()

    tender = TenderInfo(
        title="测试招标",
        company_name="测试公司",
        industry=IndustryType.AUTOMOTIVE,
        source_type=SourceType.OFFICIAL,
        source_url="https://test.com/1",
        publish_date=datetime(2026, 2, 12),
        deadline=datetime(2026, 3, 12),
        description="测试描述",
        contact_info="测试联系方式"
    )

    tender_dict = dispatcher._tender_to_dict(tender)

    assert tender_dict["description"] == "测试描述"
    assert tender_dict["contact_info"] == "测试联系方式"


def test_singleton_push_dispatcher():
    """测试单例模式"""
    from src.services.push_dispatcher import push_dispatcher

    assert push_dispatcher is not None
    assert isinstance(push_dispatcher, PushDispatcher)


@pytest.mark.asyncio
async def test_dispatch_multiple_tenders(sample_tenders):
    """测试推送多条招标信息"""
    dispatcher = PushDispatcher(
        enable_webhook=True,
        enable_spreadsheet=True
    )

    with patch.object(dispatcher, '_push_to_webhook', new_callable=AsyncMock) as mock_webhook, \
         patch.object(dispatcher, '_push_to_spreadsheet', new_callable=AsyncMock) as mock_spreadsheet:

        mock_webhook.return_value = True
        mock_spreadsheet.return_value = True

        result = await dispatcher.dispatch(sample_tenders)

        assert result["webhook"] == True
        assert result["spreadsheet"] == True

        # 验证调用参数包含所有招标信息
        webhook_call_args = mock_webhook.call_args[0][0]
        assert len(webhook_call_args) == 3


@pytest.mark.asyncio
async def test_dispatch_with_exception(sample_tender):
    """测试推送时发生异常"""
    dispatcher = PushDispatcher(
        enable_webhook=True,
        enable_spreadsheet=True
    )

    with patch.object(dispatcher, '_push_to_webhook', new_callable=AsyncMock) as mock_webhook:
        mock_webhook.side_effect = Exception("网络错误")

        result = await dispatcher.dispatch([sample_tender])

        assert result["webhook"] == False


def test_default_configuration():
    """测试默认配置"""
    dispatcher = PushDispatcher()

    assert dispatcher.enable_webhook == True
    assert dispatcher.enable_spreadsheet == True


def test_custom_webhook_url():
    """测试自定义webhook URL"""
    custom_url = "https://custom.webhook.url/test"
    dispatcher = PushDispatcher(webhook_url=custom_url)

    assert dispatcher.webhook_url == custom_url


@pytest.mark.asyncio
async def test_dispatch_result_structure(sample_tender):
    """测试返回结果结构"""
    dispatcher = PushDispatcher(
        enable_webhook=True,
        enable_spreadsheet=True
    )

    with patch.object(dispatcher, '_push_to_webhook', new_callable=AsyncMock) as mock_webhook, \
         patch.object(dispatcher, '_push_to_spreadsheet', new_callable=AsyncMock) as mock_spreadsheet:

        mock_webhook.return_value = True
        mock_spreadsheet.return_value = True

        result = await dispatcher.dispatch([sample_tender])

        # 验证返回结果包含正确的键
        assert "webhook" in result
        assert "spreadsheet" in result
        assert "total" in result
        assert result["total"] == 1
