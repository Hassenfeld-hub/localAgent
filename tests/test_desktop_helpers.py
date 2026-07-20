from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage

from app.desktop_helpers import (
    highlight_new_files,
    messages_to_langchain,
    render_md,
    scan_content_tree,
    summarize_tool_event,
)
from app.desktop_theme import THEME


def test_theme_tokens_match_design():
    assert THEME["bg"] == "#151A17"
    assert THEME["amber"] == "#E0A458"
    assert THEME["paper"] == "#ECE6D6"
    assert THEME["sage"] == "#7FA67A"
    assert THEME["rust"] == "#B5573A"


def test_messages_to_langchain_roundtrip():
    history = [
        {"role": "user", "content": "你好"},
        {"role": "assistant", "content": "你好！"},
    ]
    msgs = messages_to_langchain(history)
    assert len(msgs) == 2
    assert isinstance(msgs[0], HumanMessage) and msgs[0].content == "你好"
    assert isinstance(msgs[1], AIMessage) and msgs[1].content == "你好！"


def test_messages_to_langchain_ignores_tool_only():
    # 没有 role/内容的条目被跳过
    history = [{"role": "assistant", "content": "x"}, {"content": "y"}]
    msgs = messages_to_langchain(history)
    assert len(msgs) == 1


def test_summarize_tool_start():
    ev = {"event": "on_tool_start", "name": "read_file", "data": {"input": {"path": "a.txt"}}}
    s = summarize_tool_event(ev, "on_tool_start")
    assert s["name"] == "read_file"
    assert "a.txt" in s["input_str"]
    assert s["output_str"] == ""
    assert s["ok"] is False  # start 时未完成


def test_summarize_tool_end_ok():
    ev = {"event": "on_tool_end", "name": "create_file", "data": {"output": "已写入：notes.md"}}
    s = summarize_tool_event(ev, "on_tool_end")
    assert s["name"] == "create_file"
    assert "已写入" in s["output_str"]
    assert s["ok"] is True


def test_summarize_tool_end_error():
    ev = {"event": "on_tool_end", "name": "read_file", "data": {"output": "Error: 越界"}}
    s = summarize_tool_event(ev, "on_tool_end")
    assert s["ok"] is False


def test_scan_content_tree(tmp_path):
    base = tmp_path / "content"
    base.mkdir(parents=True, exist_ok=True)
    (base / "d").mkdir()
    (base / "d" / "a.txt").write_text("x")
    (base / "b.txt").write_text("y")
    rows = scan_content_tree(base)
    names = [r["name"] for r in rows]
    assert "d" in names
    assert "a.txt" in names
    assert "b.txt" in names
    assert all(r["type"] in ("dir", "file") for r in rows)


def test_highlight_new_files(tmp_path):
    base = tmp_path / "content"
    base.mkdir(parents=True, exist_ok=True)
    (base / "old.txt").write_text("1")
    (base / "new.txt").write_text("2")
    rows = scan_content_tree(base)
    prev = {"old.txt"}
    rows = highlight_new_files(rows, prev)
    new_flags = {r["name"]: r.get("new", False) for r in rows if r["type"] == "file"}
    assert new_flags["new.txt"] is True
    assert new_flags["old.txt"] is False


def test_render_md_escapes_raw_html():
    # html=False: 原始 HTML 必须被转义,不能注入 <script>
    out = render_md("<script>alert(1)</script>")
    assert "<script>alert" not in out
    assert "&lt;script&gt;" in out


def test_render_md_formats_markdown():
    out = render_md("**bold** `code`")
    assert "<strong>bold</strong>" in out
    assert "<code>code</code>" in out


def test_render_md_empty():
    assert render_md("") == ""
    assert render_md(None) == ""
