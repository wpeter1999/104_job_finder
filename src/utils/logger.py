"""日誌工具"""

from loguru import logger
import sys

# 配置 logger
logger.remove()  # 移除預設 handler
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)

logger.add(
    "logs/job_finder_{time:YYYY-MM-DD}.log",
    rotation="00:00",  # 每天午夜輪換
    retention="30 days",  # 保留 30 天
    level="DEBUG"
)

__all__ = ["logger"]
