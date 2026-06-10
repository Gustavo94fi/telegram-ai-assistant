"""Link summarization tool: URL detection, page fetching, text extraction."""

from __future__ import annotations

import re
from html.parser import HTMLParser

import httpx

URL_RE = re.compile(r"https?://[^\s<>\"']+")

MAX_CONTENT_BYTES = 500_000  # refuse to download more than this
MAX_TEXT_CHARS = 12_000  # truncate extracted text before sending to the LLM
FETCH_TIMEOUT = 10.0


class ToolError(Exception):
    """User-presentable failure while running the link tool."""


class _TextExtractor(HTMLParser):
    _SKIP_TAGS = {"script", "style", "noscript", "template", "head"}

    def __init__(self) -> None:
        super().__init__()
        self._chunks: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in self._SKIP_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and data.strip():
            self._chunks.append(data.strip())

    def text(self) -> str:
        return "\n".join(self._chunks)


def extract_url(text: str) -> str | None:
    """Return the first http(s) URL in the text, or None."""
    match = URL_RE.search(text)
    if not match:
        return None
    # Strip trailing punctuation that commonly rides along in chat messages.
    return match.group(0).rstrip(".,;:!?)")


def html_to_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    return parser.text()


def fetch_page_text(url: str) -> str:
    """Download a page and return its visible text, truncated to MAX_TEXT_CHARS.

    Raises ToolError with a user-friendly message on any failure.
    """
    try:
        with httpx.Client(timeout=FETCH_TIMEOUT, follow_redirects=True) as client:
            resp = client.get(url, headers={"User-Agent": "telegram-assistant-demo/1.0"})
            resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise ToolError(f"The page returned HTTP {exc.response.status_code}.") from exc
    except httpx.HTTPError as exc:
        raise ToolError("I couldn't reach that link (timeout or connection error).") from exc

    content_type = resp.headers.get("content-type", "")
    if content_type and "text" not in content_type and "html" not in content_type:
        raise ToolError(f"That link is not a readable page (content type: {content_type}).")

    if len(resp.content) > MAX_CONTENT_BYTES:
        raise ToolError("That page is too large for me to read.")

    text = html_to_text(resp.text)
    if not text.strip():
        raise ToolError("I couldn't extract any readable text from that page.")

    return text[:MAX_TEXT_CHARS]
