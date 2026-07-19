"""桌面客户端纯函数助手:消息转换、工具事件摘要、文件树扫描。"""
from __future__ import annotations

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