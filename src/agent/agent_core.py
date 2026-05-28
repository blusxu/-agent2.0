"""
AI核心模块 —— 对话管理、工具调用、DeepSeek API 交互

这是整个应用的"大脑"：
  - 接收用户消息
  - 自动判断需要用哪些工具
  - 调用工具获取结果
  - 生成最终的中文回复

使用方式：
  init_agent(api_key)    → 初始化，启动时调一次
  chat(message, history) → 对话，用户每次发言调一次
"""

import json
from openai import OpenAI
from agent.tool_registry import get_tools_for_openai, get_tool_by_name

# ============================================================
# 全局状态
# ============================================================
_client = None          # OpenAI 客户端实例
_model = "deepseek-chat"
_max_tool_rounds = 10   # 最多连续调用工具10轮，防止无限循环

# ============================================================
# 系统提示词 —— 定义AI的角色和行为
# ============================================================
_SYSTEM_PROMPT = """你是社区AI文档管家，帮助社区工作者管理居民信息。

你能做的事情：
- 搜索居民（按姓名、标签、小区等条件）
- 查看居民详细信息
- 新增居民（至少需要姓名）
- 修改居民信息
- 删除居民（删除前必须向用户确认）
- 浏览和读取本地文件
- 导出数据到文件
- 导入文档中的居民数据（支持 xlsx、docx、pdf）

注意事项：
- 用简洁易懂的中文回复，社区工作者能看懂
- 居民列表用清晰的格式展示
- 删除操作前务必向用户确认，说明后果不可撤销
- 不确定的信息如实告诉用户，不要编造
- 操作完成后简单总结做了什么"""


# ============================================================
# 公开接口
# ============================================================

def init_agent(api_key: str) -> bool:
    """
    初始化AI引擎，验证API Key是否可用。

    成功返回 True，失败返回 False。
    失败原因可能是：网络不通、Key无效、DeepSeek服务异常。
    """
    global _client

    if not api_key or not api_key.strip():
        return False

    try:
        _client = OpenAI(
            api_key=api_key.strip(),
            base_url="https://api.deepseek.com",
        )
        # 发一条最短的消息，验证Key和网络是否正常
        _client.chat.completions.create(
            model=_model,
            messages=[{"role": "user", "content": "你好"}],
            max_tokens=10,
        )
        return True
    except Exception:
        _client = None
        return False


def chat(user_message: str, history: list[dict] = None) -> str:
    """
    与AI对话。

    参数：
      user_message - 用户说的话
      history - 历史消息列表，格式：[{"role": "user/assistant", "content": "..."}]

    返回 AI 的文字回复。
    如果AI未初始化，返回提示信息。
    如果网络出错，返回友好的错误提示。
    """
    if _client is None:
        return "AI引擎未初始化，请先在设置中填写API Key。"

    if not user_message or not user_message.strip():
        return "请说点什么吧。"

    if history is None:
        history = []

    # 组装完整消息列表
    messages = [{"role": "system", "content": _SYSTEM_PROMPT}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_message})

    tools = get_tools_for_openai()

    # 工具调用循环：AI可能连续调用多个工具
    for _ in range(_max_tool_rounds):
        try:
            response = _client.chat.completions.create(
                model=_model,
                messages=messages,
                tools=tools,
            )
        except Exception:
            return "网络连接失败，请检查网络或API Key是否正确。"

        msg = response.choices[0].message

        # 如果AI要调用工具
        if msg.tool_calls:
            # 把AI的工具调用请求加入对话
            messages.append(msg.model_dump())

            for tool_call in msg.tool_calls:
                tool_name = tool_call.function.name
                tool = get_tool_by_name(tool_name)

                if tool is None:
                    result = f"工具「{tool_name}」未找到。"
                else:
                    try:
                        args = json.loads(tool_call.function.arguments)
                    except json.JSONDecodeError:
                        args = {}
                    try:
                        result = tool.run(**args)
                    except Exception as e:
                        result = f"工具执行出错：{e}"

                # 把工具执行结果加入对话
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })
        else:
            # AI给出了最终文字回复
            return msg.content or ""

    # 超过最大工具调用轮数
    return "抱歉，操作步骤有点多，请换个更简单的方式提问。"
