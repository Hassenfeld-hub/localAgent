from __future__ import annotations

import asyncio
from typing import Optional

from langchain_core.tools import BaseTool
from langgraph.prebuilt import create_react_agent

from app.config import get_settings
from app.mcp_loader import load_mcp_tools
from app.tools.file_tools import create_file, list_files, modify_file, read_file
from app.tools.web_tools import fetch_url

# LangGraph recursion_limit 计算说明:
# MAX_ITERATIONS = 最大工具调用轮数
# 每轮约 2 个图超步 (model 节点 + tools 节点), 所以 recursion_limit = max_iterations * 2
# +1 是安全缓冲, 确保最后一轮的模型总结步骤不会被截断
def recursion_limit() -> int:
    """返回 LangGraph 的递归上限, 从 MAX_ITERATIONS 计算。"""
    return get_settings().max_iterations * 2 + 1


SYSTEM_PROMPT = """你是一个本地助手。约束(必须严格遵守):
1. 你只能操作 content/ 目录内的文件;任何文件操作必须使用提供的文件工具,不得绕过。
2. 你被严禁执行任何终端/系统命令,不要尝试,也不要建议用户这么做。
3. 网页访问只能用 fetch_url,仅支持 http/https。
4. 工具失败时返回值以 "Error:" 开头,请据此判断下一步。
"""


def _native_tools() -> list[BaseTool]:
    return [list_files, read_file, create_file, modify_file, fetch_url]


async def _collect_tools() -> list[BaseTool]:
    tools = list(_native_tools())
    try:
        tools.extend(await load_mcp_tools())
    except Exception:  # noqa: BLE001
        pass
    return tools


def _make_model():
    from langchain_openai import ChatOpenAI
    s = get_settings()
    return ChatOpenAI(
        model=s.deepseek_model,
        api_key=s.deepseek_api_key,
        base_url=s.deepseek_base_url,
        streaming=True,
    )


def build_agent(model: Optional[object] = None):
    """构建 ReAct agent。model=None 时使用 DeepSeek。

    因 load_mcp_tools 是 async,这里用 asyncio.run 同步获取工具。
    Streamlit 调用时处于主线程无事件循环,asyncio.run 安全;
    若嵌入到已有事件循环的环境(如 NiceGUI),请改用 build_agent_async。
    """
    tools = asyncio.run(_collect_tools())
    if model is None:
        model = _make_model()
    return create_react_agent(model, tools=tools, prompt=SYSTEM_PROMPT)


async def build_agent_async(model: Optional[object] = None):
    """构建 ReAct agent(异步版本)。

    与 build_agent 等价,但用 await 获取 MCP 工具而非 asyncio.run,
    因此可在已有事件循环(NiceGUI 等)中安全调用。
    """
    tools = await _collect_tools()
    if model is None:
        model = _make_model()
    return create_react_agent(model, tools=tools, prompt=SYSTEM_PROMPT)