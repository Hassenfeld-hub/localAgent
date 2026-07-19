import os
from pathlib import Path
import pytest

pytest_plugins = []


@pytest.fixture
def content_dir(tmp_path, monkeypatch) -> Path:
    """临时 content/ 目录,并注入到环境变量。"""
    d = tmp_path / "content"
    d.mkdir()
    monkeypatch.setenv("CONTENT_DIR", str(d))
    return d


from typing import List, Optional, Any, Sequence

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class FakeToolModel(BaseChatModel):
    """按预设序列返回 AIMessage 的假模型,支持 bind_tools(返回自身)。"""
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