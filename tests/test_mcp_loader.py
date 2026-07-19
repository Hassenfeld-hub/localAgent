import pytest
from langchain_core.tools import StructuredTool

from app.mcp_loader import filter_tools_by_name


def _make_tool(name: str) -> StructuredTool:
    return StructuredTool.from_function(lambda: name, name=name, description=f"tool {name}")


def test_filter_removes_blocklisted():
    tools = [_make_tool("read_file"), _make_tool("shell"), _make_tool("safe_tool")]
    kept = filter_tools_by_name(tools, {"shell", "read_file", "exec"})
    names = [t.name for t in kept]
    assert names == ["safe_tool"]


def test_filter_empty_blocklist_keeps_all():
    tools = [_make_tool("shell"), _make_tool("x")]
    kept = filter_tools_by_name(tools, set())
    assert len(kept) == 2


@pytest.mark.asyncio
async def test_load_mcp_tools_empty_config_returns_empty(monkeypatch, content_dir):
    monkeypatch.setenv("MCP_SERVERS", "")
    from app.mcp_loader import load_mcp_tools
    tools = await load_mcp_tools()
    assert tools == []