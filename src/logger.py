"""
日志模块 - 统一日志记录，支持文件日志和控制台输出
"""
import logging
import sys
from pathlib import Path
from typing import Optional
from logging.handlers import RotatingFileHandler
from datetime import datetime

# 全局 logger 实例
_logger_instance: Optional['Logger'] = None


class ColoredFormatter(logging.Formatter):
    """彩色格式化器"""

    # ANSI 颜色代码
    COLORS = {
        'DEBUG': '\033[36m',     # 青色
        'INFO': '\033[32m',      # 绿色
        'WARNING': '\033[33m',   # 黄色
        'ERROR': '\033[31m',     # 红色
        'CRITICAL': '\033[35m',  # 紫色
    }
    RESET = '\033[0m'

    def format(self, record):
        # 添加颜色
        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = f"{self.COLORS[levelname]}{levelname}{self.RESET}"
        return super().format(record)


class Logger:
    """日志管理类（单例模式）"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        self._log_dir = Path("logs")
        self._log_level = logging.INFO
        self._logger: Optional[logging.Logger] = None

        self._setup_logger()

    def _setup_logger(self):
        """设置日志记录器"""
        # 创建 logger
        self._logger = logging.getLogger("lab_trend_narrative")
        self._logger.setLevel(self._log_level)

        # 清除已有的 handlers
        self._logger.handlers.clear()

        # 创建 logs 目录
        self._log_dir = Path(self._log_dir)
        self._log_dir.mkdir(parents=True, exist_ok=True)

        # 文件 handler（自动轮转）
        log_file = self._log_dir / f"app_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '[%(asctime)s] %(levelname)s [%(name)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_formatter)
        self._logger.addHandler(file_handler)

        # 控制台 handler（彩色输出）
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = ColoredFormatter(
            '[%(asctime)s] %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        console_handler.setFormatter(console_formatter)
        self._logger.addHandler(console_handler)

    def set_level(self, level: str):
        """设置日志级别"""
        level_map = {
            'DEBUG': logging.DEBUG,
            'INFO': logging.INFO,
            'WARNING': logging.WARNING,
            'ERROR': logging.ERROR,
            'CRITICAL': logging.CRITICAL,
        }
        if level.upper() in level_map:
            self._log_level = level_map[level.upper()]
            if self._logger:
                self._logger.setLevel(self._log_level)

    def set_log_dir(self, log_dir: str):
        """设置日志目录"""
        self._log_dir = Path(log_dir)
        self._setup_logger()

    def debug(self, message: str):
        """记录 DEBUG 日志"""
        if self._logger:
            self._logger.debug(message)

    def info(self, message: str):
        """记录 INFO 日志"""
        if self._logger:
            self._logger.info(message)

    def warning(self, message: str):
        """记录 WARNING 日志"""
        if self._logger:
            self._logger.warning(message)

    def error(self, message: str):
        """记录 ERROR 日志"""
        if self._logger:
            self._logger.error(message)

    def critical(self, message: str):
        """记录 CRITICAL 日志"""
        if self._logger:
            self._logger.critical(message)

    def exception(self, message: str):
        """记录异常日志（包含堆栈信息）"""
        if self._logger:
            self._logger.exception(message)

    @property
    def logger(self) -> logging.Logger:
        """获取原始 logger 对象"""
        return self._logger


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    获取 logger 实例

    Args:
        name: 可选的模块名称，用于区分不同模块的日志

    Returns:
        logging.Logger 实例
    """
    global _logger_instance

    if _logger_instance is None:
        _logger_instance = Logger()

    if name:
        # 返回带有特定名称的 logger
        return logging.getLogger(f"lab_trend_narrative.{name}")

    return _logger_instance.logger


# 便捷函数
def debug(message: str, module: Optional[str] = None):
    """记录 DEBUG 日志"""
    logger = get_logger(module) if module else get_logger()
    logger.debug(message)


def info(message: str, module: Optional[str] = None):
    """记录 INFO 日志"""
    logger = get_logger(module) if module else get_logger()
    logger.info(message)


def warning(message: str, module: Optional[str] = None):
    """记录 WARNING 日志"""
    logger = get_logger(module) if module else get_logger()
    logger.warning(message)


def error(message: str, module: Optional[str] = None):
    """记录 ERROR 日志"""
    logger = get_logger(module) if module else get_logger()
    logger.error(message)


def critical(message: str, module: Optional[str] = None):
    """记录 CRITICAL 日志"""
    logger = get_logger(module) if module else get_logger()
    logger.critical(message)


if __name__ == '__main__':
    # 测试日志模块
    logger = get_logger('test')

    logger.debug("这是一条 DEBUG 日志")
    logger.info("这是一条 INFO 日志")
    logger.warning("这是一条 WARNING 日志")
    logger.error("这是一条 ERROR 日志")
    logger.critical("这是一条 CRITICAL 日志")

    print("\n=== 日志模块测试完成 ===")