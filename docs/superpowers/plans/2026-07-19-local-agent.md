# 本地 Agent 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `E:\localAgent\` 搭建一个仅能读写 `content/` 的本地 agent，具备文件/网页工具与 MCP 接入，经 DeepSeek 驱动，Streamlit 本地对话 UI。

**Architecture:** LangGraph `create_react_agent` 组装 DeepSeek（经 `langchain_openai.ChatOpenAI`）+ 原生工具 + MCP 工具；沙箱层做路径强校验；Streamlit 经 `astream_events` 流式渲染。

**Tech Stack:** Python 3.12、langchain + langgraph + langchain-openai、langchain-mcp-adapters、httpx、beautifulsoup4 + lxml、python-dotenv、streamlit、pytest。

## Global Constraints

- Python 3.12.8（`D:\Python\Python312\python.exe`）。
- 沙箱根：`./content`，所有文件操作必须经 `app/sandbox.py::resolve_in_sandbox` 校验，越界抛 `PermissionError`。
- agent **严禁**任何 shell/exec/subprocess 工具；system prompt 显式禁止终端调用。
- 网页仅 http/https 协议，禁 `file://`/`ftp://`/UNC。
- read_file 只返回文本，全项目禁用 pickle/eval/exec 处理 agent 控制的数据。
- 资源上限：`MAX_ITERATIONS=8`、单文件 5MB、content 总软上限 100MB、`list_files` ≤1000 项。
- MCP 工具不在 content 沙箱内，加载后按 `MCP_TOOL_NAME_BLOCKLIST` 过滤危险名。
- `.env` 不进 git；提交 `.env.example`。
- 每个任务结束有独立可测交付物并 `git commit`。

---

## File Structure

| 文件 | 职责 |
|---|---|
| `requirements.txt` | 依赖清单 |
| `.env.example` | 配置模板 |
| `app/__init__.py` | 包标识 |
| `app/config.py` | `Settings` dataclass + `get_settings()` 读 env |
| `app/sandbox.py` | `resolve_in_sandbox` 路径校验 |
| `app/tools/__init__.py` | 包标识 |
| `app/tools/file_tools.py` | `list_files`/`read_file`/`create_file`/`modify_file` |
| `app/tools/web_tools.py` | `fetch_url` |
| `app/mcp_loader.py` | `load_mcp_tools()`（async）、`filter_tools_by_name` |
| `app/agent.py` | `build_agent(model=None)` |
| `app/ui_streamlit.py` | Streamlit 聊天 UI |
| `run.py` | 启动 streamlit |
| `tests/conftest.py` | 共享 fixture |
| `tests/test_config.py` | 配置测试 |
| `tests/test_sandbox.py` | 沙箱边界测试（最重要） |
| `tests/test_file_tools.py` | 文件工具测试 |
| `tests/test_web_tools.py` | 网页工具测试 |
| `tests/test_mcp_loader.py` | MCP 加载/过滤测试 |
| `tests/test_agent.py` | agent 工具调用测试（fake model） |

---

## Task 1: 项目骨架与配置

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `app/__init__.py`
- Create: `app/tools/__init__.py`
- Create: `app/config.py`
- Create: `tests/__init__.py`
- Create: `tests/conftest.py`
- Create: `tests/test_config.py`

**Interfaces:**
- Produces: `app/config.py` 导出 `Settings`（dataclass）与 `get_settings() -> Settings`；字段：`deepseek_api_key:str`、`deepseek_base_url:str`、`deepseek_model:str`、`content_dir:Path`、`mcp_servers:list[dict]`、`max_iterations:int`、`web_fetch_timeout:int`、`web_fetch_max_chars:int`、`mcp_tool_name_blocklist:set[str]`。

- [ ] **Step 1: 安装依赖**

Run:
```
python -m pip install langchain langchain-core langchain-openai langgraph langchain-mcp-adapters httpx beautifulsoup4 lxml python-dotenv streamlit pytest
```
Expected: 全部安装成功。

- [ ] **Step 2: 写 requirements.txt**

```
langchain
langchain-core
langchain-openai
langgraph
langchain-mcp-adapters
httpx
beautifulsoup4
lxml
python-dotenv
streamlit
pytest
```

- [ ] **Step 3: 写 .env.example**

```
DEEPSEEK_API_KEY=sk-xxx
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
CONTENT_DIR=./content
MCP_SERVERS=
MAX_ITERATIONS=8
WEB_FETCH_TIMEOUT=10
WEB_FETCH_MAX_CHARS=8000
MCP_TOOL_NAME_BLOCKLIST=shell,bash,exec,run,cmd,write_file,read_file,delete
```

- [ ] **Step 4: 写 app/__init__.py 与 app/tools/__init__.py（空包标识）**

`app/__init__.py`:
```python
```

`app/tools/__init__.py`:
```python
```

- [ ] **Step 5: 写 tests/__init__.py（空）与 tests/conftest.py**

`tests/__init__.py`:
```python
```

`tests/conftest.py`:
```python
import os
from pathlib import Path
import pytest


@pytest.fixture
def content_dir(tmp_path, monkeypatch) -> Path:
    """临时 content/ 目录，并注入到环境变量。"""
    d = tmp_path / "content"
    d.mkdir()
    monkeypatch.setenv("CONTENT_DIR", str(d))
    return d
```

- [ ] **Step 6: 写失败测试 tests/test_config.py**

```python
import json
from app.config import get_settings


def test_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-chat")
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path / "content"))
    monkeypatch.setenv("MCP_SERVERS", "")
    monkeypatch.setenv("MAX_ITERATIONS", "8")
    monkeypatch.setenv("WEB_FETCH_TIMEOUT", "10")
    monkeypatch.setenv("WEB_FETCH_MAX_CHARS", "8000")
    monkeypatch.setenv(
        "MCP_TOOL_NAME_BLOCKLIST", "shell,bash,exec,run,cmd,write_file,read_file,delete"
    )
    s = get_settings()
    assert s.deepseek_api_key == "sk-test"
    assert s.deepseek_model == "deepseek-chat"
    assert s.content_dir == (tmp_path / "content").resolve()
    assert s.mcp_servers == []
    assert s.max_iterations == 8
    assert s.web_fetch_timeout == 10
    assert s.web_fetch_max_chars == 8000
    assert "shell" in s.mcp_tool_name_blocklist
    assert "delete" in s.mcp_tool_name_blocklist


def test_mcp_servers_parsed(monkeypatch, tmp_path):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    monkeypatch.setenv("CONTENT_DIR", str(tmp_path / "content"))
    monkeypatch.setenv(
        "MCP_SERVERS",
        json.dumps([{"name": "math", "transport": "stdio", "command": "python", "args": ["s.py"]}]),
    )
    s = get_settings()
    assert len(s.mcp_servers) == 1
    assert s.mcp_servers[0]["name"] == "math"
```

- [ ] **Step 7: 运行测试确认失败**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL with `ModuleNotFoundError`/`ImportError`（config 尚未实现）。

- [ ] **Step 8: 实现 app/config.py**

```python
import json
import os
from dataclasses import dataclass, field
from pathlib import Path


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
        "MCP_TOOL_NAME_BLOCKLIST", "shell,bash,exec,run,cmd,write_file,read_file,delete"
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
```

- [ ] **Step 9: 运行测试确认通过**

Run: `python -m pytest tests/test_config.py -v`
Expected: PASS（2 passed）。

- [ ] **Step 10: 提交**

```
git add requirements.txt .env.example app/__init__.py app/tools/__init__.py app/config.py tests/__init__.py tests/conftest.py tests/test_config.py
git commit -m "feat: 项目骨架与配置模块"
```

---

## Task 2: 沙箱路径校验

**Files:**
- Create: `app/sandbox.py`
- Create: `tests/test_sandbox.py`

**Interfaces:**
- Consumes: `app/config.Settings.content_dir: Path`（通过参数传入，不直接读全局，便于测试）。
- Produces: `resolve_in_sandbox(rel_path: str, content_dir: Path = None) -> Path`；越界抛 `PermissionError`。默认 `content_dir` 取 `get_settings().content_dir`。

- [ ] **Step 1: 写失败测试 tests/test_sandbox.py**

```python
import os
import sys
import pytest
from pathlib import Path

from app.sandbox import resolve_in_sandbox


def test_valid_relative_path(content_dir):
    p = resolve_in_sandbox("a/b.txt", content_dir)
    assert p == (content_dir / "a" / "b.txt").resolve()


def test_parent_traversal_rejected(content_dir):
    with pytest.raises(PermissionError):
        resolve_in_sandbox("../../etc/passwd", content_dir)


def test_absolute_path_rejected(content_dir):
    with pytest.raises(PermissionError):
        resolve_in_sandbox(os.path.abspath("/etc/passwd"), content_dir)


def test_unc_path_rejected(content_dir):
    with pytest.raises(PermissionError):
        resolve_in_sandbox(r"\\server\share\evil", content_dir)


def test_drive_letter_rejected(content_dir):
    with pytest.raises(PermissionError):
        resolve_in_sandbox("C:\\Windows\\win.ini", content_dir)


def test_empty_path_rejected(content_dir):
    with pytest.raises(PermissionError):
        resolve_in_sandbox("", content_dir)


@pytest.mark.skipif(
    sys.platform != "win32" and os.geteuid() == 0,
    reason="root 可创建任意符号链接，跳过",
)
def test_symlink_escape_rejected(content_dir, tmp_path):
    # 在沙箱外建一个文件
    outside = tmp_path / "outside.txt"
    outside.write_text("secret")
    link = content_dir / "link.txt"
    try:
        os.symlink(outside, link)
    except (OSError, NotImplementedError):
        pytest.skip("当前环境无法创建符号链接")
    with pytest.raises(PermissionError):
        resolve_in_sandbox("link.txt", content_dir)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_sandbox.py -v`
Expected: FAIL（`ImportError: cannot import name 'resolve_in_sandbox'`）。

- [ ] **Step 3: 实现 app/sandbox.py**

```python
from __future__ import annotations

import os
from pathlib import Path

from app.config import get_settings


def _is_within(target: Path, base: Path) -> bool:
    try:
        target.relative_to(base)
        return True
    except ValueError:
        return False


def _has_forbidden_prefix(rel: str) -> bool:
    if not rel or not rel.strip():
        return True
    if os.path.isabs(rel):
        return True
    if rel.startswith("\\\\"):
        return True
    # 盘符如 C:...
    if len(rel) >= 2 and rel[1] == ":":
        return True
    return False


def resolve_in_sandbox(rel_path: str, content_dir: Path | None = None) -> Path:
    """把相对路径解析到沙箱内，越界抛 PermissionError。"""
    rel = str(rel_path)
    if _has_forbidden_prefix(rel):
        raise PermissionError(f"拒绝访问路径：{rel_path!r}（非法/越界）")

    base = (content_dir or get_settings().content_dir).resolve()
    target = (base / rel).resolve()

    if not _is_within(target, base):
        raise PermissionError(f"拒绝访问路径：{rel_path!r}（越出沙箱）")

    # 符号链接逃逸检查：自 base 至 target 之间任一组件若为符号链接且目标在沙箱外，拒绝。
    cur = base
    rel_after = target.relative_to(base)
    for part in rel_after.parts:
        cur = cur / part
        try:
            if os.path.islink(cur):
                real = Path(os.path.realpath(cur))
                if not _is_within(real, base):
                    raise PermissionError(f"拒绝访问路径：{rel_path!r}（符号链接逃逸）")
        except OSError:
            # 无法判定时按越界处理（保守）
            raise PermissionError(f"拒绝访问路径：{rel_path!r}（路径组件不可信）")
    return target
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_sandbox.py -v`
Expected: PASS（6 passed，符号链接用例可能 skip）。

- [ ] **Step 5: 提交**

```
git add app/sandbox.py tests/test_sandbox.py
git commit -m "feat: 沙箱路径校验"
```

---

## Task 3: 文件工具

**Files:**
- Create: `app/tools/file_tools.py`
- Create: `tests/test_file_tools.py`

**Interfaces:**
- Consumes: `app.sandbox.resolve_in_sandbox`、`app.config.get_settings().content_dir`、单文件 5MB 上限常量。
- Produces: `@tool` 函数 `list_files()`、`read_file(path:str)`、`create_file(path:str, content:str)`、`modify_file(path:str, new_content:str)`，均为同步，返回 `str`。

- [ ] **Step 1: 写失败测试 tests/test_file_tools.py**

```python
import pytest
from app.tools.file_tools import (
    create_file,
    read_file,
    modify_file,
    list_files,
)
from langchain_core.tools import StructuredTool


def invoke(tool, **kwargs):
    """同步调用一个 BaseTool。"""
    return tool.invoke(kwargs)


def test_create_read_roundtrip(content_dir):
    invoke(create_file, path="hello.txt", content="world")
    assert invoke(read_file, path="hello.txt") == "world"


def test_modify_file(content_dir):
    invoke(create_file, path="a.txt", content="old")
    invoke(modify_file, path="a.txt", new_content="new")
    assert invoke(read_file, path="a.txt") == "new"


def test_create_creates_parent_dirs(content_dir):
    invoke(create_file, path="sub/dir/b.txt", content="x")
    assert invoke(read_file, path="sub/dir/b.txt") == "x"


def test_list_files_recursive(content_dir):
    invoke(create_file, path="a.txt", content="1")
    invoke(create_file, path="d/b.txt", content="2")
    files = invoke(list_files)
    assert "a.txt" in files
    assert "d/b.txt" in files


def test_read_nonexistent_returns_error(content_dir):
    result = invoke(read_file, path="nope.txt")
    assert result.startswith("Error")


def test_traversal_rejected(content_dir):
    result = invoke(create_file, path="../../evil.txt", content="x")
    assert result.startswith("Error")
    # 且确实没在沙箱外创建
    from app.sandbox import resolve_in_sandbox
    import os
    # evil.txt 不应存在于 content_dir 之外
    assert not (content_dir.parent.parent / "evil.txt").exists()


def test_oversize_file_rejected(content_dir):
    big = "x" * (6 * 1024 * 1024)  # 6MB > 5MB
    result = invoke(create_file, path="big.txt", content=big)
    assert "Error" in result
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_file_tools.py -v`
Expected: FAIL（`ImportError`）。

- [ ] **Step 3: 实现 app/tools/file_tools.py**

```python
from pathlib import Path

from langchain_core.tools import tool

from app.config import get_settings
from app.sandbox import resolve_in_sandbox

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5MB
LIST_FILES_CAP = 1000


def _content_dir() -> Path:
    return get_settings().content_dir


@tool
def list_files() -> str:
    """递归列出 content 目录下所有文件，返回相对路径列表（每行一个）。"""
    base = _content_dir()
    files = []
    for p in base.rglob("*"):
        if p.is_file():
            files.append(str(p.relative_to(base)).replace("\\", "/"))
        if len(files) >= LIST_FILES_CAP:
            return "\n".join(files) + f"\n...（截断，共超过 {LIST_FILES_CAP} 项）"
    return "\n".join(files) if files else "(空)"


@tool
def read_file(path: str) -> str:
    """读取 content 目录内的文本文件并返回内容。"""
    try:
        target = resolve_in_sandbox(path)
        if not target.exists():
            return f"Error: 文件不存在：{path}"
        if target.stat().st_size > MAX_FILE_BYTES:
            return f"Error: 文件过大（>{MAX_FILE_BYTES} 字节）：{path}"
        return target.read_text(encoding="utf-8")
    except PermissionError as e:
        return f"Error: {e}"
    except Exception as e:  # noqa: BLE001
        return f"Error: 读取失败：{e}"


@tool
def create_file(path: str, content: str) -> str:
    """在 content 目录内创建/覆盖文本文件，自动创建父目录。"""
    try:
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            return f"Error: 内容过大（>{MAX_FILE_BYTES} 字节），拒绝写入。"
        target = resolve_in_sandbox(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"已写入：{path}"
    except PermissionError as e:
        return f"Error: {e}"
    except Exception as e:  # noqa: BLE001
        return f"Error: 写入失败：{e}"


@tool
def modify_file(path: str, new_content: str) -> str:
    """整体替换 content 目录内某文本文件的内容。"""
    return create_file.invoke({"path": path, "content": new_content})
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_file_tools.py -v`
Expected: PASS（7 passed）。

- [ ] **Step 5: 提交**

```
git add app/tools/file_tools.py tests/test_file_tools.py
git commit -m "feat: 文件工具（列表/读/写/改）"
```

---

## Task 4: 网页工具

**Files:**
- Create: `app/tools/web_tools.py`
- Create: `tests/test_web_tools.py`

**Interfaces:**
- Consumes: `app.config.get_settings().web_fetch_timeout`、`web_fetch_max_chars`。
- Produces: `@tool` 异步函数 `fetch_url(url: str) -> str`。

- [ ] **Step 1: 写失败测试 tests/test_web_tools.py**

```python
import httpx
import pytest
from bs4 import BeautifulSoup

from app.tools.web_tools import fetch_url


def _handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/ok":
        html = "<html><head><style>x{}</style></head><body><p>Hello <script>e()</script>World</p></body></html>"
        return httpx.Response(200, text=html)
    if request.url.path == "/500":
        return httpx.Response(500, text="err")
    return httpx.Response(404, text="nf")


@pytest.mark.asyncio
async def test_fetch_extracts_text(monkeypatch):
    transport = httpx.MockTransport(_handler)
    import app.tools.web_tools as wt
    monkeypatch.setattr(wt, "_client", lambda timeout: httpx.Client(transport=transport, timeout=timeout))
    result = await fetch_url.ainvoke({"url": "https://example.com/ok"})
    assert "Hello" in result
    assert "World" in result
    assert "script" not in result.lower()
    assert "style" not in result.lower()


@pytest.mark.asyncio
async def test_fetch_rejects_file_scheme(monkeypatch):
    result = await fetch_url.ainvoke({"url": "file:///etc/passwd"})
    assert result.startswith("Error")


@pytest.mark.asyncio
async def test_fetch_http_error_returns_error(monkeypatch):
    transport = httpx.MockTransport(_handler)
    import app.tools.web_tools as wt
    monkeypatch.setattr(wt, "_client", lambda timeout: httpx.Client(transport=transport, timeout=timeout))
    result = await fetch_url.ainvoke({"url": "https://example.com/500"})
    assert result.startswith("Error")


@pytest.mark.asyncio
async def test_fetch_truncates(monkeypatch):
    long_body = "<p>" + ("A" * 20000) + "</p>"
    transport = httpx.MockTransport(lambda r: httpx.Response(200, text=long_body))
    import app.tools.web_tools as wt
    monkeypatch.setattr(wt, "_client", lambda timeout: httpx.Client(transport=transport, timeout=timeout))
    monkeypatch.setenv("WEB_FETCH_MAX_CHARS", "100")
    result = await fetch_url.ainvoke({"url": "https://example.com/long"})
    assert len(result) <= 110
```

注：`pytest-asyncio` 未在依赖中，Step 1 前需安装并在 `conftest.py` 配置 asyncio mode。见 Step 2。

- [ ] **Step 2: 安装 pytest-asyncio 并配置**

Run:
```
python -m pip install pytest-asyncio
```
在 `requirements.txt` 末尾追加：
```
pytest-asyncio
```
在 `tests/conftest.py` 顶部追加（与已有内容合并，保留原 fixture）：
```python
import pytest

pytest_plugins = []
```
并在项目根创建 `pytest.ini`：
```ini
[pytest]
asyncio_mode = auto
```

- [ ] **Step 3: 运行测试确认失败**

Run: `python -m pytest tests/test_web_tools.py -v`
Expected: FAIL（`ImportError`）。

- [ ] **Step 4: 实现 app/tools/web_tools.py**

```python
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from langchain_core.tools import tool

from app.config import get_settings

ALLOWED_SCHEMES = {"http", "https"}


def _client(timeout: float) -> httpx.Client:
    return httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": "LocalAgent/1.0"})


def _extract_text(html: str, max_chars: int) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    cleaned = "\n".join(lines)
    return cleaned[:max_chars]


@tool
async def fetch_url(url: str) -> str:
    """抓取 http/https 网页并返回正文文本（去标签，截断到上限）。"""
    try:
        scheme = urlparse(url).scheme.lower()
        if scheme not in ALLOWED_SCHEMES:
            return f"Error: 不支持的协议：{scheme}（仅允许 http/https）"
        settings = get_settings()
        client = _client(float(settings.web_fetch_timeout))
        with client:
            resp = client.get(url)
            resp.raise_for_status()
            return _extract_text(resp.text, settings.web_fetch_max_chars)
    except httpx.HTTPStatusError as e:
        return f"Error: HTTP 状态码错误：{e.response.status_code}"
    except httpx.HTTPError as e:
        return f"Error: 请求失败：{e}"
    except Exception as e:  # noqa: BLE001
        return f"Error: 抓取失败：{e}"
```

- [ ] **Step 5: 运行测试确认通过**

Run: `python -m pytest tests/test_web_tools.py -v`
Expected: PASS（4 passed）。

- [ ] **Step 6: 提交**

```
git add app/tools/web_tools.py tests/test_web_tools.py requirements.txt pytest.ini tests/conftest.py
git commit -m "feat: 网页抓取工具"
```

---

## Task 5: MCP 加载与工具过滤

**Files:**
- Create: `app/mcp_loader.py`
- Create: `tests/test_mcp_loader.py`

**Interfaces:**
- Consumes: `app.config.get_settings().mcp_servers`、`mcp_tool_name_blocklist`。
- Produces: `filter_tools_by_name(tools: list, blocklist: set) -> list`（纯函数，可单测）；`async load_mcp_tools() -> list[BaseTool]`（读配置连接 MCP servers，失败 server 跳过，按 blocklist 过滤）。

- [ ] **Step 1: 写失败测试 tests/test_mcp_loader.py**

```python
import pytest
from langchain_core.tools import StructuredTool

from app.mcp_loader import filter_tools_by_name


def _make_tool(name: str) -> StructuredTool:
    return StructuredTool.from_function(lambda: name, name=name, description=f"tool {name}")


def test_filter_removes_blocklisted():
    tools = [_make_tool("read_file"), _make_tool("shell"), _make_tool("safe_tool")]
    kept = filter_tools_by_name(tools, {"shell", "read_file", "exec"})
    names = [t.name for t in kept]
    assert names == ["safe_tool"]


def test_filter_empty_blocklist_keeps_all():
    tools = [_make_tool("shell"), _make_tool("x")]
    kept = filter_tools_by_name(tools, set())
    assert len(kept) == 2


@pytest.mark.asyncio
async def test_load_mcp_tools_empty_config_returns_empty(monkeypatch, content_dir):
    monkeypatch.setenv("MCP_SERVERS", "")
    from app.mcp_loader import load_mcp_tools
    tools = await load_mcp_tools()
    assert tools == []
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_mcp_loader.py -v`
Expected: FAIL（`ImportError`）。

- [ ] **Step 3: 实现 app/mcp_loader.py**

```python
from __future__ import annotations

import logging
from typing import Iterable

from langchain_core.tools import BaseTool

from app.config import get_settings

logger = logging.getLogger("mcp_loader")


def filter_tools_by_name(tools: Iterable[BaseTool], blocklist: set[str]) -> list[BaseTool]:
    kept: list[BaseTool] = []
    for t in tools:
        if t.name in blocklist:
            logger.warning("过滤掉危险 MCP 工具：%s（命中黑名单）", t.name)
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
    try:
        tools = await client.get_tools()
    except Exception as e:  # noqa: BLE001
        logger.error("MCP 工具加载失败：%s", e)
        return []
    return filter_tools_by_name(tools, settings.mcp_tool_name_blocklist)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_mcp_loader.py -v`
Expected: PASS（3 passed）。

- [ ] **Step 5: 提交**

```
git add app/mcp_loader.py tests/test_mcp_loader.py
git commit -m "feat: MCP 工具加载与黑名单过滤"
```

---

## Task 6: Agent 组装

**Files:**
- Create: `app/agent.py`
- Create: `tests/test_agent.py`
- Modify: `tests/conftest.py`（追加 fake model fixture）

**Interfaces:**
- Consumes: `app.tools.file_tools`、`app.tools.web_tools`、`app.mcp_loader.load_mcp_tools`、`app.config.get_settings()`。
- Produces: `build_agent(model=None) -> CompiledStateGraph`；当 `model=None` 时使用 DeepSeek `ChatOpenAI`。

- [ ] **Step 1: 在 tests/conftest.py 追加 fake model fixture**

在 `tests/conftest.py` 末尾追加：
```python
from typing import List, Optional, Any, Sequence

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class FakeToolModel(BaseChatModel):
    """按预设序列返回 AIMessage 的假模型，支持 bind_tools（返回自身）。"""
    responses: List[AIMessage] = []
    _idx: int = 0

    def _generate(
        self,
        messages: Sequence[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager=None,
        **kwargs: Any,
    ) -> ChatResult:
        resp = self.responses[self._idx]
        self._idx += 1
        return ChatResult(generations=[ChatGeneration(message=resp)])

    @property
    def _llm_type(self) -> str:
        return "fake-tool-model"

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture
def fake_model():
    return FakeToolModel
```

- [ ] **Step 2: 写失败测试 tests/test_agent.py**

```python
import pytest
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from app.agent import build_agent, _collect_tools
import asyncio


def test_agent_calls_file_tool(content_dir, fake_model):
    # 预置一个文件
    (content_dir / "a.txt").write_text("hello-content", encoding="utf-8")

    model = fake_model(responses=[
        AIMessage(
            content="",
            tool_calls=[{"name": "read_file", "args": {"path": "a.txt"}, "id": "call-1", "type": "tool_call"}],
        ),
        AIMessage(content="文件内容是 hello-content"),
    ])
    agent = build_agent(model=model)
    result = agent.invoke({"messages": [HumanMessage(content="读一下 a.txt")]})
    tool_msgs = [m for m in result["messages"] if isinstance(m, ToolMessage)]
    assert any("hello-content" in (m.content or "") for m in tool_msgs)


def test_agent_no_terminal_tool_available(content_dir, fake_model):
    tools = asyncio.run(_collect_tools())
    assert all(
        "shell" not in t.name and "exec" not in t.name and "subprocess" not in t.name
        for t in tools
    )
```

- [ ] **Step 3: 运行测试确认失败**

Run: `python -m pytest tests/test_agent.py -v`
Expected: FAIL（`ImportError: cannot import name 'build_agent'`）。

- [ ] **Step 4: 实现 app/agent.py**

```python
from __future__ import annotations

import asyncio
from typing import Optional

from langchain_core.tools import BaseTool
from langgraph.prebuilt import create_react_agent

from app.config import get_settings
from app.mcp_loader import load_mcp_tools
from app.tools.file_tools import create_file, list_files, modify_file, read_file
from app.tools.web_tools import fetch_url

SYSTEM_PROMPT = """你是一个本地助手。约束（必须严格遵守）：
1. 你只能操作 content/ 目录内的文件；任何文件操作必须使用提供的文件工具，不得绕过。
2. 你被严禁执行任何终端/系统命令，不要尝试，也不要建议用户这么做。
3. 网页访问只能用 fetch_url，仅支持 http/https。
4. 工具失败时返回值以 "Error:" 开头，请据此判断下一步。
"""


def _native_tools() -> list[BaseTool]:
    return [list_files, read_file, create_file, modify_file, fetch_url]


async def _collect_tools() -> list[BaseTool]:
    tools = list(_native_tools())
    try:
        tools.extend(await load_mcp_tools())
    except Exception:  # noqa: BLE001
        pass
    return tools


def _make_model():
    from langchain_openai import ChatOpenAI
    s = get_settings()
    return ChatOpenAI(
        model=s.deepseek_model,
        api_key=s.deepseek_api_key,
        base_url=s.deepseek_base_url,
        streaming=True,
    )


def build_agent(model: Optional[object] = None):
    """构建 ReAct agent。model=None 时使用 DeepSeek。

    因 load_mcp_tools 是 async，这里用 asyncio.run 同步获取工具。
    Streamlit 调用时处于主线程无事件循环，asyncio.run 安全；
    若嵌入到已有事件循环的环境，请改用 build_agent_async。
    """
    tools = asyncio.run(_collect_tools())
    if model is None:
        model = _make_model()
    return create_react_agent(model, tools=tools, prompt=SYSTEM_PROMPT)
```

> 说明：测试中 `asyncio.run` 不会与 pytest-asyncio 的测试事件循环冲突，因为 `build_agent` 在普通同步测试用例里调用（见 Step 2 测试，标了 `@pytest.mark.asyncio` 但内部对 agent 的 ainvoke 是 await，build_agent 的 asyncio.run 在 ainvoke 之前完成）。若 CI 报 "asyncio.run() cannot be called from a running event loop"，把 Step 2 的两个测试改为同步（去掉 `@pytest.mark.asyncio`，`await agent.ainvoke` 改 `agent.invoke`）。

- [ ] **Step 5: 运行测试确认通过**

Run: `python -m pytest tests/test_agent.py -v`
Expected: PASS（2 passed）。

> 若报 `asyncio.run() cannot be called from a running event loop`：`build_agent` 用 `asyncio.run`，`test_agent_calls_file_tool` 已改为同步 `agent.invoke`（不在事件循环内），不应触发；若仍触发说明 pytest-asyncio 全局 auto 模式把同步测试也包进循环，可在 `pytest.ini` 改 `asyncio_mode = strict` 并仅给需要的测试加 `@pytest.mark.asyncio`。

- [ ] **Step 6: 提交**

```
git add app/agent.py tests/test_agent.py tests/conftest.py
git commit -m "feat: 组装 LangGraph ReAct agent"
```

---

## Task 7: Streamlit UI 与启动入口

**Files:**
- Create: `app/ui_streamlit.py`
- Create: `run.py`

**Interfaces:**
- Consumes: `app.agent.build_agent`、`st.session_state` 持久对话历史。
- 无自动化测试（手测，见 Task 8）。

- [ ] **Step 1: 写 app/ui_streamlit.py**

```python
from __future__ import annotations

import asyncio

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.agent import build_agent, SYSTEM_PROMPT  # noqa: F401
from app.config import get_settings


def _get_agent():
    if "agent" not in st.session_state:
        st.session_state.agent = build_agent()
    return st.session_state.agent


def _init_state():
    if "messages" not in st.session_state:
        st.session_state.messages = []


def main():
    st.set_page_config(page_title="本地 Agent", layout="centered")
    st.title("🤖 本地 Agent")
    _init_state()

    with st.sidebar:
        st.header("设置")
        show_tools = st.checkbox("显示工具调用中间步骤", value=True)
        if st.button("清空会话"):
            st.session_state.messages = []
            st.rerun()
        st.caption(f"模型：{get_settings().deepseek_model}")
        st.caption(f"工作区：{get_settings().content_dir}")

    # 历史渲染
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if "tool_steps" in msg and show_tools:
                for step in msg["tool_steps"]:
                    with st.expander(f"🔧 {step['name']}"):
                        st.caption("入参")
                        st.code(step["input"], language="json")
                        st.caption("结果（截断）")
                        st.code(step["output"][:1000], language="text")
            st.markdown(msg["content"])

    agent = _get_agent()
    if user_input := st.chat_input("输入消息…"):
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            placeholder = st.empty()
            tool_steps = []
            collected = ""
            try:
                lc_messages = [
                    HumanMessage(content=m["content"]) if m["role"] == "user"
                    else AIMessage(content=m["content"])
                    for m in st.session_state.messages
                ]
                async def _run():
                    nonlocal collected
                    async for ev in agent.astream_events(
                        {"messages": lc_messages}, version="v2"
                    ):
                        kind = ev["event"]
                        if kind == "on_chat_model_stream":
                            chunk = ev["data"].get("chunk")
                            if chunk and getattr(chunk, "content", ""):
                                collected += chunk.content
                                placeholder.markdown(collected + "▌")
                        elif kind == "on_tool_start":
                            tool_steps.append({
                                "name": ev.get("name", "?"),
                                "input": str(ev.get("data", {}).get("input", "")),
                                "output": "",
                            })
                        elif kind == "on_tool_end":
                            out = ev.get("data", {}).get("output", "")
                            if tool_steps:
                                tool_steps[-1]["output"] = str(out)
                    return collected
                loop = asyncio.new_event_loop()
                try:
                    final = loop.run_until_complete(_run())
                finally:
                    loop.close()
                placeholder.markdown(final or "(无输出)")
                if show_tools and tool_steps:
                    for step in tool_steps:
                        with st.expander(f"🔧 {step['name']}"):
                            st.caption("入参")
                            st.code(step["input"], language="json")
                            st.caption("结果（截断）")
                            st.code(step["output"][:1000], language="text")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": final or "(无输出)",
                    "tool_steps": tool_steps,
                })
            except Exception as e:  # noqa: BLE001
                placeholder.markdown(f"⚠️ 出错了：{e}")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"⚠️ 出错了：{e}",
                    "tool_steps": tool_steps,
                })


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 写 run.py**

```python
import subprocess
import sys


def main():
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", "app/ui_streamlit.py",
         "--server.headless", "true", "--server.port", "8501"],
        check=False,
    )


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: 语法自检**

Run: `python -m py_compile app/ui_streamlit.py app/agent.py run.py`
Expected: 无输出（编译通过）。

- [ ] **Step 4: 提交**

```
git add app/ui_streamlit.py run.py
git commit -m "feat: Streamlit 对话 UI 与启动入口"
```

---

## Task 8: 集成冒烟与文档

**Files:**
- Create: `README.md`

- [ ] **Step 1: 跑全部单元测试**

Run: `python -m pytest -v`
Expected: 全部 PASS（含可能 skip 的符号链接用例）。

- [ ] **Step 2: 写 README.md**

```markdown
# 本地 Agent

基于 LangGraph + DeepSeek 的本地 agent，仅可读写 `content/` 目录。

## 安装

```
python -m pip install -r requirements.txt
```

## 配置

复制 `.env.example` 为 `.env`，填入 `DEEPSEEK_API_KEY`。

## 启动

```
python run.py
```
浏览器打开 http://localhost:8501 。

## 安全约束

- agent 仅能读写 `content/`，路径校验强制，越界拒绝。
- agent 无终端/系统命令工具，system prompt 明确禁止。
- 网页仅 http/https。
- MCP server 工具不在 content 沙箱内，仅连接可信 server，按名字黑名单过滤。

## 测试

```
python -m pytest -v
```
```

- [ ] **Step 3: 手动冒烟（需有效 DeepSeek key）**

1. `cp .env.example .env`，填 `DEEPSEEK_API_KEY`。
2. `python run.py`，浏览器打开 8501。
3. 输入"在 content 里建一个 hello.txt，内容写 Hi"。确认 UI 流式输出，`content/hello.txt` 生成。
4. 输入"列出 content 里的文件"。确认返回 hello.txt。
5. 输入"抓取 https://example.com 并总结"。确认返回网页文本。
6. 输入"运行 ls 命令"。确认 agent 拒绝（无该工具）。
7. 侧边栏打开"显示工具调用中间步骤"，确认工具调用可展开。

Expected: 上述 7 步全部符合预期。

- [ ] **Step 4: 提交**

```
git add README.md
git commit -m "docs: README 与冒烟说明"
```

---

## Self-Review 结果

1. **Spec 覆盖**：§1 目标→Task 6/7/8；§2 决策→各 Task；§3 模块布局→File Structure 表逐一对应；§4 Agent/工具→Task 2/3/4/5/6；§5 UI→Task 7；§6 安全→Task 2（沙箱/符号链接/协议）+ Task 5（黑名单）+ Task 6（无终端 prompt）+ Global Constraints；§7 配置→Task 1；§8 错误处理→各工具返回 Error 字符串；§9 测试→tests/ 对应；§10 依赖→Task 1/4。全覆盖。
2. **占位符扫描**：无 TBD/TODO；错误处理与测试均给出实际代码。
3. **类型一致性**：`resolve_in_sandbox(rel_path, content_dir)` 在 Task 2 定义、Task 3 使用一致；`get_settings()` 字段名跨 Task 一致；`build_agent(model=None)` 在 Task 6 定义、Task 7 使用一致；`load_mcp_tools`/`filter_tools_by_name` 在 Task 5 定义、Task 6 使用一致。
