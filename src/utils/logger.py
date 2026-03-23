# src/utils/logger.py
"""
结构化日志系统

提供统一的结构化日志记录功能，支持上下文信息记录。
"""

import os
import json
import logging
from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any
from functools import lru_cache


class LogLevel(str, Enum):
    """日志级别"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"

    def to_logging(self) -> int:
        """转换为标准logging级别"""
        mapping = {
            LogLevel.DEBUG: logging.DEBUG,
            LogLevel.INFO: logging.INFO,
            LogLevel.WARNING: logging.WARNING,
            LogLevel.ERROR: logging.ERROR,
        }
        return mapping[self]


class LogRecord:
    """日志记录"""

    def __init__(
        self,
        level: LogLevel,
        message: str,
        module: str,
        timestamp: datetime,
        context: Optional[Dict[str, Any]] = None
    ):
        self.level = level
        self.message = message
        self.module = module
        self.timestamp = timestamp
        self.context = context or {}

    def to_dict(self) -> Dict[str, Any]:
        """序列化为字典"""
        return {
            "level": self.level.value,
            "message": self.message,
            "module": self.module,
            "timestamp": self.timestamp.isoformat(),
            "context": self.context
        }

    def to_json(self) -> str:
        """序列化为JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False)


class StructuredLogger:
    """结构化日志器"""

    def __init__(self, name: str):
        self.name = name
        self._logger = logging.getLogger(name)

    def _log(self, level: LogLevel, message: str, context: Optional[Dict[str, Any]] = None):
        """内部日志方法"""
        log_data = {
            "message": message,
            "context": context or {}
        }
        log_str = f"{message} | {json.dumps(context, ensure_ascii=False)}" if context else message
        self._logger.log(level.to_logging(), log_str)

    def debug(self, message: str, context: Optional[Dict[str, Any]] = None):
        """记录DEBUG级别日志"""
        self._log(LogLevel.DEBUG, message, context)

    def info(self, message: str, context: Optional[Dict[str, Any]] = None):
        """记录INFO级别日志"""
        self._log(LogLevel.INFO, message, context)

    def warning(self, message: str, context: Optional[Dict[str, Any]] = None):
        """记录WARNING级别日志"""
        self._log(LogLevel.WARNING, message, context)

    def error(self, message: str, context: Optional[Dict[str, Any]] = None):
        """记录ERROR级别日志"""
        self._log(LogLevel.ERROR, message, context)

    def log_tender_result(
        self,
        tender_id: int,
        title: str,
        passed: bool,
        level: str,
        confidence: int,
        reasons: Optional[list] = None
    ):
        """记录招标处理结果"""
        context = {
            "tender_id": tender_id,
            "title": title[:50],
            "passed": passed,
            "level": level,
            "confidence": confidence,
            "reasons": reasons or []
        }
        if passed:
            self.info(f"招标通过 [{level}级]", context)
        else:
            self.warning(f"招标拒绝", context)

    def log_collection_stats(
        self,
        source: str,
        total: int,
        valid: int,
        duration_ms: int
    ):
        """记录采集统计"""
        context = {
            "source": source,
            "total": total,
            "valid": valid,
            "invalid": total - valid,
            "valid_rate": round(valid / total * 100, 2) if total > 0 else 0,
            "duration_ms": duration_ms
        }
        self.info(f"采集完成: {source}", context)

    def log_push_result(
        self,
        channel: str,
        success: int,
        failed: int
    ):
        """记录推送结果"""
        context = {
            "channel": channel,
            "success": success,
            "failed": failed,
            "total": success + failed
        }
        if failed > 0:
            self.warning(f"推送完成(有失败): {channel}", context)
        else:
            self.info(f"推送完成: {channel}", context)


@lru_cache(maxsize=128)
def get_logger(name: str) -> StructuredLogger:
    """获取日志器（带缓存）"""
    return StructuredLogger(name)


def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    json_format: bool = False
):
    """
    配置日志系统

    Args:
        level: 日志级别 (DEBUG/INFO/WARNING/ERROR)
        log_file: 日志文件路径（可选）
        json_format: 是否使用JSON格式
    """
    # 获取根日志器
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, level.upper()))

    # 清除现有处理器
    root_logger.handlers.clear()

    # 创建格式化器
    if json_format:
        formatter = logging.Formatter(
            '{"time": "%(asctime)s", "level": "%(levelname)s", '
            '"name": "%(name)s", "message": %(message)s}'
        )
    else:
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # 文件处理器
    if log_file:
        # 确保日志目录存在
        log_dir = os.path.dirname(log_file)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir)

        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # 设置第三方库日志级别
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
