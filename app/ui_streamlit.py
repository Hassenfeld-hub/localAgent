from __future__ import annotations

import asyncio

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.agent import build_agent, SYSTEM_PROMPT, recursion_limit  # noqa: F401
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
                        {"messages": lc_messages},
                        version="v2",
                        config={"recursion_limit": recursion_limit()},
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