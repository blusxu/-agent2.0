"""
工具注册表 —— 统一管理所有AI工具

加新工具只需两步：
  1. 在 tools/ 下新建工具文件，继承 BaseTool
  2. 在这里加一行注册

所有工具通过这个模块获取，AI核心只依赖这个模块，
不直接引用各个工具文件。
"""
from agent.tools.base_tool import BaseTool
from agent.tools.resident_tools import (
    SearchResidentsTool,
    GetResidentDetailTool,
    AddResidentTool,
    UpdateResidentTool,
    DeleteResidentTool,
    ListTagsTool,
)
from agent.tools.file_tools import (
    ReadFileTool,
    WriteFileTool,
    ListFilesTool,
)
from agent.tools.import_tools import (
    ImportDocumentTool,
)

# ============================================================
# 工具注册列表 —— 加新工具在这里加一行即可
# ============================================================
_ALL_TOOLS: list[BaseTool] = [
    # 居民相关（6个）
    SearchResidentsTool(),
    GetResidentDetailTool(),
    AddResidentTool(),
    UpdateResidentTool(),
    DeleteResidentTool(),
    ListTagsTool(),
    # 文件相关（3个）
    ReadFileTool(),
    WriteFileTool(),
    ListFilesTool(),
    # 文档导入（1个）
    ImportDocumentTool(),
]

# 工具名 → 工具实例的映射，方便按名称查找
_TOOL_MAP: dict[str, BaseTool] = {t.name: t for t in _ALL_TOOLS}


def get_all_tools() -> list[BaseTool]:
    """获取所有已注册的工具实例。"""
    return _ALL_TOOLS


def get_tools_for_openai() -> list[dict]:
    """获取所有工具的 OpenAI function calling 格式列表。"""
    return [t.to_openai_tool() for t in _ALL_TOOLS]


def get_tool_by_name(name: str) -> BaseTool | None:
    """按工具名查找工具实例，找不到返回 None。"""
    return _TOOL_MAP.get(name)


def get_tool_count() -> int:
    """获取已注册的工具数量。"""
    return len(_ALL_TOOLS)
