"""NiceGUI 桌面客户端。替换 Streamlit,同进程复用 build_agent。"""
from __future__ import annotations

import asyncio

from langchain_core.messages import HumanMessage
from nicegui import ui, app

from app.agent import build_agent, recursion_limit
from app.config import get_settings
from app.desktop_helpers import messages_to_langchain, summarize_tool_event
from app.desktop_theme import THEME_CSS, THEME_BG


def _header() -> None:
    with ui.element("div").classes("head"):
        ui.html('<span class="brand">本地 Agent</span>')
        s = get_settings()
        ui.html(
            f'<span class="meta">content\\ · {s.deepseek_model} · MAX_ITER={s.max_iterations}</span>'
        )


def _rail() -> None:
    with ui.element("div").classes("rail"):
        ui.html('<div class="rail-label">模型</div>')
        ui.html(f'<div class="rail-val">{get_settings().deepseek_model}</div>')
        ui.html('<div class="rail-label">工作区</div>')
        ui.html('<div class="rail-val"><span class="k">./content</span></div>')
        ui.html('<div class="rail-label">递归上限</div>')
        ui.html(f'<div class="rail-val"><span class="k">MAX_ITER = {get_settings().max_iterations}</span></div>')
        ui.button("清空会话", on_click=lambda: None).classes("rail-btn")


def _get_agent():
    if not hasattr(_get_agent, "_a"):
        _get_agent._a = build_agent()  # type: ignore[attr-defined]
    return _get_agent._a  # type: ignore[attr-defined]


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _chat() -> None:
    history = []  # 本地单窗口会话;native 模式单用户足够
    with ui.element("div").classes("chat"):
        with ui.element("div").classes("chat-head"):
            ui.html("<h1>对话</h1>")
            ui.html('<span class="meta">会话内记忆 · 重启清空</span>')
        scroll = ui.scroll_area().classes("scroll")
        with scroll:
            chat_col = ui.column().classes("w-full gap-3")
        input_box = ui.textarea(placeholder="对 agent 说点什么…(Ctrl+Enter 发送)").props("autogrow")

        async def send():
            text = (input_box.value or "").strip()
            if not text:
                return
            input_box.value = ""
            history.append({"role": "user", "content": text})
            with chat_col:
                with ui.element("div").classes("msg user"):
                    ui.html('<div class="who">你</div>')
                    ui.html(f'<div class="bubble">{_esc(text)}</div>')
                agent_col = ui.element("div").classes("msg agent")
                with agent_col:
                    ui.html('<div class="who">agent</div>')
                    bubble = ui.html('<div class="bubble">▌</div>')
            await scroll.scroll_to_bottom()
            collected = ""
            # Tool step tracking - use local closure variables
            step_counter = 0
            steps_container = None
            pending_step_els: list[ui.html] = []  # track pending step elements
            try:
                lc = messages_to_langchain(history)
                async for ev in _get_agent().astream_events(
                    {"messages": lc}, version="v2",
                    config={"recursion_limit": recursion_limit()},
                ):
                    kind = ev.get("event")
                    if kind == "on_chat_model_stream":
                        chunk = ev.get("data", {}).get("chunk")
                        c = getattr(chunk, "content", "") if chunk else ""
                        if c:
                            collected += c
                            bubble.set_html(f'<div class="bubble">{_esc(collected)}▌</div>')
                    elif kind == "on_tool_start":
                        step_counter += 1
                        s = summarize_tool_event(ev, kind)
                        # Create steps container once
                        if steps_container is None:
                            with agent_col:
                                steps_container = ui.element("div").classes("steps")
                        # Create step element and store reference
                        with steps_container:
                            step_el = ui.html(
                                f'<div class="step"><span class="n">▸{step_counter:02d}</span>'
                                f'<div class="tname">{_esc(s["name"])}</div></div>'
                            )
                        pending_step_els.append(step_el)
                    elif kind == "on_tool_end":
                        s = summarize_tool_event(ev, kind)
                        # Find matching pending step (use last one - tools run sequentially)
                        if pending_step_els:
                            step_el = pending_step_els.pop(0)  # FIFO for sequential tools
                            cls = "" if s["ok"] else " err"
                            result_text = "已写入/完成" if s["ok"] else "Error"
                            step_el.set_html(
                                f'<div class="step"><span class="n">▸{step_counter - len(pending_step_els):02d}</span>'
                                f'<div class="tname{cls}">{_esc(s["name"])} → {result_text}</div>'
                                f'<div class="io"><span class="k">result</span>'
                                f'<span class="v">{_esc(s["output_str"][:200])}</span></div></div>'
                            )
                bubble.set_html(f'<div class="bubble">{_esc(collected) or "(无输出)"}</div>')
                history.append({"role": "assistant", "content": collected})
            except Exception as e:  # noqa: BLE001
                bubble.set_html(f'<div class="bubble" style="color:var(--rust)">⚠️ 出错了:{_esc(str(e))}</div>')
                history.append({"role": "assistant", "content": f"⚠️ 出错了:{e}"})

        ui.button("发送", on_click=send).classes("send")

        async def _on_ctrl_enter(e):
            if e.args.get("ctrlKey") or e.args.get("metaKey"):
                await send()
        input_box.on("keydown", _on_ctrl_enter)


def _tray_static() -> None:
    with ui.element("div").classes("tray"):
        ui.html('<div class="ruler"></div>')
        with ui.element("div").classes("tray-head"):
            ui.html('<div class="tray-title">content\\</div>')
            ui.html('<span class="guard">SANDBOX · contained</span>')
        with ui.element("div").classes("tree"):
            ui.html('<div class="d">（空）</div>')
        with ui.element("div").classes("tray-foot"):
            ui.html("<span>0 文件</span>")
            ui.html('<span class="used">0 KB / 100 MB</span>')


def build_page() -> None:
    ui.add_head_html(THEME_CSS)
    with ui.element("div").classes("win"):
        _header()
        with ui.element("div").classes("body"):
            _rail()
            _chat()
            _tray_static()


@ui.page("/")
def main() -> None:
    build_page()


def run() -> None:
    ui.run(native=True, title="本地 Agent", port=8765, reload=False, dark=False,
           favicon=None, show=True, language="zh")


if __name__ == "__main__":
    run()