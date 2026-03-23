import pytest
from src.config import Settings

def test_settings_creation():
    settings = Settings(
        database_url="postgresql://localhost/test",
        dingtalk_app_key="test_key",
        dingtalk_app_secret="test_secret",
        dingtalk_spreadsheet_id="test_id"
    )
    assert settings.api_port == 8000
    assert settings.collect_interval_hours == 6
