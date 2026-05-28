"""
数据库初始化模块 —— 自动创建 residents 和 documents 两张表。

调用一次 init_db() 即可。重复调用安全，不会覆盖已有数据。
"""
from database.connection import get_connection

# residents 表建表语句
_CREATE_RESIDENTS = """
CREATE TABLE IF NOT EXISTS residents (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,      -- 姓名（唯一必填）
    id_card         TEXT    DEFAULT '',    -- 身份证号
    phone           TEXT    DEFAULT '',    -- 电话号
    community_name  TEXT    DEFAULT '',    -- 小区名称
    grid_name       TEXT    DEFAULT '',    -- 网格名称
    building_number TEXT    DEFAULT '',    -- 楼号
    unit_number     TEXT    DEFAULT '',    -- 单元
    floor           TEXT    DEFAULT '',    -- 层
    room            TEXT    DEFAULT '',    -- 户
    tags            TEXT    DEFAULT '',    -- 标签，英文逗号分隔
    extra_data      TEXT    DEFAULT '{}',  -- 预留扩展字段（JSON格式）
    source_doc_id   INTEGER DEFAULT 0,    -- 来源文档ID，0=手动录入
    created_at      TEXT    DEFAULT (datetime('now','localtime')),
    updated_at      TEXT    DEFAULT (datetime('now','localtime'))
);
"""

# documents 表建表语句
_CREATE_DOCUMENTS = """
CREATE TABLE IF NOT EXISTS documents (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    filename       TEXT    NOT NULL,   -- 文件名
    file_path      TEXT    NOT NULL,   -- 完整路径
    file_type      TEXT    DEFAULT '', -- docx / xlsx / pdf
    file_size      INTEGER DEFAULT 0,  -- 文件大小（字节）
    resident_count INTEGER DEFAULT 0,  -- 导入居民数量
    import_time    TEXT    DEFAULT (datetime('now','localtime')),
    notes          TEXT    DEFAULT ''  -- 备注
);
"""


def init_db() -> None:
    """初始化数据库，创建所有表（表不存在才创建，已有则不操作）。"""
    conn = get_connection()
    try:
        conn.execute(_CREATE_RESIDENTS)
        conn.execute(_CREATE_DOCUMENTS)
        conn.commit()
    finally:
        conn.close()
