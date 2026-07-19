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