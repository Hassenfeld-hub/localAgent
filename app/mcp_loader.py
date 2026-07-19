from __future__ import annotations

import logging
from typing import Iterable

from langchain_core.tools import BaseTool

from app.config import get_settings

logger = logging.getLogger("mcp_loader")


def filter_tools_by_name(tools: Iterable[BaseTool], blocklist: set[str]) -> list[BaseTool]:
    kept: list[BaseTool] = []
    # Case-insensitive substring matching for security
    blocklist_lower = {kw.lower() for kw in blocklist}
    for t in tools:
        name_lower = t.name.lower()
        # Filter if ANY blocklist keyword appears as a substring in the tool name
        if any(kw in name_lower for kw in blocklist_lower):
            logger.warning("过滤掉危险 MCP 工具：%s（命中黑名单关键词）", t.name)
            continue
        kept.append(t)
    return kept


async def load_mcp_tools() -> list[BaseTool]:
    settings = get_settings()
    if not settings.mcp_servers:
        return []
    try:
        from langchain_mcp_adapters.client import MultiServerMCPClient
    except ImportError:
        logger.error("langchain-mcp-adapters 未安装，跳过 MCP 工具加载")
        return []

    servers: dict[str, dict] = {}
    for entry in settings.mcp_servers:
        name = entry.get("name")
        if not name:
            continue
        spec = {k: v for k, v in entry.items() if k != "name"}
        servers[name] = spec

    tools: list[BaseTool] = []
    client = MultiServerMCPClient(servers)
    for name in servers:
        try:
            server_tools = await client.get_tools(server_name=name)
            tools.extend(server_tools)
        except Exception as e:  # noqa: BLE001
            logger.error("MCP server %s 工具加载失败：%s", name, e)
            continue
    return filter_tools_by_name(tools, settings.mcp_tool_name_blocklist)