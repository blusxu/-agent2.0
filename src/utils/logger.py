"""
操作日志模块 —— 记录谁在什么时间做了什么操作。

日志格式：每行一个 JSON 对象，方便程序读取和人工查看。
日志路径从 config.json 的 log_path 读取。
"""

import json
import os
from datetime import datetime

from utils.config import load_config, resolve_path


def _ensure_log_dir(log_path: str) -> None:
    """确保日志文件所在目录存在"""
    log_dir = os.path.dirname(log_path)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)


def log_operation(action: str, detail: str = "") -> None:
    """
    记录一条操作日志。

    参数：
        action: 操作类型，如 "新增居民"、"删除文档"、"修改配置"
        detail: 操作详情，如 "姓名：张三 身份证号：110101..."
    """
    config = load_config()
    log_path = resolve_path(config.get("log_path", "logs/app.log"))

    _ensure_log_dir(log_path)

    entry = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "action": action,
        "detail": detail,
    }

    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass  # 日志写入失败不影响主流程


def get_recent_logs(limit: int = 50) -> list[dict]:
    """
    读取最近的日志记录。

    参数：
        limit: 最多读取多少条，默认 50 条

    返回：
        日志列表，最新的在前面。每个元素是 {"time": ..., "action": ..., "detail": ...}
    """
    config = load_config()
    log_path = resolve_path(config.get("log_path", "logs/app.log"))

    if not os.path.exists(log_path):
        return []

    logs = []
    try:
        with open(log_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    logs.append(json.loads(line))
                except json.JSONDecodeError:
                    continue  # 跳过损坏的行
    except OSError:
        return []

    # 最新在前
    logs.reverse()
    return logs[:limit]
