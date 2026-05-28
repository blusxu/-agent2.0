"""
居民数据操作模块 —— 提供居民的增删改查、搜索、标签统计、批量导入。

所有数据库操作使用参数化查询，防止SQL注入。
所有函数内部处理异常，不会向上抛错。
"""
from database.connection import get_connection

# 允许通过 update_resident 修改的字段白名单
_ALLOWED_COLUMNS = {
    "id_card", "phone", "community_name", "grid_name",
    "building_number", "unit_number", "floor", "room",
    "tags", "extra_data", "source_doc_id",
}


def _row_to_dict(row) -> dict:
    """把数据库行对象转为普通字典。"""
    if row is None:
        return None
    return dict(row)


def add_resident(data: dict) -> int:
    """
    新增一个居民，返回新居民的ID。
    如果出错返回 -1。

    参数 data 可包含的键（与数据库字段对应）：
        name（必填）, id_card, phone, community_name, grid_name,
        building_number, unit_number, floor, room, tags, extra_data, source_doc_id
    """
    name = data.get("name", "").strip()
    if not name:
        return -1

    sql = """
        INSERT INTO residents (name, id_card, phone, community_name, grid_name,
                               building_number, unit_number, floor, room,
                               tags, extra_data, source_doc_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    params = (
        name,
        data.get("id_card", ""),
        data.get("phone", ""),
        data.get("community_name", ""),
        data.get("grid_name", ""),
        data.get("building_number", ""),
        data.get("unit_number", ""),
        data.get("floor", ""),
        data.get("room", ""),
        data.get("tags", ""),
        data.get("extra_data", "{}"),
        data.get("source_doc_id", 0),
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


def update_resident(resident_id: int, data: dict) -> bool:
    """
    更新居民信息。只更新 data 中提供的字段。
    返回 True 表示成功，False 表示失败。

    注意：name, id, created_at 不允许通过此函数修改。
    """
    # 移除不允许修改的字段
    forbidden = {"id", "name", "created_at"}
    fields = {k: v for k, v in data.items() if k in _ALLOWED_COLUMNS and k not in forbidden}
    if not fields:
        return False

    # 动态构建 SET 子句
    set_parts = [f"{k} = ?" for k in fields.keys()]
    set_clause = ", ".join(set_parts)
    values = list(fields.values())
    # 加上 updated_at
    set_clause += ", updated_at = datetime('now','localtime')"
    values.append(resident_id)

    sql = f"UPDATE residents SET {set_clause} WHERE id = ?"

    conn = None
    try:
        conn = get_connection()
        cursor = conn.execute(sql, values)
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        return False
    finally:
        if conn:
            conn.close()


def delete_resident(resident_id: int) -> bool:
    """删除指定ID的居民。返回 True 表示成功。"""
    conn = None
    try:
        conn = get_connection()
        cursor = conn.execute("DELETE FROM residents WHERE id = ?", (resident_id,))
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        return False
    finally:
        if conn:
            conn.close()


def get_resident(resident_id: int) -> dict | None:
    """根据ID查询单个居民，返回字典。不存在时返回 None。"""
    conn = None
    try:
        conn = get_connection()
        row = conn.execute("SELECT * FROM residents WHERE id = ?", (resident_id,)).fetchone()
        return _row_to_dict(row)
    except Exception:
        return None
    finally:
        if conn:
            conn.close()


def search_residents(keyword: str = "",
                     tag: str = "",
                     community: str = "",
                     page: int = 1,
                     page_size: int = 20) -> dict:
    """
    搜索居民，支持关键词、标签、小区筛选，分页返回。

    返回格式：
        {"total": 总数, "page": 当前页, "page_size": 每页条数, "items": [居民字典列表]}
    """
    conditions = []
    params = []

    # 关键词搜索（在姓名、身份证、电话中匹配）
    if keyword:
        kw = f"%{keyword}%"
        conditions.append(
            "(name LIKE ? OR id_card LIKE ? OR phone LIKE ? "
            "OR community_name LIKE ? OR grid_name LIKE ? OR building_number LIKE ?)"
        )
        params.extend([kw, kw, kw, kw, kw, kw])

    # 标签筛选
    if tag:
        conditions.append("tags LIKE ?")
        params.append(f"%{tag}%")

    # 小区筛选
    if community:
        conditions.append("community_name LIKE ?")
        params.append(f"%{community}%")

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    # 先查总数
    count_sql = f"SELECT COUNT(*) FROM residents {where_clause}"

    conn = None
    try:
        conn = get_connection()

        total = conn.execute(count_sql, params).fetchone()[0]

        # 再查分页数据
        offset = (page - 1) * page_size
        data_sql = (f"SELECT * FROM residents {where_clause} "
                    f"ORDER BY updated_at DESC LIMIT ? OFFSET ?")
        rows = conn.execute(data_sql, params + [page_size, offset]).fetchall()

        items = [dict(r) for r in rows]
        return {"total": total, "page": page, "page_size": page_size, "items": items}
    except Exception:
        return {"total": 0, "page": page, "page_size": page_size, "items": []}
    finally:
        if conn:
            conn.close()


def get_all_tags() -> list[dict]:
    """
    获取所有标签及其出现次数，按数量从大到小排序。

    返回格式：
        [{"name": "低保户", "count": 35}, {"name": "独居老人", "count": 12}, ...]
    """
    conn = None
    try:
        conn = get_connection()
        rows = conn.execute(
            "SELECT tags FROM residents WHERE tags != '' AND tags IS NOT NULL"
        ).fetchall()

        # 统计每个标签出现次数
        tag_count = {}
        for row in rows:
            raw = row["tags"]
            if not raw:
                continue
            for t in raw.split(","):
                t = t.strip()
                if t:
                    tag_count[t] = tag_count.get(t, 0) + 1

        # 转为列表，按数量降序
        result = [{"name": k, "count": v} for k, v in tag_count.items()]
        result.sort(key=lambda x: x["count"], reverse=True)
        return result
    except Exception:
        return []
    finally:
        if conn:
            conn.close()


def batch_add_residents(data_list: list[dict]) -> tuple[int, int]:
    """
    批量新增居民，返回 (成功数量, 跳过数量)。

    每一条 data 格式同 add_resident。
    如果某条数据 name 为空则跳过。
    """
    if not data_list:
        return (0, 0)

    sql = """
        INSERT INTO residents (name, id_card, phone, community_name, grid_name,
                               building_number, unit_number, floor, room,
                               tags, extra_data, source_doc_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    count = 0
    skipped = 0
    conn = None
    try:
        conn = get_connection()
        for data in data_list:
            name = data.get("name", "").strip()
            if not name:
                skipped += 1
                continue
            params = (
                name,
                data.get("id_card", ""),
                data.get("phone", ""),
                data.get("community_name", ""),
                data.get("grid_name", ""),
                data.get("building_number", ""),
                data.get("unit_number", ""),
                data.get("floor", ""),
                data.get("room", ""),
                data.get("tags", ""),
                data.get("extra_data", "{}"),
                data.get("source_doc_id", 0),
            )
            conn.execute(sql, params)
            count += 1
        conn.commit()
        return (count, skipped)
    except Exception:
        return (0, skipped)
    finally:
        if conn:
            conn.close()
