from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from langchain_core.tools import tool

from app.config import get_settings

ALLOWED_SCHEMES = {"http", "https"}


def _client(timeout: float) -> httpx.Client:
    return httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": "LocalAgent/1.0"})


def _extract_text(html: str, max_chars: int) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    cleaned = "\n".join(lines)
    return cleaned[:max_chars]


@tool
async def fetch_url(url: str) -> str:
    """抓取 http/https 网页并返回正文文本（去标签，截断到上限）。"""
    try:
        scheme = urlparse(url).scheme.lower()
        if scheme not in ALLOWED_SCHEMES:
            return f"Error: 不支持的协议：{scheme}（仅允许 http/https）"
        settings = get_settings()
        client = _client(float(settings.web_fetch_timeout))
        with client:
            resp = client.get(url)
            resp.raise_for_status()
            return _extract_text(resp.text, settings.web_fetch_max_chars)
    except httpx.HTTPStatusError as e:
        return f"Error: HTTP 状态码错误：{e.response.status_code}"
    except httpx.HTTPError as e:
        return f"Error: 请求失败：{e}"
    except Exception as e:  # noqa: BLE001
        return f"Error: 抓取失败：{e}"