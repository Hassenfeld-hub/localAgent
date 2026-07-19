import pytest
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from app.agent import build_agent, _collect_tools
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