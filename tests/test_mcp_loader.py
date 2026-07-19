import pytest
from langchain_core.tools import StructuredTool

from app.mcp_loader import filter_tools_by_name


def _make_tool(name: str) -> StructuredTool:
    return StructuredTool.from_function(lambda: name, name=name, description=f"tool {name}")


class FakeMCPClient:
    """Fake MCP client for testing per-server failure handling."""

    def __init__(self, servers):
        self.servers = servers

    async def get_tools(self, server_name=None):
        """Simulate per-server tool loading: one fails, one succeeds."""
        if server_name == "failing_server":
            raise RuntimeError(f"Connection failed for {server_name}")
        if server_name == "working_server":
            return [_make_tool("tool_a"), _make_tool("tool_b")]
        return []


def test_filter_removes_blocklisted():
    tools = [_make_tool("read_file"), _make_tool("shell"), _make_tool("safe_tool")]
    kept = filter_tools_by_name(tools, {"shell", "read_file", "exec"})
    names = [t.name for t in kept]
    assert names == ["safe_tool"]


def test_filter_substring_match():
    """Test that substring matching filters tools containing blocklisted keywords."""
    tools = [_make_tool("execute_code"), _make_tool("safe_tool")]
    kept = filter_tools_by_name(tools, {"exec"})
    names = [t.name for t in kept]
    assert names == ["safe_tool"]


def test_filter_case_insensitive():
    """Test that filtering is case-insensitive."""
    tools = [_make_tool("SHELL_runner"), _make_tool("safe_tool")]
    kept = filter_tools_by_name(tools, {"shell"})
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


@pytest.mark.asyncio
async def test_load_mcp_tools_partial_server_failure(monkeypatch, content_dir):
    """Test that a failed server doesn't prevent loading tools from other servers."""
    # Configure two servers: one will fail, one will succeed
    monkeypatch.setenv("MCP_SERVERS", '[{"name":"failing_server","url":"http://fail"},{"name":"working_server","url":"http://work"}]')
    monkeypatch.setenv("MCP_TOOL_NAME_BLOCKLIST", "[]")

    # Mock MultiServerMCPClient to use our fake client
    import sys
    import types

    fake_module = types.ModuleType("langchain_mcp_adapters.client")
    fake_module.MultiServerMCPClient = FakeMCPClient
    sys.modules["langchain_mcp_adapters.client"] = fake_module

    # Clear the import cache to pick up the mock
    if "app.mcp_loader" in sys.modules:
        del sys.modules["app.mcp_loader"]

    from app.mcp_loader import load_mcp_tools

    tools = await load_mcp_tools()

    # Should have tools from the working server, not empty
    assert len(tools) == 2
    assert tools[0].name == "tool_a"
    assert tools[1].name == "tool_b"