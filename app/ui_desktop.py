"""NiceGUI 桌面客户端。替换 Streamlit,同进程复用 build_agent。"""
from __future__ import annotations

import asyncio

from langchain_core.messages import HumanMessage
from nicegui import ui, app

from app.agent import build_agent_async, recursion_limit
from app.config import get_settings
from app.desktop_helpers import messages_to_langchain, render_md, summarize_tool_event, scan_content_tree, highlight_new_files
from app.desktop_theme import THEME_CSS, THEME_BG

_tray_refresh = {"fn": None}
SESSION = {"history": [], "show_tools": True, "streaming": True}


def _header() -> None:
    s = get_settings()
    with ui.element("div").classes("head"):
        ui.html('<span class="brand">本地 Agent</span>')
        ui.html(
            f'<span class="meta">content\\ · {s.deepseek_model} · MAX_ITER={s.max_iterations}</span>'
        )
        if s.deepseek_api_key:
            ui.html('<span class="status"><span class="pip"></span>READY</span>')
        else:
            ui.html('<span class="status bad"><span class="pip"></span>NO KEY</span>')


def _rail() -> None:
    with ui.element("div").classes("rail"):
        ui.html('<div class="rail-label">模型</div>')
        ui.html(f'<div class="rail-val">{_esc(get_settings().deepseek_model)}</div>')
        ui.html('<div class="rail-label">工作区</div>')
        ui.html('<div class="rail-val"><span class="k">./content</span></div>')
        ui.html('<div class="rail-label">递归上限</div>')
        ui.html(f'<div class="rail-val"><span class="k">MAX_ITER = {get_settings().max_iterations}</span></div>')
        ui.html('<div class="rail-label" style="margin-top:6px">显示</div>')

        def toggle_tools():
            SESSION["show_tools"] = not SESSION["show_tools"]
            if SESSION["show_tools"]:
                sw.classes(add="on")
            else:
                sw.classes(remove="on")
        sw = ui.element("div").classes("switch on")
        with ui.element("div").classes("toggle"):
            ui.label("工具调用步骤")
            sw.on("click", toggle_tools)

        def toggle_stream():
            SESSION["streaming"] = not SESSION["streaming"]
            if SESSION["streaming"]:
                sw2.classes(add="on")
            else:
                sw2.classes(remove="on")
        sw2 = ui.element("div").classes("switch on")
        with ui.element("div").classes("toggle"):
            ui.label("逐字流式")
            sw2.on("click", toggle_stream)

        def clear_session():
            SESSION["history"].clear()
            ui.notify("已清空会话", position="bottom_right")
        ui.button("清空会话", on_click=clear_session).classes("rail-btn")


async def _get_agent():
    if not hasattr(_get_agent, "_a"):
        _get_agent._a = await build_agent_async()  # type: ignore[attr-defined]
    return _get_agent._a  # type: ignore[attr-defined]


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _empty_card(chat_col, input_box):
    """空状态邀请卡。首次发送时由 send() 删除。chip 点击填入输入框。"""
    examples = [
        ("建", "在 content 建 notes.md,写上 DeepSeek 本地 agent"),
        ("列", "列出 content 里的所有文件"),
        ("读", "读 content 里第一个文件给我看"),
        ("抓", "抓一个公开网页存进 content"),
    ]
    with chat_col:
        card = ui.element("div").classes("empty")
        with card:
            ui.html('<div class="eyebrow"><span class="pip"></span>SANDBOX READY</div>')
            ui.html('<div class="lead">对 agent 说点什么</div>')
            ui.html('<div class="sub">它只能读写 content\\ 里的文件、抓公开网页。不碰终端,沙箱会拦下任何越界路径。</div>')
            with ui.element("div").classes("chips"):
                for pre, txt in examples:
                    def _fill(_e, t=txt):
                        input_box.value = t
                    ui.button(f"{pre}  {txt}", on_click=_fill).classes("chip")
    return card


def _chat() -> None:
    with ui.element("div").classes("chat"):
        with ui.element("div").classes("chat-head"):
            ui.html("<h1>对话</h1>")
            ui.html('<span class="meta">会话内记忆 · 重启清空</span>')
        scroll = ui.scroll_area().classes("scroll")
        with scroll:
            chat_col = ui.column().classes("w-full gap-3")
        with ui.element("div").classes("composer"):
            input_box = ui.textarea(placeholder="对 agent 说点什么…(Ctrl+Enter 发送)").props("autogrow")

            async def send():
                text = (input_box.value or "").strip()
                if not text:
                    return
                if empty_card is not None:
                    try:
                        empty_card.delete()
                    except Exception:  # noqa: BLE001
                        pass
                if not get_settings().deepseek_api_key:
                    with chat_col:
                        with ui.element("div").classes("msg agent"):
                            ui.html('<div class="who">agent</div>')
                            ui.html('<div class="bubble" style="color:var(--rust)">⚠️ 未配置 DEEPSEEK_API_KEY,请检查 .env 后重启。</div>')
                    return
                input_box.value = ""
                SESSION["history"].append({"role": "user", "content": text})
                with chat_col:
                    with ui.element("div").classes("msg user"):
                        ui.html('<div class="who">你</div>')
                        ui.html(f'<div class="bubble">{_esc(text)}</div>')
                    agent_col = ui.element("div").classes("msg agent")
                    with agent_col:
                        ui.html('<div class="who">agent</div>')
                        bubble = ui.html('<div class="bubble">▌</div>')
                await asyncio.sleep(0.05)
                scroll.scroll_to(percent=100)
                collected = ""
                # Tool step tracking - use local closure variables
                step_counter = 0
                steps_container = None
                pending_step_els: list[ui.html] = []  # track pending step elements
                try:
                    lc = messages_to_langchain(SESSION["history"])
                    agent = await _get_agent()
                    async for ev in agent.astream_events(
                        {"messages": lc}, version="v2",
                        config={"recursion_limit": recursion_limit()},
                    ):
                        kind = ev.get("event")
                        if kind == "on_chat_model_stream":
                            chunk = ev.get("data", {}).get("chunk")
                            c = getattr(chunk, "content", "") if chunk else ""
                            if c:
                                collected += c
                                if SESSION["streaming"]:
                                    bubble.set_content(f'<div class="bubble">{render_md(collected)}<span class="cur">▌</span></div>')
                        elif kind in ("on_tool_start", "on_tool_end") and not SESSION["show_tools"]:
                            continue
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
                                step_el.set_content(
                                    f'<div class="step"><span class="n">▸{step_counter - len(pending_step_els):02d}</span>'
                                    f'<div class="tname{cls}">{_esc(s["name"])} → {result_text}</div>'
                                    f'<div class="io"><span class="k">result</span>'
                                    f'<span class="v">{_esc(s["output_str"][:200])}</span></div></div>'
                                )
                    bubble.set_content(f'<div class="bubble">{render_md(collected) or "(无输出)"}</div>')
                    SESSION["history"].append({"role": "assistant", "content": collected})
                    if _tray_refresh["fn"]:
                        _tray_refresh["fn"]()
                except Exception as e:  # noqa: BLE001
                    bubble.set_content(f'<div class="bubble" style="color:var(--rust)">⚠️ 出错了:{_esc(str(e))}</div>')
                    SESSION["history"].append({"role": "assistant", "content": f"⚠️ 出错了:{e}"})
                    if _tray_refresh["fn"]:
                        _tray_refresh["fn"]()

            ui.button("发送", on_click=send).classes("send")

        ui.html('<div class="hint"><span><span class="esc">Ctrl+Enter</span> 发送</span><span>工具失败以 <span style="color:var(--rust)">Error:</span> 返回,由模型自行重试</span></div>')

        # empty-state invitation card — shown until first send
        empty_card = _empty_card(chat_col, input_box)

        async def _on_ctrl_enter(e):
            if e.args.get("ctrlKey") or e.args.get("metaKey"):
                await send()
        input_box.on("keydown", _on_ctrl_enter)


def _tray() -> None:
    with ui.element("div").classes("tray"):
        with ui.element("div").classes("tray-head"):
            ui.html('<div class="tray-title">content\\</div>')
            ui.html('<span class="guard">SANDBOX · contained</span>')
        tree_el = ui.html("").classes("tree")
        foot_el = ui.html('<div class="tray-foot"><span>0 文件</span><span class="used">0 KB / 100 MB</span></div>')
        state = {"prev": set()}

        def refresh():
            base = get_settings().content_dir
            rows = scan_content_tree(base)
            rows = highlight_new_files(rows, state["prev"])
            state["prev"] = {r["name"] for r in rows if r["type"] == "file"}
            files = [r for r in rows if r["type"] == "file"]
            html_parts = []
            for r in rows:
                indent = "&nbsp;" * (r["depth"] * 2)
                if r["type"] == "dir":
                    html_parts.append(f'<div class="d">{indent}{_esc(r["name"])}/</div>')
                else:
                    cls = "f new" if r.get("new") else "f"
                    html_parts.append(f'<div class="{cls}">{indent}{_esc(r["name"])}</div>')
            tree_el.set_content("\n".join(html_parts) or '<div class="d">（空）</div>')
            n = len(files)
            used_kb = sum((base / r["rel"]).stat().st_size for r in files if (base / r["rel"]).exists()) // 1024
            foot_el.set_content(
                f'<span>{n} 文件 · {sum(1 for r in rows if r["type"]=="dir")} 目录</span>'
                f'<span class="used">{used_kb} KB / 100 MB</span>'
            )

        ui.timer(2.0, refresh)
        refresh()
        _tray_refresh["fn"] = refresh  # 供 _chat.send 在回合结束后调用


def build_page() -> None:
    ui.add_head_html(THEME_CSS)
    with ui.element("div").classes("win"):
        _header()
        with ui.element("div").classes("body"):
            _rail()
            _chat()
            _tray()


@ui.page("/")
def main() -> None:
    build_page()


def run() -> None:
    ui.run(native=True, title="本地 Agent", port=8765, reload=False, dark=False,
           favicon=None, show=True, language="zh")


if __name__ == "__main__":
    run()