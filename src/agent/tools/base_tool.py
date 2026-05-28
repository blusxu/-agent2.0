"""
工具基类 —— 所有AI工具的统一模板

每个工具继承 BaseTool，提供三个信息：
  name        - 工具名，AI 用它来识别工具
  description - 功能说明，AI 据此判断什么时候用这个工具
  parameters  - 参数定义，AI 据此从用户话里提取参数

加新工具只需：
  1. 继承 BaseTool，填好上面三个信息
  2. 在 tool_registry.py 注册一行
"""


class BaseTool:
    """所有工具的基类"""

    name: str = ""          # 工具名，如 "search_residents"
    description: str = ""   # 告诉AI这个工具干什么用
    parameters: dict = {}   # 参数定义（OpenAI function calling 格式）

    def run(self, **kwargs) -> str:
        """执行工具，返回文字结果给AI看"""
        raise NotImplementedError("子类必须实现 run 方法")

    def to_openai_tool(self) -> dict:
        """转成 OpenAI function calling 格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            }
        }
