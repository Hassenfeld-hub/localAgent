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