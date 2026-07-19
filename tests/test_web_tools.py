import httpx
import pytest
from bs4 import BeautifulSoup

from app.tools.web_tools import fetch_url


def _handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/ok":
        html = "<html><head><style>x{}</style></head><body><p>Hello <script>e()</script>World</p></body></html>"
        return httpx.Response(200, text=html)
    if request.url.path == "/500":
        return httpx.Response(500, text="err")
    return httpx.Response(404, text="nf")


@pytest.mark.asyncio
async def test_fetch_extracts_text(monkeypatch):
    transport = httpx.MockTransport(_handler)
    import app.tools.web_tools as wt
    monkeypatch.setattr(wt, "_client", lambda timeout: httpx.Client(transport=transport, timeout=timeout))
    result = await fetch_url.ainvoke({"url": "https://example.com/ok"})
    assert "Hello" in result
    assert "World" in result
    assert "script" not in result.lower()
    assert "style" not in result.lower()


@pytest.mark.asyncio
async def test_fetch_rejects_file_scheme(monkeypatch):
    result = await fetch_url.ainvoke({"url": "file:///etc/passwd"})
    assert result.startswith("Error")


@pytest.mark.asyncio
async def test_fetch_http_error_returns_error(monkeypatch):
    transport = httpx.MockTransport(_handler)
    import app.tools.web_tools as wt
    monkeypatch.setattr(wt, "_client", lambda timeout: httpx.Client(transport=transport, timeout=timeout))
    result = await fetch_url.ainvoke({"url": "https://example.com/500"})
    assert result.startswith("Error")


@pytest.mark.asyncio
async def test_fetch_truncates(monkeypatch):
    long_body = "<p>" + ("A" * 20000) + "</p>"
    transport = httpx.MockTransport(lambda r: httpx.Response(200, text=long_body))
    import app.tools.web_tools as wt
    monkeypatch.setattr(wt, "_client", lambda timeout: httpx.Client(transport=transport, timeout=timeout))
    monkeypatch.setenv("WEB_FETCH_MAX_CHARS", "100")
    result = await fetch_url.ainvoke({"url": "https://example.com/long"})
    assert len(result) <= 110