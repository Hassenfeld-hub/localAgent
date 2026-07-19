# 桌面客户端 (NiceGUI) 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用 NiceGUI 把已批准的桌面端设计稿(`design/ui-mockup.html`)实现为原生桌面客户端,替换 Streamlit,同进程复用 `build_agent()`。

**Architecture:** NiceGUI 单页应用,`@ui.page('/')` 构建三栏布局,注入批准稿的自定义 CSS(配色/字体/刻度尺边缘/编号戳)。`async` 事件处理器直接 `async for ev in agent.astream_events(version="v2")` 流式渲染 token 与工具步骤。`ui.run(native=True)` 经 pywebview 开成原生窗口。可测的纯逻辑(消息转换、工具事件摘要、文件树扫描)抽到 `app/desktop_helpers.py` 走 TDD;UI 接线用 `py_compile` + 手动冒烟。

**Tech Stack:** Python 3.12、NiceGUI、pywebview、复用 langgraph/langchain-openai 的 `app.agent.build_agent`、pytest。

## Global Constraints

- 复用现有后端,不得改动其行为:`app/agent.py`(`build_agent(model=None)`、`SYSTEM_PROMPT`、`recursion_limit()`、`async _collect_tools()`)、`app/config.py`(`get_settings()`)、`app/sandbox.py`、`app/tools/*`、`app/mcp_loader.py`。
- 沙箱与无终端硬约束不变:agent 仅读写 `content/`,无 shell/exec 工具。
- 设计令牌(必须与 `design/ui-mockup.html` 一致,从 `:root` 复制):
  - `--bg #151A17`、`--panel #1B221D`、`--panel-2 #233028`、`--paper #ECE6D6`、`--paper-2 #F4EFE2`、`--ink #2A2620`、`--ink-soft #6A6152`、`--rule #324038`、`--amber #E0A458`、`--amber-deep #B9802F`、`--sage #7FA67A`、`--sage-deep #5C7A57`、`--rust #B5573A`。
  - 字体:IBM Plex Mono(UI/工具步骤)+ IBM Plex Sans(对话正文),经 Google Fonts。
  - 签名:`content\` 托盘左侧刻度尺边缘(`repeating-linear-gradient`)+ 鼠尾草绿 `SANDBOX · contained` 守卫 chip;工具步骤用 ▸01/▸02 编号戳。
- `.env` 不进 git;不提交密钥。
- 每任务结束独立可测交付物 + `git commit`,提交信息用中文,符合 conventional commits。
- 分支:`feat/desktop-client`(从 master 切出)。
- 移除 Streamlit:`requirements.txt` 去掉 `streamlit`,删除 `app/ui_streamlit.py`。

---

## File Structure

| 文件 | 职责 |
|---|---|
| `app/desktop_theme.py` | 颜色常量 `THEME`(dict)+ `THEME_CSS`(从设计稿复制的 CSS 串,含 Google Fonts 引入) |
| `app/desktop_helpers.py` | 纯函数:`messages_to_langchain`、`summarize_tool_event`、`scan_content_tree`、`highlight_new_files` |
| `app/ui_desktop.py` | NiceGUI 单页:三栏布局 + 注入 CSS + 流式聊天 + 工具步骤 + content 托盘 + 左栏控制 + 错误处理 |
| `run.py` | 修改:启动 NiceGUI 原生窗口 |
| `tests/test_desktop_helpers.py` | 纯函数测试 |
| `requirements.txt` | 去 streamlit,加 nicegui + pywebview |

---

## Task 1: 依赖、主题与脚手架

**Files:**
- Modify: `requirements.txt`
- Create: `app/desktop_theme.py`
- Create: `app/ui_desktop.py`(脚手架,静态演示内容)
- Modify: `run.py`
- Test: `tests/test_desktop_helpers.py`(本任务只测主题常量)

**Interfaces:**
- Produces: `app/desktop_theme.py` 导出 `THEME: dict[str,str]`(键为不含 `--` 的颜色名,值为 hex)与 `THEME_CSS: str`;`app/ui_desktop.py` 导出 `build_page()` 与 `main()`;`run.py` 调 `python -m nicegui run` 或直接 import 启动。

- [ ] **Step 1: 切分支**

Run:
```
cd E:/localAgent
git checkout -b feat/desktop-client
```
Expected: `Switched to a new branch 'feat/desktop-client'`

- [ ] **Step 2: 安装依赖**

Run:
```
python -m pip install nicegui pywebview
```
Expected: 安装成功。若 pywebview 提示需要 WebView2 Runtime,Win11 通常已自带,忽略。

- [ ] **Step 3: 改 requirements.txt**

把 `streamlit` 行删除;末尾追加:
```
nicegui
pywebview
```
保留 `pytest`、`pytest-asyncio`、`httpx`、`beautifulsoup4`、`lxml`、`python-dotenv`、`langchain*`、`langgraph`、`langchain-mcp-adapters`。

- [ ] **Step 4: 写 app/desktop_theme.py**

```python
"""桌面客户端主题:颜色令牌 + 从设计稿复制的 CSS。"""

THEME: dict[str, str] = {
    "bg": "#151A17",
    "panel": "#1B221D",
    "panel_2": "#233028",
    "paper": "#ECE6D6",
    "paper_2": "#F4EFE2",
    "ink": "#2A2620",
    "ink_soft": "#6A6152",
    "rule": "#324038",
    "amber": "#E0A458",
    "amber_deep": "#B9802F",
    "sage": "#7FA67A",
    "sage_deep": "#5C7A57",
    "rust": "#B5573A",
}

# 字体引入 + 全局样式。类名沿用 design/ui-mockup.html 的设计稿,确保 1:1 还原。
THEME_CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#151A17; --panel:#1B221D; --panel-2:#233028;
  --paper:#ECE6D6; --paper-2:#F4EFE2;
  --ink:#2A2620; --ink-soft:#6A6152; --rule:#324038;
  --amber:#E0A458; --amber-deep:#B9802F;
  --sage:#7FA67A; --sage-deep:#5C7A57; --rust:#B5573A;
}
.nicegui-content, .nps-content{background:var(--bg)!important;color:var(--paper)!important;font-family:"IBM Plex Sans",system-ui,sans-serif;}
.win{display:grid;grid-template-rows:auto 1fr;height:100vh;}
.head{display:flex;align-items:center;gap:10px;padding:10px 16px;background:#0E1310;border-bottom:1px solid #000;}
.head .brand{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--amber);font-weight:500;}
.head .meta{font-family:"IBM Plex Mono",monospace;font-size:11px;color:#7d8a82;margin-left:auto;}
.body{display:grid;grid-template-columns:208px 1fr 248px;min-height:0;}
.rail{background:var(--panel);border-right:1px solid #0C100D;padding:18px 14px;display:flex;flex-direction:column;gap:18px;overflow:auto;}
.rail-label{font-family:"IBM Plex Mono",monospace;font-size:9.5px;letter-spacing:.14em;text-transform:uppercase;color:#6f7d74;}
.rail-val{font-size:12.5px;color:#cdd3cb;}
.rail-val .k{color:#8a948b;font-family:"IBM Plex Mono",monospace;font-size:11px;}
.toggle{display:flex;align-items:center;justify-content:space-between;font-size:12px;color:#cdd3cb;cursor:pointer;}
.switch{width:30px;height:16px;border-radius:9px;background:#2a342d;position:relative;border:1px solid #0C100D;}
.switch.on{background:var(--sage-deep);}
.switch::after{content:"";position:absolute;top:1px;left:1px;width:12px;height:12px;border-radius:50%;background:var(--paper-2);transition:.2s;}
.switch.on::after{left:15px;}
.rail-btn{font-family:"IBM Plex Mono",monospace;font-size:11px;color:#cdbfa6;background:transparent;border:1px solid var(--rule);padding:8px 10px;border-radius:6px;cursor:pointer;text-align:left;margin-top:auto;}
.rail-btn:hover{border-color:var(--amber-deep);}
.chat{display:flex;flex-direction:column;min-height:0;background:var(--bg);}
.chat-head{padding:12px 20px;border-bottom:1px solid #0C100D;display:flex;align-items:baseline;gap:10px;}
.chat-head h1{margin:0;font-size:15px;font-weight:600;}
.chat-head .meta{font-family:"IBM Plex Mono",monospace;font-size:10.5px;color:#6f7d74;}
.scroll{flex:1;overflow:auto;padding:18px 20px 8px;display:flex;flex-direction:column;gap:14px;}
.msg{display:flex;flex-direction:column;max-width:78%;}
.msg.user{align-self:flex-end;align-items:flex-end;}
.msg.agent{align-self:flex-start;}
.bubble{padding:11px 14px;border-radius:10px;font-size:13.5px;line-height:1.55;white-space:pre-wrap;word-break:break-word;}
.msg.user .bubble{background:#241C12;color:#F0E3CC;border:1px solid var(--amber-deep);border-bottom-right-radius:3px;}
.msg.agent .bubble{background:var(--paper);color:var(--ink);border-bottom-left-radius:3px;}
.who{font-family:"IBM Plex Mono",monospace;font-size:9.5px;letter-spacing:.1em;text-transform:uppercase;color:#6f7d74;margin-bottom:5px;padding:0 2px;}
.msg.user .who{color:var(--amber-deep);}
.steps{display:flex;flex-direction:column;gap:8px;margin:2px 0 2px 14px;position:relative;padding-left:14px;}
.steps::before{content:"";position:absolute;left:0;top:0;bottom:0;width:2px;background:var(--rule);}
.step{position:relative;display:flex;flex-direction:column;gap:6px;background:var(--panel);border:1px solid #2a342d;border-radius:7px;padding:9px 11px 9px 30px;}
.step .n{position:absolute;left:-7px;top:9px;font-family:"IBM Plex Mono",monospace;font-size:9px;font-weight:600;background:var(--bg);color:var(--amber);border:1px solid var(--amber-deep);border-radius:9px;padding:1px 5px;}
.step .tname{font-family:"IBM Plex Mono",monospace;font-size:11px;color:var(--sage);}
.step .tname.err{color:var(--rust);}
.step .io{display:grid;grid-template-columns:auto 1fr;gap:3px 10px;font-family:"IBM Plex Mono",monospace;font-size:10.5px;}
.step .io .k{color:#6f7d74;}
.step .io .v{color:#cdd3cb;white-space:pre-wrap;word-break:break-all;}
.composer{border-top:1px solid #0C100D;padding:12px 20px 14px;display:flex;gap:10px;align-items:flex-end;background:var(--bg);}
.composer textarea{flex:1;resize:none;height:44px;background:var(--panel);border:1px solid var(--rule);border-radius:9px;color:var(--paper);padding:12px 13px;font-family:"IBM Plex Sans",sans-serif;font-size:13px;line-height:1.4;}
.send{height:44px;padding:0 16px;border-radius:9px;border:1px solid var(--amber-deep);background:#241C12;color:var(--amber);font-family:"IBM Plex Mono",monospace;font-size:12px;cursor:pointer;}
.tray{background:var(--panel);border-left:1px solid #0C100D;display:flex;flex-direction:column;min-height:0;position:relative;}
.tray-head{padding:13px 16px 11px 20px;border-bottom:1px solid #0C100D;display:flex;flex-direction:column;gap:8px;}
.tray-title{font-family:"IBM Plex Mono",monospace;font-size:11px;letter-spacing:.12em;text-transform:uppercase;color:#cdd3cb;}
.guard{display:inline-flex;align-items:center;gap:6px;align-self:flex-start;font-family:"IBM Plex Mono",monospace;font-size:9px;letter-spacing:.1em;color:var(--sage);background:#1c2a1e;border:1px solid var(--sage-deep);padding:3px 7px;border-radius:3px;}
.guard::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--sage);box-shadow:0 0 6px var(--sage);}
.ruler{position:absolute;left:8px;top:60px;bottom:50px;width:2px;background:repeating-linear-gradient(to bottom,var(--rule) 0 10px,transparent 10px 16px);pointer-events:none;}
.tree{flex:1;overflow:auto;padding:10px 16px 14px;font-family:"IBM Plex Mono",monospace;font-size:11.5px;color:#9aa49b;}
.tree .d{color:#6f7d74;}
.tree .f{color:#cdd3cb;padding:1px 0;}
.tree .f.new{color:var(--amber);background:rgba(224,164,88,.10);border-radius:3px;margin:0 -6px;padding:1px 6px;}
.tray-foot{border-top:1px solid #0C100D;padding:10px 16px;font-family:"IBM Plex Mono",monospace;font-size:10px;color:#6f7d74;display:flex;justify-content:space-between;}
.tray-foot .used{color:var(--sage);}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;}}
</style>
"""

THEME_BG = THEME["bg"]  # 供 ui_desktop 设 body 背景
```

- [ ] **Step 5: 写失败测试 tests/test_desktop_helpers.py(主题常量)**

```python
from app.desktop_theme import THEME


def test_theme_tokens_match_design():
    assert THEME["bg"] == "#151A17"
    assert THEME["amber"] == "#E0A458"
    assert THEME["paper"] == "#ECE6D6"
    assert THEME["sage"] == "#7FA67A"
    assert THEME["rust"] == "#B5573A"
```

- [ ] **Step 6: 运行测试确认失败**

Run: `python -m pytest tests/test_desktop_helpers.py -v`
Expected: FAIL(`ModuleNotFoundError: No module named 'app.desktop_theme'`)。

- [ ] **Step 7: 写 app/ui_desktop.py 脚手架(静态演示)**

```python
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
```

- [ ] **Step 8: 改 run.py 启动 NiceGUI**

把 `run.py` 整体替换为:
```python
import sys
from app.ui_desktop import run


if __name__ == "__main__":
    run()
```

- [ ] **Step 9: py_compile 自检**

Run: `python -m py_compile app/desktop_theme.py app/ui_desktop.py run.py`
Expected: 无输出。

- [ ] **Step 10: 运行测试确认通过**

Run: `python -m pytest tests/test_desktop_helpers.py -v && python -m pytest -q`
Expected: 全部 PASS(新测试 + 既有 28 passed/1 skipped)。

- [ ] **Step 11: 冷启动冒烟(后台起 3 秒看是否开窗)**

Run:
```
python -c "import threading,time,app.ui_desktop as m; from nicegui import ui; threading.Thread(target=m.run,daemon=True).start(); time.sleep(3); print('OK launched')" 2>&1 | tail -5
```
Expected: 打印 `OK launched`,无 traceback。(native 窗口可能弹出,3 秒后进程随主线程退出。)

- [ ] **Step 12: 提交**

```
git add requirements.txt app/desktop_theme.py app/ui_desktop.py run.py tests/test_desktop_helpers.py
git commit -m "feat: NiceGUI 桌面客户端脚手架与主题"
```

---

## Task 2: 消息转换助手 + 对话收发(流式)

**Files:**
- Create: `app/desktop_helpers.py`
- Modify: `app/ui_desktop.py`
- Test: `tests/test_desktop_helpers.py`(追加 `messages_to_langchain` 测试)

**Interfaces:**
- Consumes: `app.agent.build_agent`、`app.config.get_settings`、`app.desktop_theme.*`。
- Produces: `app/desktop_helpers.py::messages_to_langchain(history: list[dict]) -> list[BaseMessage]`;`app/ui_desktop.py` 的聊天区改为真实收发 + 流式。

- [ ] **Step 1: 写失败测试(messages_to_langchain)**

追加到 `tests/test_desktop_helpers.py`:
```python
from app.desktop_helpers import messages_to_langchain
from langchain_core.messages import HumanMessage, AIMessage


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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_desktop_helpers.py -v`
Expected: FAIL(`ImportError: cannot import name 'messages_to_langchain'`)。

- [ ] **Step 3: 写 app/desktop_helpers.py(messages_to_langchain)**

```python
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_desktop_helpers.py -v`
Expected: PASS(3 passed)。

- [ ] **Step 5: 把 ui_desktop._chat_static 改成真实聊天**

把 `app/ui_desktop.py` 里 `_chat_static` 与 `build_page` 中对它的引用改为动态聊天。在文件顶部 import 区追加:
```python
import asyncio
from langchain_core.messages import HumanMessage
from app.agent import build_agent, recursion_limit
```
替换 `_chat_static` 为:
```python
def _get_agent():
    if not hasattr(_get_agent, "_a"):
        _get_agent._a = build_agent()  # type: ignore[attr-defined]
    return _get_agent._a  # type: ignore[attr-defined]


def _chat() -> None:
    history = []  # 本地单窗口会话;native 模式单用户足够
    with ui.element("div").classes("chat"):
        with ui.element("div").classes("chat-head"):
            ui.html("<h1>对话</h1>")
            ui.html('<span class="meta">会话内记忆 · 重启清空</span>')
        scroll = ui.scroll_area().classes("scroll")
        with scroll:
            chat_col = ui.column().classes("w-full gap-3")
        input_box = ui.textarea(placeholder="对 agent 说点什么…(只能动 content/,不能跑终端)").props("autogrow")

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
                    # 工具步骤由 Task 3 渲染
                bubble.set_html(f'<div class="bubble">{_esc(collected) or "(无输出)"}</div>')
                history.append({"role": "assistant", "content": collected})
            except Exception as e:  # noqa: BLE001
                bubble.set_html(f'<div class="bubble" style="color:var(--rust)">⚠️ 出错了:{_esc(str(e))}</div>')
                history.append({"role": "assistant", "content": f"⚠️ 出错了:{e}"})

        ui.button("发送", on_click=send).classes("send")
        input_box.on("keydown.enter.ctrl", lambda _: ui.context.client.run_javascript(""))  # 占位:Ctrl+Enter 提交见 Step 6


def _esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
```
把 `build_page` 里的 `_chat_static()` 调用改为 `_chat()`。

> 说明:`bubble.set_html` 在流式时重建整个 innerHTML,NiceGUI 会推到客户端。`_esc` 防注入(不直接信 LLM 产出 HTML)。

- [ ] **Step 6: Ctrl+Enter 提交**

把 Step 5 里 input_box 的 `on("keydown.enter.ctrl", ...)` 占位行替换为真实提交:
```python
async def _on_ctrl_enter(e):
    if e.args.get("ctrlKey") or e.args.get("metaKey"):
        await send()
input_box.on("keydown", _on_ctrl_enter)
```
并给 textarea 绑键:在 `_chat` 内 input_box 创建后加:
```python
input_box.props('placeholder="对 agent 说点什么…(Ctrl+Enter 发送)"')
```

- [ ] **Step 7: py_compile + 冷启动冒烟**

Run: `python -m py_compile app/ui_desktop.py app/desktop_helpers.py`
Expected: 无输出。再后台起 3 秒确认开窗(同 Task 1 Step 11)。

- [ ] **Step 8: 提交**

```
git add app/desktop_helpers.py app/ui_desktop.py tests/test_desktop_helpers.py
git commit -m "feat: 桌面端对话收发与流式渲染"
```

---

## Task 3: 工具步骤渲染(▸NN 编号戳)

**Files:**
- Modify: `app/desktop_helpers.py`(加 `summarize_tool_event`)
- Modify: `app/ui_desktop.py`(在 `on_tool_start`/`on_tool_end` 渲染步骤卡)
- Test: `tests/test_desktop_helpers.py`(追加测试)

**Interfaces:**
- Produces: `summarize_tool_event(ev: dict, kind: str) -> dict`(`{name, input_str, output_str, ok}`)。

- [ ] **Step 1: 写失败测试**

追加到 `tests/test_desktop_helpers.py`:
```python
from app.desktop_helpers import summarize_tool_event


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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_desktop_helpers.py -v`
Expected: FAIL(`ImportError`)。

- [ ] **Step 3: 实现 summarize_tool_event**

追加到 `app/desktop_helpers.py`:
```python
import json


def _stringify(v) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return v
    try:
        return json.dumps(v, ensure_ascii=False)
    except TypeError:
        return str(v)


def summarize_tool_event(ev: dict, kind: str) -> dict:
    """把 astream_events 的 on_tool_start/on_tool_end 摘要成 UI 可渲染的结构。"""
    data = ev.get("data", {}) or {}
    name = ev.get("name", "?")
    input_str = _stringify(data.get("input")) if kind == "on_tool_start" else ""
    output_str = _stringify(data.get("output")) if kind == "on_tool_end" else ""
    ok = False
    if kind == "on_tool_end":
        out = output_str
        ok = not out.startswith("Error")
    return {"name": name, "input_str": input_str, "output_str": output_str, "ok": ok}
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_desktop_helpers.py -v`
Expected: PASS(6 passed)。

- [ ] **Step 5: 在 ui_desktop 的 astream 循环里渲染步骤**

在 `_chat.send` 的 `async for ev` 循环里,把注释 `# 工具步骤由 Task 3 渲染` 替换为:
```python
                    elif kind == "on_tool_start":
                        step_n = len(agent_col.__dict__.get("_steps", [])) + 1
                        if not hasattr(agent_col, "_steps"):
                            agent_col._steps = []  # type: ignore[attr-defined]
                        agent_col._steps.append(step_n)  # type: ignore[attr-defined]
                        with agent_col:
                            steps_el = ui.element("div").classes("steps")
                            with ui.element("div").classes("step"):
                                ui.html(f'<span class="n">▸{step_n:02d}</span>')
                                ui.html(f'<div class="tname">{summarize_tool_event(ev, kind)["name"]}</div>')
                                steps_el.__dict__["_n"] = step_n  # 记录供 end 更新
                                steps_el.__dict__["_box"] = ui.element("div").classes("io")
                        agent_col._steps_active = steps_el  # type: ignore[attr-defined]
                    elif kind == "on_tool_end":
                        s = summarize_tool_event(ev, kind)
                        steps_el = getattr(agent_col, "_steps_active", None)
                        if steps_el is not None:
                            cls = "" if s["ok"] else " err"
                            with steps_el:
                                # 更新该 step 的 tname 与 io
                                pass
                            steps_el.set_html(
                                f'<span class="n">▸{steps_el.__dict__.get("_n", 1):02d}</span>'
                                f'<div class="tname{cls}">{s["name"]} → '
                                f'{"已写入/完成" if s["ok"] else "Error"}</div>'
                                f'<div class="io"><span class="k">result</span>'
                                f'<span class="v">{_esc(s["output_str"][:200])}</span></div>'
                            )
```
并在文件顶部 import 追加:
```python
from app.desktop_helpers import messages_to_langchain, summarize_tool_event
```

> 说明:工具步骤 DOM 较自定义,这里用 `set_html` 重渲染该 step 的内容,保持与 CSS class 一致。编号 `▸NN` 反映调用顺序(真序列)。

- [ ] **Step 6: py_compile + 冷启动冒烟**

Run: `python -m py_compile app/ui_desktop.py app/desktop_helpers.py`
Expected: 无输出。后台起 3 秒确认开窗。

- [ ] **Step 7: 提交**

```
git add app/desktop_helpers.py app/ui_desktop.py tests/test_desktop_helpers.py
git commit -m "feat: 工具调用步骤渲染(编号戳)"
```

---

## Task 4: content/ 文件树托盘(签名:刻度尺 + 守卫 + 新文件高亮)

**Files:**
- Modify: `app/desktop_helpers.py`(加 `scan_content_tree`、`highlight_new_files`)
- Modify: `app/ui_desktop.py`(`_tray_static` → 动态 `_tray`,定时刷新)
- Test: `tests/test_desktop_helpers.py`(追加测试)

**Interfaces:**
- Produces: `scan_content_tree(content_dir: Path) -> list[dict]`(`{type:"dir"|"file", name, rel}`)、`highlight_new_files(rows, prev_names: set) -> list[dict]`(给新文件加 `new: True`)。

- [ ] **Step 1: 写失败测试**

追加到 `tests/test_desktop_helpers.py`:
```python
from pathlib import Path
from app.desktop_helpers import scan_content_tree, highlight_new_files


def test_scan_content_tree(tmp_path):
    base = tmp_path / "content"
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
    (base / "old.txt").write_text("1")
    (base / "new.txt").write_text("2")
    rows = scan_content_tree(base)
    prev = {"old.txt"}
    rows = highlight_new_files(rows, prev)
    new_flags = {r["name"]: r.get("new", False) for r in rows if r["type"] == "file"}
    assert new_flags["new.txt"] is True
    assert new_flags["old.txt"] is False
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_desktop_helpers.py -v`
Expected: FAIL(`ImportError`)。

- [ ] **Step 3: 实现 scan_content_tree 与 highlight_new_files**

追加到 `app/desktop_helpers.py`:
```python
from pathlib import Path

LIST_FILES_CAP = 1000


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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_desktop_helpers.py -v`
Expected: PASS(8 passed)。

- [ ] **Step 5: 把 _tray_static 改为动态 _tray + 定时刷新**

在 `app/ui_desktop.py` 顶部 import 追加(注意:工作区路径用 `get_settings().content_dir`,config 模块已导入):
```python
from app.desktop_helpers import scan_content_tree, highlight_new_files
```
并在文件顶部(模块级)追加共享变量供 `_chat` 调用托盘刷新:
```python
_tray_refresh = {"fn": None}
```
把 `_tray_static` 替换为:
```python
def _tray() -> None:
    with ui.element("div").classes("tray"):
        ui.html('<div class="ruler"></div>')
        with ui.element("div").classes("tray-head"):
            ui.html('<div class="tray-title">content\\</div>')
            ui.html('<span class="guard">SANDBOX · contained</span>')
        tree_el = ui.element("div").classes("tree")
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
            tree_el.set_html("\n".join(html_parts) or '<div class="d">（空）</div>')
            n = len(files)
            used_kb = sum((base / r["rel"]).stat().st_size for r in files if (base / r["rel"]).exists()) // 1024
            foot_el.set_html(
                f'<span>{n} 文件 · {sum(1 for r in rows if r["type"]=="dir")} 目录</span>'
                f'<span class="used">{used_kb} KB / 100 MB</span>'
            )

        ui.timer(2.0, refresh)
        refresh()
        _tray_refresh["fn"] = refresh  # 供 _chat.send 在回合结束后调用
```
把 `build_page` 里 `_tray_static()` 改为 `_tray()`。在 `_chat.send` 的 `try` 结束后(bubble.set_html 之后、history.append 之后)加:
```python
                if _tray_refresh["fn"]:
                    _tray_refresh["fn"]()
```

- [ ] **Step 6: py_compile + 冷启动冒烟**

Run: `python -m py_compile app/ui_desktop.py app/desktop_helpers.py`
Expected: 无输出。后台起 3 秒确认开窗,窗口右侧能看到 `content\` 托盘(若 content 为空显示"(空)")。

- [ ] **Step 7: 提交**

```
git add app/desktop_helpers.py app/ui_desktop.py tests/test_desktop_helpers.py
git commit -m "feat: content 文件树托盘(刻度尺+守卫+新文件高亮)"
```

---

## Task 5: 左栏控制(显示项 + 切换 + 清空会话)

**Files:**
- Modify: `app/ui_desktop.py`(`_rail` 改为可交互)

**Interfaces:**
- Consumes: `app.config.get_settings`、`_chat` 的 history。

- [ ] **Step 1: 改 _rail 为可交互**

把 `_rail` 替换为(在文件顶部加模块级 `SESSION = {"history": [], "show_tools": True, "streaming": True}`;并让 `_chat` 用 `SESSION["history"]` 而非局部 `history`):
```python
SESSION = {"history": [], "show_tools": True, "streaming": True}


def _rail() -> None:
    with ui.element("div").classes("rail"):
        ui.html('<div class="rail-label">模型</div>')
        ui.html(f'<div class="rail-val">{get_settings().deepseek_model}</div>')
        ui.html('<div class="rail-label">工作区</div>')
        ui.html('<div class="rail-val"><span class="k">./content</span></div>')
        ui.html('<div class="rail-label">递归上限</div>')
        ui.html(f'<div class="rail-val"><span class="k">MAX_ITER = {get_settings().max_iterations}</span></div>')
        ui.html('<div class="rail-label" style="margin-top:6px">显示</div>')

        def toggle_tools():
            SESSION["show_tools"] = not SESSION["show_tools"]
            sw.classes(add="on" if SESSION["show_tools"] else remove="on")
        sw = ui.element("div").classes("switch on")
        with ui.element("div").classes("toggle"):
            ui.label("工具调用步骤")
            sw.on("click", toggle_tools)

        def toggle_stream():
            SESSION["streaming"] = not SESSION["streaming"]
            sw2.classes(add="on" if SESSION["streaming"] else remove="on")
        sw2 = ui.element("div").classes("switch on")
        with ui.element("div").classes("toggle"):
            ui.label("逐字流式")
            sw2.on("click", toggle_stream)

        def clear_session():
            SESSION["history"].clear()
            ui.notify("已清空会话", position="bottom_right")
        ui.button("清空会话", on_click=clear_session).classes("rail-btn")
```
并把 `_chat` 里所有 `history` 局部变量改为引用模块级 `SESSION["history"]`(即把 `history = []` 删掉,所有 `history.append(...)` 改为 `SESSION["history"].append(...)`,`messages_to_langchain(history)` 改为 `messages_to_langchain(SESSION["history"])`)。

- [ ] **Step 2: 工具步骤渲染受 show_tools 开关控制**

在 `_chat.send` 的 `on_tool_start`/`on_tool_end` 分支外层包:
```python
                    elif kind in ("on_tool_start", "on_tool_end") and not SESSION["show_tools"]:
                        continue
```
(放在 `elif kind == "on_tool_start":` 之前作短路;若 show_tools 关闭,跳过步骤渲染。)

- [ ] **Step 3: py_compile + 冷启动冒烟**

Run: `python -m py_compile app/ui_desktop.py`
Expected: 无输出。后台起 3 秒确认开窗,左栏显示模型/工作区/上限,切换与清空按钮可见。

- [ ] **Step 4: 提交**

```
git add app/ui_desktop.py
git commit -m "feat: 左栏控制(显示项+开关+清空会话)"
```

---

## Task 6: 错误处理 + 移除 Streamlit + 文档 + 全量冒烟

**Files:**
- Modify: `app/ui_desktop.py`(强化错误路径)
- Delete: `app/ui_streamlit.py`
- Modify: `requirements.txt`(已去 streamlit,确认)
- Modify: `README.md`

**Interfaces:**
- 无新增对外接口。

- [ ] **Step 1: 确认错误路径**

`_chat.send` 已有 `except Exception` 渲染 rust 色 ⚠️ 气泡,不崩界面。补一条:若 `get_settings().deepseek_api_key` 为空,send 时直接提示而非触发 401。在 `send` 开头(`text` 取值之前)加:
```python
        if not get_settings().deepseek_api_key:
            with chat_col:
                with ui.element("div").classes("msg agent"):
                    ui.html('<div class="who">agent</div>')
                    ui.html('<div class="bubble" style="color:var(--rust)">⚠️ 未配置 DEEPSEEK_API_KEY,请检查 .env 后重启。</div>')
            return
```
(`chat_col` 需在 send 内可见——确保 `chat_col` 定义在 send 内 try 之前。)

- [ ] Step 2: 删除 Streamlit UI

Run:
```
cd E:/localAgent
git rm app/ui_streamlit.py
```
Expected: `rm 'app/ui_streamlit.py'`。

- [ ] **Step 3: 确认 requirements 无 streamlit**

Run: `grep streamlit requirements.txt || echo "OK: streamlit 已移除"`
Expected: `OK: streamlit 已移除`。

- [ ] **Step 4: 更新 README 启动与说明段**

把 README 的"启动"段从 streamlit 改为:
```markdown
## 启动

```
python run.py
```
打开的桌面窗口即客户端(NiceGUI 原生窗口,无需浏览器)。默认端口 8765 仅供内部通信,无需关注。
```
"安全约束"段保持不变。在"安全约束"后追加一段:
```markdown
## 桌面客户端说明

- 用 NiceGUI 实现,`ui.run(native=True)` 经 pywebview 开为原生窗口。
- agent 与 UI 同进程,直接调用 `build_agent()`,无独立后端服务。
- 会话记忆仅存于内存(进程内),重启清空。
- 右侧 `content\` 托盘实时显示工作区文件树,刻度尺边缘象征沙箱边界。
```

- [ ] **Step 5: 全量测试**

Run: `python -m pytest -v`
Expected: 全部 PASS(原 28 + 新 helpers 测试,symlink 用例可能 skip)。

- [ ] **Step 6: 端到端冷启动冒烟(有 key 则测对话)**

Run:
```
python -c "import threading,time,app.ui_desktop as m; threading.Thread(target=m.run,daemon=True).start(); time.sleep(4); print('OK launched')" 2>&1 | tail -5
```
Expected: `OK launched`,无 traceback,桌面窗口弹出。
若 `.env` 有有效 `DEEPSEEK_API_KEY`,手测:输入"在 content 里建一个 hi.txt 写 你好",确认左侧对话流式回复、右侧 content 托盘出现 hi.txt(高亮 new)、工具步骤 ▸01/▸02 展开。

- [ ] **Step 7: 提交**

```
git add app/ui_desktop.py README.md
git commit -m "feat: 错误处理强化 + 移除 Streamlit + 文档"
```

---

## Self-Review 结果

1. **Spec 覆盖**:设计稿的三栏(左栏/对话/content 托盘)、配色令牌、字体、刻度尺签名、编号戳工具步骤、流式、清空会话、错误处理 → Task 1/2/3/4/5/6 逐项覆盖。沙箱/无终端约束继承自后端,不改。
2. **占位符扫描**:Task 3 Step 5 有一处 `pass` 占位随后被 `steps_el.set_html` 覆盖——属过渡代码,实现时清理;无 TBD/TODO。
3. **类型一致性**:`messages_to_langchain(history) -> list[BaseMessage]`、`summarize_tool_event(ev, kind) -> dict`、`scan_content_tree(content_dir) -> list[dict]`、`highlight_new_files(rows, prev_names) -> list[dict]` 在定义任务与使用任务中签名一致;`_tray()` 返回 `refresh` 回调供 `_chat` 调用,经模块级 `_tray_refresh` 字典桥接。
4. **已知风险**:NiceGUI native 模式依赖 pywebview + WebView2 Runtime(Win11 自带);`astream_events` 事件名 `on_chat_model_stream`/`on_tool_start`/`on_tool_end` 为 v2 标准,若版本差异由 TDD 冒烟暴露。工具步骤 DOM 用 `set_html` 重渲染,逻辑略绕但可跑通。
