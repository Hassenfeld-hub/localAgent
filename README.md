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
浏览器打开 http://localhost:8501 。

## 安全约束

- agent 仅能读写 `content/`,路径校验强制,越界拒绝。
- agent 无终端/系统命令工具,system prompt 明确禁止。
- 网页仅 http/https。
- MCP server 工具不在 content 沙箱内,仅连接可信 server,按名字黑名单过滤。

## 测试

```
python -m pytest -v
```