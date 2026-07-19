import json
from app.config import get_settings


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-chat")
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path / "content"))
    monkeypatch.setenv("MCP_SERVERS", "")
    monkeypatch.setenv("MAX_ITERATIONS", "8")
    monkeypatch.setenv("WEB_FETCH_TIMEOUT", "10")
    monkeypatch.setenv("WEB_FETCH_MAX_CHARS", "8000")
    monkeypatch.setenv(
        "MCP_TOOL_NAME_BLOCKLIST", "shell,bash,exec,run,cmd,write_file,read_file,delete"
    )
    s = get_settings()
    assert s.deepseek_api_key == "sk-test"
    assert s.deepseek_model == "deepseek-chat"
    assert s.content_dir == (tmp_path / "content").resolve()
    assert s.mcp_servers == []
    assert s.max_iterations == 8
    assert s.web_fetch_timeout == 10
    assert s.web_fetch_max_chars == 8000
    assert "shell" in s.mcp_tool_name_blocklist
    assert "delete" in s.mcp_tool_name_blocklist


def test_mcp_servers_parsed(monkeypatch, tmp_path):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path / "content"))
    monkeypatch.setenv(
        "MCP_SERVERS",
        json.dumps([{"name": "math", "transport": "stdio", "command": "python", "args": ["s.py"]}]),
    )
    s = get_settings()
    assert len(s.mcp_servers) == 1
    assert s.mcp_servers[0]["name"] == "math"