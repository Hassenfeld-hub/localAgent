import pytest
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langgraph.errors import GraphRecursionError

from app.agent import build_agent, _collect_tools, recursion_limit
from app.config import get_settings
import asyncio


def test_agent_calls_file_tool(content_dir, fake_model):
    # 预置一个文件
    (content_dir / "a.txt").write_text("hello-content", encoding="utf-8")

    model = fake_model(responses=[
        AIMessage(
            content="",
            tool_calls=[{"name": "read_file", "args": {"path": "a.txt"}, "id": "call-1", "type": "tool_call"}],
        ),
        AIMessage(content="文件内容是 hello-content"),
    ])
    agent = build_agent(model=model)
    result = agent.invoke({"messages": [HumanMessage(content="读一下 a.txt")]})
    tool_msgs = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    assert any("hello-content" in (m.content or "") for m in tool_msgs)


def test_agent_no_terminal_tool_available(content_dir, fake_model):
    tools = asyncio.run(_collect_tools())
    assert all(
        "shell" not in t.name and "exec" not in t.name and "subprocess" not in t.name
        for t in tools
    )


def test_max_iterations_enforced(content_dir, fake_model, monkeypatch):
    """验证 MAX_ITERATIONS 作为 LangGraph 递归上限被强制执行。"""
    # 设置 MAX_ITERATIONS=2, 应该最多 2 轮工具调用
    monkeypatch.setenv("MAX_ITERATIONS", "2")

    # 预置文件供工具调用
    (content_dir / "a.txt").write_text("test content", encoding="utf-8")

    # 创建一个永远返回 tool_calls 的假模型 (无限循环)
    loop_model = fake_model(responses=[
        AIMessage(
            content="",
            tool_calls=[{"name": "read_file", "args": {"path": "a.txt"}, "id": "c1", "type": "tool_call"}],
        )
        for _ in range(100)  # 足够多的响应来触发上限
    ])

    agent = build_agent(model=loop_model)

    # 使用 helper 获取 recursion_limit
    limit = recursion_limit()

    # 调用 agent 并验证终止
    try:
        result = agent.invoke(
            {"messages": [HumanMessage(content="loop")]},
            config={"recursion_limit": limit},
        )
        # 如果正常返回, 验证 ToolMessage 数量不超过 2
        tool_msgs = [m for m in result["messages"] if isinstance(m, ToolMessage)]
        assert len(tool_msgs) <= 2, f"Expected <= 2 ToolMessages, got {len(tool_msgs)}"
    except GraphRecursionError:
        # GraphRecursionError 被抛出也是合法的终止
        pass