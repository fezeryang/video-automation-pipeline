"""
日志工具：统一日志格式，支持文件 + 控制台双输出
"""
import logging
import sys
from datetime import datetime
from pathlib import Path


def get_logger(name: str, log_dir: str = None, level: int = logging.INFO) -> logging.Logger:
    """
    获取带文件输出的 logger。
    :param name: logger 名称
    :param log_dir: 日志目录（None 则只输出到控制台）
    :param level: 日志级别
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger  # 已初始化，直接返回

    logger.setLevel(level)
    fmt = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 控制台
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    # 文件
    if log_dir:
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        fh = logging.FileHandler(
            Path(log_dir) / f"build_{ts}.log",
            encoding="utf-8",
        )
        fh.setFormatter(fmt)
        logger.addHandler(fh)

    return logger
