# tests/test_logger.py
"""
日志系统测试
"""

import pytest
import logging
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch
from src.utils.logger import (
    StructuredLogger,
    LogRecord,
    LogLevel,
    get_logger,
    setup_logging
)


class TestLogRecord:
    """测试日志记录模型"""

    def test_log_record_basic(self):
        """测试基本日志记录"""
        record = LogRecord(
            level=LogLevel.INFO,
            message="测试消息",
            module="test_module",
            timestamp=datetime.now()
        )

        assert record.level == LogLevel.INFO
        assert record.message == "测试消息"
        assert record.module == "test_module"

    def test_log_record_with_context(self):
        """测试带上下文的日志记录"""
        record = LogRecord(
            level=LogLevel.WARNING,
            message="招标被拒绝",
            module="quality_filter",
            timestamp=datetime.now(),
            context={
                "tender_id": 123,
                "reason": "是货代公司"
            }
        )

        assert record.context["tender_id"] == 123
        assert record.context["reason"] == "是货代公司"

    def test_log_record_to_dict(self):
        """测试日志记录序列化"""
        timestamp = datetime(2026, 3, 23, 10, 30, 0)
        record = LogRecord(
            level=LogLevel.ERROR,
            message="分析失败",
            module="ai_analyzer",
            timestamp=timestamp,
            context={"error": "API timeout"}
        )

        result = record.to_dict()

        assert result["level"] == "ERROR"
        assert result["message"] == "分析失败"
        assert result["module"] == "ai_analyzer"
        assert result["context"]["error"] == "API timeout"


class TestLogLevel:
    """测试日志级别"""

    def test_log_level_values(self):
        """测试日志级别值"""
        assert LogLevel.DEBUG.value == "DEBUG"
        assert LogLevel.INFO.value == "INFO"
        assert LogLevel.WARNING.value == "WARNING"
        assert LogLevel.ERROR.value == "ERROR"

    def test_log_level_to_logging(self):
        """测试转换为标准logging级别"""
        assert LogLevel.DEBUG.to_logging() == logging.DEBUG
        assert LogLevel.INFO.to_logging() == logging.INFO
        assert LogLevel.WARNING.to_logging() == logging.WARNING
        assert LogLevel.ERROR.to_logging() == logging.ERROR


class TestStructuredLogger:
    """测试结构化日志器"""

    def test_structured_logger_creation(self):
        """测试日志器创建"""
        logger = StructuredLogger("test_module")
        assert logger.name == "test_module"

    def test_structured_logger_info(self):
        """测试INFO级别日志"""
        import logging
        with patch('logging.getLogger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            logger = StructuredLogger("test")
            logger.info("测试消息", {"key": "value"})
            mock_logger.log.assert_called_once()

    def test_structured_logger_with_context(self):
        """测试带上下文的日志"""
        import logging
        with patch('logging.getLogger') as mock_get_logger:
            mock_logger = MagicMock()
            mock_get_logger.return_value = mock_logger
            logger = StructuredLogger("test")
            logger.info("招标通过", {
                "tender_id": 1,
                "level": "A",
                "confidence": 90
            })
            # 验证调用发生
            mock_logger.log.assert_called_once()


class TestSetupLogging:
    """测试日志配置"""

    def test_setup_logging_default(self):
        """测试默认日志配置"""
        # 不应抛出异常
        setup_logging()
        logger = get_logger("test")
        assert logger is not None

    def test_setup_logging_with_level(self):
        """测试指定级别的日志配置"""
        setup_logging(level="DEBUG")
        # 检查根日志器级别
        root_logger = logging.getLogger()
        assert root_logger.level == logging.DEBUG


class TestGetLogger:
    """测试获取日志器"""

    def test_get_logger_returns_structured_logger(self):
        """测试返回结构化日志器"""
        logger = get_logger("test_module")
        assert isinstance(logger, StructuredLogger)

    def test_get_logger_caches_loggers(self):
        """测试日志器缓存"""
        logger1 = get_logger("cache_test")
        logger2 = get_logger("cache_test")
        assert logger1 is logger2
