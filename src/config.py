"""应用配置模块"""
from functools import lru_cache
from typing import Dict, Optional
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


class Settings:
    """应用配置（手动读取环境变量）"""

    def __init__(self):
        self.database_url: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./tender_service.db")
        self.dingtalk_app_key: str = os.getenv("DINGTALK_APP_KEY", "")
        self.dingtalk_app_secret: str = os.getenv("DINGTALK_APP_SECRET", "")
        self.dingtalk_spreadsheet_base_id: str = os.getenv("DINGTALK_SPREADSHEET_BASE_ID", "")
        self.dingtalk_sheet_id_or_name: str = os.getenv("DINGTALK_SHEET_ID_OR_NAME", "招标信息")
        self.dingtalk_operator_id: str = os.getenv("DINGTALK_OPERATOR_ID", "")
        self.dingtalk_webhook_url: str = os.getenv("DINGTALK_WEBHOOK_URL", "")
        self.tavily_api_key: Optional[str] = os.getenv("TAVILY_API_KEY")
        self.openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")

        self.http_proxy: str = os.getenv("HTTP_PROXY", "")
        self.https_proxy: str = os.getenv("HTTPS_PROXY", "")

        self.api_host: str = os.getenv("API_HOST", "0.0.0.0")
        self.api_port: int = int(os.getenv("API_PORT", "8000"))
        self.debug: bool = os.getenv("DEBUG", "True").lower() == "true"
        self.collect_interval_hours: int = int(os.getenv("COLLECT_INTERVAL_HOURS", "6"))
        self.max_pages_per_source: int = int(os.getenv("MAX_PAGES_PER_SOURCE", "10"))

    @property
    def proxies(self) -> Dict[str, str]:
        """获取代理配置"""
        proxies = {}
        if self.http_proxy:
            proxies["http://"] = self.http_proxy
        if self.https_proxy:
            proxies["https://"] = self.https_proxy
        return proxies


@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


# 导出实例
settings = get_settings()

# Feedback system settings
FEEDBACK_SYNC_INTERVAL_MINUTES = 30
MIN_FEEDBACK_THRESHOLD = 5  # Minimum feedback count to trigger optimization

# Optimizer settings
USEFUL_KEYWORDS_TOP_N = 10  # Extract top N keywords from useful records
JUNK_KEYWORDS_TOP_N = 20  # Extract top N keywords from useless records
TRUSTED_DOMAINS_TOP_N = 15  # Extract top N trusted domains

# Backup settings
BACKUP_DIR = "backups/keywords"
MAX_BACKUPS = 30  # Keep last 30 days of backups
