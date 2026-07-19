# 本地 Agent

基于 LangGraph + DeepSeek 的本地 agent,仅可读写 `content/` 目录。

## 安装

```
python -m pip install -r requirements.txt
```

## 配置

复制 `.env.example` 为 `.env`,填入 `DEEPSEEK_API_KEY`。

## 启动

```
python run.py
```
打开的桌面窗口即客户端(NiceGUI 原生窗口,无需浏览器)。默认端口 8765 仅供内部通信,无需关注。

## 安全约束

- agent 仅能读写 `content/`,路径校验强制,越界拒绝。
- agent 无终端/系统命令工具,system prompt 明确禁止。
- 网页仅 http/https。
- MCP server 工具不在 content 沙箱内,仅连接可信 server,按名字黑名单过滤。

## 桌面客户端说明

- 用 NiceGUI 实现,`ui.run(native=True)` 经 pywebview 开为原生窗口。
- agent 与 UI 同进程,直接调用 `build_agent()`,无独立后端服务。
- 会话记忆仅存于内存(进程内),重启清空。
- 右侧 `content\` 托盘实时显示工作区文件树,刻度尺边缘象征沙箱边界。

## 测试

```
python -m pytest -v
```