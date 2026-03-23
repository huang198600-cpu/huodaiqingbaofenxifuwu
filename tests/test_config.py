import pytest
import os
from unittest.mock import patch
from src.config import Settings, get_settings

def test_settings_creation():
    """测试 Settings 使用环境变量创建"""
    # 清除缓存以测试新设置
    get_settings.cache_clear()

    with patch.dict(os.environ, {
        "DATABASE_URL": "postgresql://localhost/test",
        "DINGTALK_APP_KEY": "test_key",
        "DINGTALK_APP_SECRET": "test_secret",
        "DINGTALK_SPREADSHEET_BASE_ID": "test_id",
        "API_PORT": "8000",
        "COLLECT_INTERVAL_HOURS": "6"
    }):
        settings = Settings()
        assert settings.api_port == 8000
        assert settings.collect_interval_hours == 6
        assert settings.database_url == "postgresql://localhost/test"
