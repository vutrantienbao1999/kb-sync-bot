from src.markdown_converter import content_hash, html_to_markdown


def test_basic_conversion():
    result = html_to_markdown("<p>Hello world</p>", "https://example.com/article")
    assert "Hello world" in result
    assert "Article URL: https://example.com/article" in result


def test_strips_nav():
    result = html_to_markdown("<nav>Nav links</nav><p>Content</p>", "https://example.com/")
    assert "Nav links" not in result
    assert "Content" in result


def test_strips_script():
    result = html_to_markdown("<script>alert(1)</script><p>Text</p>", "https://example.com/")
    assert "alert" not in result
    assert "Text" in result


def test_empty_body():
    result = html_to_markdown("", "https://example.com/article")
    assert "Article URL: https://example.com/article" in result


def test_hash_deterministic():
    assert content_hash("test content") == content_hash("test content")


def test_hash_differs():
    assert content_hash("foo") != content_hash("bar")
