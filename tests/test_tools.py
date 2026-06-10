"""URL detection and HTML text extraction."""

import tools


def test_extract_url_finds_first_link():
    text = "check this out https://example.com/article and tell me"
    assert tools.extract_url(text) == "https://example.com/article"


def test_extract_url_strips_trailing_punctuation():
    assert tools.extract_url("look: https://example.com/a.") == "https://example.com/a"


def test_extract_url_none_when_absent():
    assert tools.extract_url("just a normal message") is None


def test_html_to_text_strips_tags_and_scripts():
    html = """
    <html><head><title>T</title><style>body { color: red }</style></head>
    <body>
      <script>var x = 1;</script>
      <h1>Headline</h1>
      <p>First paragraph.</p>
    </body></html>
    """
    text = tools.html_to_text(html)

    assert "Headline" in text
    assert "First paragraph." in text
    assert "var x" not in text
    assert "color: red" not in text
