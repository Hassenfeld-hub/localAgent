from pathlib import Path

from langchain_core.tools import tool

from app.config import get_settings
from app.sandbox import resolve_in_sandbox

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5MB
LIST_FILES_CAP = 1000


def _content_dir() -> Path:
    return get_settings().content_dir


@tool
def list_files() -> str:
    """递归列出 content 目录下所有文件，返回相对路径列表（每行一个）。"""
    base = _content_dir()
    files = []
    for p in base.rglob("*"):
        if p.is_file():
            files.append(str(p.relative_to(base)).replace("\\", "/"))
        if len(files) >= LIST_FILES_CAP:
            return "\n".join(files) + f"\n...（截断，共超过 {LIST_FILES_CAP} 项）"
    return "\n".join(files) if files else "(空)"


@tool
def read_file(path: str) -> str:
    """读取 content 目录内的文本文件并返回内容。"""
    try:
        target = resolve_in_sandbox(path)
        if not target.exists():
            return f"Error: 文件不存在：{path}"
        if target.stat().st_size > MAX_FILE_BYTES:
            return f"Error: 文件过大（>{MAX_FILE_BYTES} 字节）：{path}"
        return target.read_text(encoding="utf-8")
    except PermissionError as e:
        return f"Error: {e}"
    except Exception as e:  # noqa: BLE001
        return f"Error: 读取失败：{e}"


@tool
def create_file(path: str, content: str) -> str:
    """在 content 目录内创建/覆盖文本文件，自动创建父目录。"""
    try:
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            return f"Error: 内容过大（>{MAX_FILE_BYTES} 字节），拒绝写入。"
        target = resolve_in_sandbox(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"已写入：{path}"
    except PermissionError as e:
        return f"Error: {e}"
    except Exception as e:  # noqa: BLE001
        return f"Error: 写入失败：{e}"


@tool
def modify_file(path: str, new_content: str) -> str:
    """整体替换 content 目录内某文本文件的内容。"""
    return create_file.invoke({"path": path, "content": new_content})