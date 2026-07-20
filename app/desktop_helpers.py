"""桌面客户端纯函数助手:消息转换、工具事件摘要、文件树扫描、markdown 渲染。"""
from __future__ import annotations

import json
from pathlib import Path

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage
from markdown_it import MarkdownIt

LIST_FILES_CAP = 1000

# 单例渲染器:commonmark 规范 + html=False。
# html=False 会把输入里的原始 HTML 转义(如 <script> → &lt;script&gt;),
# 防止模型输出注入任意 HTML/script(XSS)。仅渲染 markdown 语法。
_MD = MarkdownIt("commonmark", {"html": False, "breaks": True, "linkify": False})


def render_md(text: str) -> str:
    """把模型输出渲染成安全的 markdown HTML。

    - html=False:原始 HTML 被转义,不注入。
    - breaks=True:单个换行也成 <br>(贴近聊天行文习惯)。
    """
    if not text:
        return ""
    return _MD.render(text)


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


def scan_content_tree(content_dir: Path) -> list[dict]:
    """递归扫描 content 目录,返回 dir/file 行(目录在前)。cap 1000 项。"""
    base = Path(content_dir)
    rows: list[dict] = []
    if not base.exists():
        return rows
    try:
        for p in sorted(base.rglob("*"), key=lambda x: str(x).lower()):
            if len(rows) >= LIST_FILES_CAP:
                break
            rel = str(p.relative_to(base)).replace("\\", "/")
            depth = rel.count("/")
            rows.append({
                "type": "dir" if p.is_dir() else "file",
                "name": p.name,
                "rel": rel,
                "depth": depth,
            })
    except OSError:
        return rows
    # 排序:目录优先,同层按名
    rows.sort(key=lambda r: (r["depth"], r["type"] != "dir", r["name"].lower()))
    return rows


def highlight_new_files(rows: list[dict], prev_names: set) -> list[dict]:
    out = []
    for r in rows:
        r2 = dict(r)
        if r["type"] == "file" and r["name"] not in prev_names:
            r2["new"] = True
        out.append(r2)
    return out