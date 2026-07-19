import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# 模块导入时加载 .env，显式指向仓库根，确保任何入口（run.py / streamlit / 测试）
# 在任意 cwd 下都能读到配置。
_REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_REPO_ROOT / ".env")


@dataclass
class Settings:
    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str
    content_dir: Path
    mcp_servers: list
    max_iterations: int
    web_fetch_timeout: int
    web_fetch_max_chars: int
    mcp_tool_name_blocklist: set


def get_settings() -> Settings:
    raw_servers = os.environ.get("MCP_SERVERS", "").strip()
    try:
        mcp_servers = json.loads(raw_servers) if raw_servers else []
    except json.JSONDecodeError:
        mcp_servers = []
    blocklist_raw = os.environ.get(
        "MCP_TOOL_NAME_BLOCKLIST", "shell,bash,exec,run,cmd,write_file,read_file,delete,subprocess"
    )
    return Settings(
        deepseek_api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
        deepseek_base_url=os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        deepseek_model=os.environ.get("DEEPSEEK_MODEL", "deepseek-chat"),
        content_dir=Path(os.environ.get("CONTENT_DIR", "./content")).resolve(),
        mcp_servers=mcp_servers,
        max_iterations=int(os.environ.get("MAX_ITERATIONS", "8")),
        web_fetch_timeout=int(os.environ.get("WEB_FETCH_TIMEOUT", "10")),
        web_fetch_max_chars=int(os.environ.get("WEB_FETCH_MAX_CHARS", "8000")),
        mcp_tool_name_blocklist={x.strip() for x in blocklist_raw.split(",") if x.strip()},
    )