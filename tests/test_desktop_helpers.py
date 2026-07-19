from app.desktop_theme import THEME


def test_theme_tokens_match_design():
    assert THEME["bg"] == "#151A17"
    assert THEME["amber"] == "#E0A458"
    assert THEME["paper"] == "#ECE6D6"
    assert THEME["sage"] == "#7FA67A"
    assert THEME["rust"] == "#B5573A"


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