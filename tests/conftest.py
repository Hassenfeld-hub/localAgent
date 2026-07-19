import os
from pathlib import Path
import pytest

pytest_plugins = []


@pytest.fixture
def content_dir(tmp_path, monkeypatch) -> Path:
    """临时 content/ 目录，并注入到环境变量。"""
    d = tmp_path / "content"
    d.mkdir()
    monkeypatch.setenv("CONTENT_DIR", str(d))
    return d