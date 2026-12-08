import logging
import os
from datetime import datetime

# 日志目录按运行目录算；本项目约定必须在项目根目录执行（见 PROJECT_CONTEXT 3.4）
LOG_DIR = "logs"


def _today_log_file() -> str:
    # 函数名前面的下划线表示只给本模块内部用，外面只该调 create_logger
    # 文件名按进程启动那一刻的日期算：命令行一次就退出，不存在跨午夜还在写旧文件的情况
    day = datetime.now().strftime("%Y%m%d")
    return os.path.join(LOG_DIR, "app-" + day + ".log")


def create_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)

    # 同名的 Logger 是全局唯一的，重复调用会拿到同一个对象；这里先判一次，避免每调一次就多挂一个 handler，一条日志写好几遍
    if logger.handlers:
        return logger

    # 目录不先建好，FileHandler 打开文件时会直接抛 FileNotFoundError
    os.makedirs(LOG_DIR, exist_ok=True)

    # 格式：时间 | 级别 | 模块名 | 消息
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    # 编码必须显式指定 utf-8：Windows 上 FileHandler 默认用系统编码（GBK），遇到 GBK 编不了的字符会直接抛 UnicodeEncodeError
    file_handler = logging.FileHandler(_today_log_file(), encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # 写本地文件不贵，级别先放到最松，让 debug 也能落盘；要收紧就改这一行
    logger.setLevel(logging.DEBUG)

    # 不让日志再往上级传：否则 root logger 会把同一条日志再输出一遍
    logger.propagate = False

    return logger
