"""NiceGUI 桌面客户端。替换 Streamlit,同进程复用 build_agent。"""
from __future__ import annotations

from nicegui import ui, app

from app.config import get_settings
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


def _chat_static() -> None:
    with ui.element("div").classes("chat"):
        with ui.element("div").classes("chat-head"):
            ui.html("<h1>对话</h1>")
            ui.html('<span class="meta">会话内记忆 · 重启清空</span>')
        with ui.element("div").classes("scroll"):
            with ui.element("div").classes("msg user"):
                ui.html('<div class="who">你</div>')
                ui.html('<div class="bubble">（脚手架）这里会显示你的消息。</div>')
            with ui.element("div").classes("msg agent"):
                ui.html('<div class="who">agent</div>')
                ui.html('<div class="bubble">（脚手架）agent 流式回复会在这里逐字出现。</div>')
        with ui.element("div").classes("composer"):
            ui.textarea(placeholder="对 agent 说点什么…").props("autogrow")
            ui.button("发送").classes("send")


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
            _chat_static()
            _tray_static()


@ui.page("/")
def main() -> None:
    build_page()


def run() -> None:
    ui.run(native=True, title="本地 Agent", port=8765, reload=False, dark=False,
           favicon=None, show=True, language="zh")


if __name__ == "__main__":
    run()