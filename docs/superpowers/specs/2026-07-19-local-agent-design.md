# 本地 Agent 设计文档

- 日期：2026-07-19
- 作者：用户 + Claude（brainstorming）
- 状态：待实现

## 1. 目标与范围

在 `E:\localAgent\` 下用 Python 搭建一个本地 agent，满足：

- agent 仅能访问、修改 `./content` 文件夹内的内容（强约束，见 §6 安全）。
- agent 部分采用 LangChain 生态（LangGraph）框架，具备 MCP 接入和工具调用能力。
- 主要工具能力：文件读取/创建/修改、网页访问（HTTP 抓取 + 正文解析）。
- 大模型调用 DeepSeek API（OpenAI 兼容端点）。
- 用 Python 搭建一个 UI（Streamlit），能与 agent 进行本地对话交互。

**不在范围内**：二进制文件处理、JS 渲染/无头浏览器、UI 内浏览下载 content 文件、对话历史跨会话持久化、多用户。

## 2. 关键决策

| 维度 | 选择 |
|---|---|
| UI 框架 | Streamlit |
| Agent 循环架构 | LangGraph（`create_react_agent`） |
| MCP 角色 | agent 作为客户端消费外部 MCP server |
| 网页访问 | httpx + BeautifulSoup（HTTP 抓取，不执行 JS） |
| 沙箱机制 | 进程内分层防护（路径校验 + 符号链接拒绝 + 名字黑名单 + 迭代上限），不引入 OS 级隔离 |
| 对话记忆 | 会话内记忆（`st.session_state.messages`），进程重启清空 |
| LLM | DeepSeek，经 `langchain_openai.ChatOpenAI` 指向 DeepSeek base_url |
| 终端调用 | **严禁**——agent 无任何 shell/exec 工具，system prompt 显式禁止 |

## 3. 模块布局

```
E:\localAgent\
├─ content\                  # agent 唯一可读写工作区（沙箱根）
├─ mcp_servers\              # 可选：外部 MCP server 配置/脚本
├─ app\
│  ├─ __init__.py
│  ├─ config.py              # 读 .env，导出带类型常量
│  ├─ sandbox.py             # 路径解析与校验，越界抛 PermissionError
│  ├─ tools\
│  │  ├─ __init__.py
│  │  ├─ file_tools.py       # list_files / read_file / create_file / modify_file
│  │  └─ web_tools.py        # fetch_url（httpx + BeautifulSoup）
│  ├─ mcp_loader.py          # 用 langchain-mcp-adapters 加载 MCP server 工具
│  ├─ agent.py               # 组装 LLM + 原生工具 + MCP 工具 → create_react_agent
│  └─ ui_streamlit.py        # Streamlit 聊天界面 + 流式渲染
├─ tests\
│  ├─ test_sandbox.py
│  ├─ test_file_tools.py
│  ├─ test_web_tools.py
│  └─ test_agent.py
├─ .env.example
├─ .gitignore
├─ requirements.txt
└─ run.py                    # 入口：启动 streamlit
```

## 4. Agent 与工具

### 4.1 Agent 构建（`agent.py`）

- `build_agent()` 返回 `langgraph.prebuilt.create_react_agent` 实例。
  - `model` = `ChatOpenAI(base_url=DEEPSEEK_BASE_URL, model=DEEPSEEK_MODEL, api_key=DEEPSEEK_API_KEY, streaming=True)`。
  - `tools` = `file_tools + web_tools + mcp_loader` 合并后的 `BaseTool` 列表。
  - `state_modifier`：system prompt，明确告知：
    - 你只能操作 `content/` 目录内的文件，任何文件操作必须用提供的工具，不要试图绕过。
    - 你不被允许执行任何终端/系统命令，不要尝试，也不要建议用户这么做。
    - 当前工作区路径、可用工具清单。
  - `recursion_limit` 由 `MAX_ITERATIONS` 控制，防死循环。

### 4.2 原生文件工具（`tools/file_tools.py`）

全部用 `@tool` 装饰；内部只通过 `sandbox.resolve_in_sandbox(rel_path)` 拿真实路径，绝不直接拼接用户输入。

| 工具 | 入参 | 行为 |
|---|---|---|
| `list_files` | 无 | 递归列出 content/ 下所有文件，返回相对路径列表（文件数 ≤ 1000，超出截断并提示） |
| `read_file` | `path: str` | 读文本返回内容；路径经 sandbox 校验 |
| `create_file` | `path: str, content: str` | 创建/覆盖文件，父目录自动建；校验后写；单文件 ≤ 5MB |
| `modify_file` | `path: str, new_content: str` | 整文件替换写入（不做 diff/patch） |

工具内部 `try/except`，错误返回 `"Error: ..."` 字符串给 agent，不抛异常中断整轮。

### 4.3 网页工具（`tools/web_tools.py`）

- `fetch_url(url: str)`：
  - 协议白名单：仅 `http`/`https`，禁 `file://`、`ftp://`、UNC 等。
  - httpx GET，超时 `WEB_FETCH_TIMEOUT`（默认 10s），跟随重定向，设 UA。
  - BeautifulSoup 去除 `<script>`/`<style>`/标签，提取正文文本。
  - 截断到 `WEB_FETCH_MAX_CHARS`（默认 8000 字符）。
  - 失败返回 `"Error: ..."` 字符串，不抛异常。

### 4.4 沙箱（`sandbox.py`）

`resolve_in_sandbox(rel_path: str) -> Path`：

1. 拒绝绝对路径、含 `\\` UNC 前缀、含盘符 `:` 的输入。
2. 拼接到 `CONTENT_DIR`。
3. `.resolve()` 后用 `is_relative_to(CONTENT_DIR.resolve())` 校验，失败抛 `PermissionError`。
4. 遍历路径组件，任一是符号链接且解析后指向沙箱外 → `PermissionError`。
5. 返回规范化后的 `Path`，供 `open()` 直接使用，调用方不再二次拼接用户输入。

### 4.5 MCP 加载（`mcp_loader.py`）

- 读 `config.py` 的 `MCP_SERVERS`（list of dict：`name`、`transport`=`stdio`/`sse`、`command`/`args` 或 `url`）。
- 用 `langchain-mcp-adapters` 的 `MultiServerMCPClient` 连接，`.get_tools()` 取 `BaseTool` 列表。
- 按 `MCP_TOOL_NAME_BLOCKLIST`（含 `shell`、`bash`、`exec`、`run`、`cmd`、`write_file`、`read_file`、`delete` 等关键词）过滤危险工具名，命中剔除并记录告警。
- 任一 server 连接失败不阻断启动：记录日志、跳过，其余工具照常加载。

## 5. UI 与交互流程（`ui_streamlit.py`）

单页聊天：

- 顶部：`st.title` + 侧边栏（"清空会话"按钮、"显示工具调用中间步骤"开关）。
- 中部：聊天消息列表（`st.chat_message` 渲染 user/assistant，assistant 用 `st.write_stream` 流式打字）。
- 底部：`st.chat_input` 输入框。

交互流程：

1. 用户发消息 → 追加到 `st.session_state.messages`（role=user）。
2. 调 `agent.astream_events(messages, version="v2")`。
3. 遍历事件流：
   - `on_chat_model_stream` → 累积 token，实时刷新 assistant 气泡。
   - `on_tool_start` / `on_tool_end` → 若开关打开，在气泡下用 `st.expander` 显示"🔧 调用了 xxx，入参/结果（截断）"。
4. 流结束，完整 assistant 文本存回 `st.session_state.messages`（role=assistant）。
5. 出错：气泡内显示友好错误，不崩界面。

会话内记忆：`st.session_state.messages` 直接作为 LangGraph 的 messages 列表传入，无需额外 memory 组件，重启即清空。

启动（`run.py`）：用 `subprocess` 起 `streamlit run app/ui_streamlit.py --server.headless true`。**注**：此处的终端调用是启动 UI 的程序自身行为，非 agent 能力；agent 运行时无任何终端工具。

## 6. 安全约束

本节为硬约束，优先级最高。

1. **沙箱**：所有文件操作经 `sandbox.resolve_in_sandbox` 校验，越界抛 `PermissionError`。
2. **无终端**：不提供任何 shell/exec/subprocess 类工具给 agent；system prompt 显式禁止；MCP 工具按名字黑名单过滤。
3. **符号链接**：file_tools 永不创建符号链接；read/create 前检查路径组件，含逃逸符号链接即拒绝。
4. **网页协议白名单**：仅 http/https，禁 `file://`、`ftp://`、UNC，防止通过 fetch 逃逸沙箱。
5. **无反序列化**：read_file 只返回文本，全项目禁用 pickle/eval/exec 处理 agent 控制的数据。
6. **资源上限**：`MAX_ITERATIONS`（默认 8）兜底；单文件 5MB 上限；content 总大小软上限 100MB。
7. **密钥**：`.env` 不进 git（`.gitignore`），只提交 `.env.example`。
8. **MCP 信任边界（明确声明）**：外部 MCP server 的工具**不在 content 沙箱内**，其行为由用户负责。沙箱只保证原生 file/web 工具。`config` 里只连接用户显式声明的可信 server，加载后按名字黑名单过滤。

**威胁模型已知边界**：
- 进程内防护能挡住：路径穿越、符号链接逃逸、协议逃逸、反序列化投毒、死循环、危险名 MCP 工具。
- 进程内防护**挡不住**：被信任 MCP server 自身恶意/越权行为（已通过信任声明 + 黑名单缓解，残余风险由用户承担）；OS 层越权（本次按用户决策不引入 OS 级隔离）。

## 7. 配置（`config.py` + `.env`）

```
# .env.example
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

`config.py` 用 `python-dotenv` 加载，导出带类型常量；`MCP_SERVERS` 解析为 list of dict。

## 8. 错误处理

- 工具内部错误（文件不存在、越界、网络超时）→ 返回 `"Error: ..."` 字符串给 agent，由模型决定下一步。
- 仅不可恢复错误（配置缺失、DeepSeek 连不上）在 UI 层抛出并提示用户检查 `.env`。
- 单个工具失败不阻断整轮（LangGraph 内置处理）。

## 9. 测试

`pytest`，覆盖关键路径：

- `tests/test_sandbox.py`：越界用例（`..`、绝对路径、UNC、符号链接尝试、合法相对路径）。**安全边界，最重要。**
- `tests/test_file_tools.py`：create → read → modify → list 往返，用 `tmp_path` fixture。
- `tests/test_web_tools.py`：mock httpx 响应，验证正文提取与截断。
- `tests/test_agent.py`：mock DeepSeek 返回固定 `tool_calls`，验证 agent 调用工具并回填（不真实调用 API）。

MCP 加载与 Streamlit UI 不写自动化测试（UI 手测）。

## 10. 依赖（`requirements.txt`）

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
