"""
文档记录操作模块 —— 提供文档导入记录的新增和查询。

所有数据库操作使用参数化查询，防止SQL注入。
所有函数内部处理异常，不会向上抛错。
"""
from database.connection import get_connection


def _row_to_dict(row) -> dict:
    """把数据库行对象转为普通字典。"""
    if row is None:
        return None
    return dict(row)


def add_document(data: dict) -> int:
    """
    记录一次文档导入，返回新记录的ID。
    如果出错返回 -1。

    参数 data 可包含的键：
        filename（必填）, file_path（必填）, file_type, file_size,
        resident_count, notes
    """
    filename = data.get("filename", "").strip()
    file_path = data.get("file_path", "").strip()
    if not filename or not file_path:
        return -1

    sql = """
        INSERT INTO documents (filename, file_path, file_type, file_size,
                               resident_count, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """
    params = (
        filename,
        file_path,
        data.get("file_type", ""),
        data.get("file_size", 0),
        data.get("resident_count", 0),
        data.get("notes", ""),
    )

    conn = None
    try:
        conn = get_connection()
        cur = conn.execute(sql, params)
        conn.commit()
        new_id = cur.lastrowid
        return new_id
    except Exception:
        return -1
    finally:
        if conn:
            conn.close()


def get_recent_documents(limit: int = 10) -> list[dict]:
    """
    获取最近导入的文档记录，最新导入的排在最前。

    返回格式：
        [{"id": 1, "filename": "走访记录.xlsx", ...}, ...]
    """
    conn = None
    try:
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM documents ORDER BY import_time DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    except Exception:
        return []
    finally:
        if conn:
            conn.close()
