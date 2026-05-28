"""
居民工具 —— 让 AI 能操作居民数据的工具集合

每个工具继承 BaseTool，封装一个 resident_dao 的函数。
AI 调用这些工具来查、增、改、删居民信息。
工具返回的都是文字，AI 直接读给用户看。
"""
import json

from agent.tools.base_tool import BaseTool
from database import resident_dao


def _format_resident(r: dict) -> str:
    """把一个居民字典转成易读的文字。"""
    lines = [
        f"姓名：{r.get('name') or '未知'}",
        f"身份证号：{r.get('id_card') or '未填写'}",
        f"电话：{r.get('phone') or '未填写'}",
        f"小区：{r.get('community_name') or '未填写'}",
        f"网格：{r.get('grid_name') or '未填写'}",
        f"楼号：{r.get('building_number') or '未填写'}",
        f"单元：{r.get('unit_number') or '未填写'}",
        f"楼层：{r.get('floor') or '未填写'}",
        f"户：{r.get('room') or '未填写'}",
    ]
    tags = r.get("tags") or ""
    if tags:
        lines.append(f"标签：{tags}")
    return "\n".join(lines)


class SearchResidentsTool(BaseTool):
    """搜索居民"""

    name = "search_residents"
    description = "搜索居民信息。可以按关键词（姓名/身份证/电话/小区/网格/楼号）、标签（如「低保户」）、小区名来筛选。返回匹配的居民列表。"

    parameters = {
        "type": "object",
        "properties": {
            "keyword": {
                "type": "string",
                "description": "搜索关键词，会在姓名、身份证号、电话、小区名、网格名、楼号中匹配",
            },
            "tag": {
                "type": "string",
                "description": "按标签筛选，如「低保户」、「独居老人」",
            },
            "community": {
                "type": "string",
                "description": "按小区名筛选",
            },
            "page": {
                "type": "integer",
                "description": "页码，从1开始，默认1",
            },
            "page_size": {
                "type": "integer",
                "description": "每页条数，默认20",
            },
        },
        "required": [],
    }

    def run(self, **kwargs) -> str:
        keyword = kwargs.get("keyword", "")
        tag = kwargs.get("tag", "")
        community = kwargs.get("community", "")
        page = kwargs.get("page", 1)
        page_size = kwargs.get("page_size", 20)

        result = resident_dao.search_residents(
            keyword=keyword,
            tag=tag,
            community=community,
            page=page,
            page_size=page_size,
        )

        total = result["total"]
        items = result["items"]

        if total == 0:
            return "没有找到匹配的居民。"

        lines = [f"共找到 {total} 条记录（第{page}页，每页{page_size}条）：\n"]
        for i, r in enumerate(items, 1):
            rid = r.get("id", "?")
            name = r.get("name", "未知")
            community_name = r.get("community_name", "")
            phone = r.get("phone", "")
            tags = r.get("tags", "")
            lines.append(f"{i}. [{rid}] {name}  {community_name}  {phone}")
            if tags:
                lines.append(f"   标签：{tags}")

        return "\n".join(lines)


class GetResidentDetailTool(BaseTool):
    """查看居民详情"""

    name = "get_resident_detail"
    description = "根据居民ID查看详细信息。当用户提到某个具体居民或想了解详情时使用。"

    parameters = {
        "type": "object",
        "properties": {
            "resident_id": {
                "type": "integer",
                "description": "居民的ID编号",
            },
        },
        "required": ["resident_id"],
    }

    def run(self, **kwargs) -> str:
        resident_id = kwargs.get("resident_id", 0)

        r = resident_dao.get_resident(resident_id)
        if r is None:
            return f"未找到ID为 {resident_id} 的居民。"

        return _format_resident(r)


class AddResidentTool(BaseTool):
    """新增居民"""

    name = "add_resident"
    description = "新增一个居民。姓名必填，其他字段选填。新增成功后返回新居民的ID。"

    parameters = {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": "姓名（必填）",
            },
            "id_card": {
                "type": "string",
                "description": "身份证号",
            },
            "phone": {
                "type": "string",
                "description": "电话号码",
            },
            "community_name": {
                "type": "string",
                "description": "小区名称",
            },
            "grid_name": {
                "type": "string",
                "description": "网格名称",
            },
            "building_number": {
                "type": "string",
                "description": "楼号",
            },
            "unit_number": {
                "type": "string",
                "description": "单元名称",
            },
            "floor": {
                "type": "string",
                "description": "楼层",
            },
            "room": {
                "type": "string",
                "description": "户号",
            },
            "tags": {
                "type": "string",
                "description": "标签，多个用逗号分隔，如「低保户,独居老人」",
            },
        },
        "required": ["name"],
    }

    def run(self, **kwargs) -> str:
        name = kwargs.get("name", "").strip()
        if not name:
            return "新增失败：姓名不能为空。"

        new_id = resident_dao.add_resident(kwargs)
        if new_id <= 0:
            return f"新增居民「{name}」失败，请稍后重试。"

        return f"已成功新增居民「{name}」，编号为 {new_id}。"


class UpdateResidentTool(BaseTool):
    """修改居民"""

    name = "update_resident"
    description = "修改一个居民的信息。需要提供居民ID，以及要修改的字段（只传要改的字段即可）。姓名和ID不能修改。"

    parameters = {
        "type": "object",
        "properties": {
            "resident_id": {
                "type": "integer",
                "description": "要修改的居民ID（必填）",
            },
            "id_card": {
                "type": "string",
                "description": "新的身份证号",
            },
            "phone": {
                "type": "string",
                "description": "新的电话号码",
            },
            "community_name": {
                "type": "string",
                "description": "新的小区名称",
            },
            "grid_name": {
                "type": "string",
                "description": "新的网格名称",
            },
            "building_number": {
                "type": "string",
                "description": "新的楼号",
            },
            "unit_number": {
                "type": "string",
                "description": "新的单元名称",
            },
            "floor": {
                "type": "string",
                "description": "新的楼层",
            },
            "room": {
                "type": "string",
                "description": "新的户号",
            },
            "tags": {
                "type": "string",
                "description": "新的标签，多个用逗号分隔",
            },
        },
        "required": ["resident_id"],
    }

    def run(self, **kwargs) -> str:
        resident_id = kwargs.pop("resident_id", 0)
        if resident_id <= 0:
            return "修改失败：请提供有效的居民ID。"

        ok = resident_dao.update_resident(resident_id, kwargs)
        if not ok:
            return f"修改居民 ID={resident_id} 失败，请检查ID是否正确。"

        return f"已成功修改居民 ID={resident_id} 的信息。"


class DeleteResidentTool(BaseTool):
    """删除居民"""

    name = "delete_resident"
    description = "删除一个居民。这个操作不可撤销，请确认用户意图后再执行。"

    parameters = {
        "type": "object",
        "properties": {
            "resident_id": {
                "type": "integer",
                "description": "要删除的居民ID（必填）",
            },
        },
        "required": ["resident_id"],
    }

    def run(self, **kwargs) -> str:
        resident_id = kwargs.get("resident_id", 0)
        if resident_id <= 0:
            return "删除失败：请提供有效的居民ID。"

        ok = resident_dao.delete_resident(resident_id)
        if not ok:
            return f"删除居民 ID={resident_id} 失败，请检查ID是否正确。"

        return f"已成功删除居民 ID={resident_id}。"


class ListTagsTool(BaseTool):
    """查看所有标签"""

    name = "list_tags"
    description = "查看系统中所有已有的标签，以及每个标签下有多少居民。用于了解有哪些标签可以筛选。"

    parameters = {
        "type": "object",
        "properties": {},
        "required": [],
    }

    def run(self, **kwargs) -> str:
        tags = resident_dao.get_all_tags()

        if not tags:
            return "当前系统中还没有任何标签。"

        lines = ["当前已有标签（按人数从多到少）：\n"]
        for t in tags:
            lines.append(f"- {t['name']}（{t['count']}人）")

        return "\n".join(lines)
