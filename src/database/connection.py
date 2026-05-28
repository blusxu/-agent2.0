"""
数据库连接模块 —— 建立和管理 SQLite 数据库连接。

每次调用 get_connection() 获取一个连接。
用完记得 conn.close() 关闭。
"""
import os
import sqlite3

from utils.config import load_config, resolve_path


def get_connection() -> sqlite3.Connection:
    """
    获取数据库连接。

    自动完成：
    1. 读 config.json 获取数据库文件路径
    2. 如果目录不存在，自动创建
    3. 启用 WAL 模式（写入和读取可以同时进行）
    4. 启用外键约束
    5. 返回行的数据可以用字典方式访问（row['name']）
    """
    config = load_config()
    db_path = resolve_path(config.get("db_path", "data/community.db"))

    # 确保数据库文件所在目录存在
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir, exist_ok=True)

    # 建立连接
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row   # 让查询结果可以用列名访问
    conn.execute("PRAGMA journal_mode=WAL")     # WAL 模式，读写不冲突
    conn.execute("PRAGMA foreign_keys=ON")      # 启用外键

    return conn
