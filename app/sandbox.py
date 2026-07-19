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