"""桌面客户端纯函数助手:消息转换、工具事件摘要、文件树扫描。"""
from __future__ import annotations

import json

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage


def messages_to_langchain(history: list[dict]) -> list[BaseMessage]:
    """把 UI 存储的 {role,content} 列表转成 LangChain messages。"""
    out: list[BaseMessage] = []
    for m in history:
        role = m.get("role")
        content = m.get("content")
        if not role or content is None:
            continue
        if role == "user":
            out.append(HumanMessage(content=content))
        elif role == "assistant":
            out.append(AIMessage(content=content))
    return out


def _stringify(v) -> str:
    """将任意值转为字符串,用于工具输入/输出显示。"""
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    try:
        return json.dumps(v, ensure_ascii=False)
    except TypeError:
        return str(v)


def summarize_tool_event(ev: dict, kind: str) -> dict:
    """把 astream_events 的 on_tool_start/on_tool_end 摘要成 UI 可渲染的结构。

    Args:
        ev: astream_events 事件字典
        kind: 事件类型 ("on_tool_start" 或 "on_tool_end")

    Returns:
        dict with keys: name, input_str, output_str, ok
    """
    data = ev.get("data", {}) or {}
    name = ev.get("name", "?")
    input_str = _stringify(data.get("input")) if kind == "on_tool_start" else ""
    output_str = _stringify(data.get("output")) if kind == "on_tool_end" else ""
    ok = False
    if kind == "on_tool_end":
        out = output_str
        ok = not out.startswith("Error")
    return {"name": name, "input_str": input_str, "output_str": output_str, "ok": ok}