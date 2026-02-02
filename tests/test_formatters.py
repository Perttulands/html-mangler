"""
Tests for output formatters.
"""

import json
import pytest

from html_mangler.extractor import ExtractedContent, ExtractedImage
from html_mangler.formatters import to_markdown, to_clean_html, to_json


@pytest.fixture
def sample_content():
    """Create sample extracted content."""
    return ExtractedContent(
        url="https://example.com/article",
        title="Test Article Title",
        author="Jane Doe",
        date="2024-01-15",
        description="A brief description of the article",
        content="This is the main content.\n\nWith multiple paragraphs.",
        content_html="<p>This is the main content.</p><p>With multiple paragraphs.</p>",
        images=[
            ExtractedImage(src="https://example.com/img1.jpg", alt="First image"),
            ExtractedImage(src="https://example.com/img2.png", alt="Second image"),
        ],
        domain="example.com",
        content_hash="abc123def456",
        word_count=8,
        is_paywalled=False,
    )


class TestMarkdownFormatter:
    """Test markdown output formatter."""

    def test_basic_markdown_output(self, sample_content):
        """Test basic markdown formatting."""
        md = to_markdown(sample_content)

        assert "# Test Article Title" in md
        assert "**Author:** Jane Doe" in md
        assert "**Date:** 2024-01-15" in md
        assert "**Source:** https://example.com/article" in md
        assert "> A brief description" in md
        assert "main content" in md

    def test_markdown_without_metadata(self, sample_content):
        """Test markdown without metadata header."""
        md = to_markdown(sample_content, include_metadata=False)

        assert "# Test Article Title" not in md
        assert "**Author:**" not in md
        assert "main content" in md

    def test_markdown_images_section(self, sample_content):
        """Test images are included in markdown."""
        md = to_markdown(sample_content)

        assert "## Images" in md
        assert "![First image](https://example.com/img1.jpg)" in md
        assert "![Second image](https://example.com/img2.png)" in md

    def test_markdown_no_images(self):
        """Test markdown without images."""
        content = ExtractedContent(
            url="https://example.com",
            title="No Images",
            content="Just text content",
        )
        md = to_markdown(content)

        assert "## Images" not in md

    def test_markdown_html_conversion(self):
        """Test HTML to markdown conversion."""
        content = ExtractedContent(
            url="https://example.com",
            title="Test",
            content_html="""
            <h2>Section Heading</h2>
            <p>Paragraph with <strong>bold</strong> and <em>italic</em> text.</p>
            <ul>
                <li>Item one</li>
                <li>Item two</li>
            </ul>
            <pre><code class="language-python">print("hello")</code></pre>
            """,
        )
        md = to_markdown(content, include_metadata=False)

        assert "## Section Heading" in md
        assert "**bold**" in md
        assert "*italic*" in md
        assert "- Item one" in md
        assert "```python" in md
        assert 'print("hello")' in md


class TestHTMLFormatter:
    """Test clean HTML output formatter."""

    def test_basic_html_output(self, sample_content):
        """Test basic HTML formatting."""
        html = to_clean_html(sample_content)

        assert "<!DOCTYPE html>" in html
        assert "<title>Test Article Title</title>" in html
        assert "<h1>Test Article Title</h1>" in html
        assert "Jane Doe" in html
        assert "main content" in html

    def test_html_without_metadata(self, sample_content):
        """Test HTML without metadata."""
        html = to_clean_html(sample_content, include_metadata=False)

        assert "<h1>Test Article Title</h1>" not in html
        assert "main content" in html

    def test_html_escaping(self):
        """Test HTML special characters are escaped."""
        content = ExtractedContent(
            url="https://example.com",
            title="Title with <script> & \"quotes\"",
            content="Content with <tags> & special chars",
        )
        html = to_clean_html(content)

        assert "&lt;script&gt;" in html
        assert "&amp;" in html
        assert "&quot;" in html


class TestJSONFormatter:
    """Test JSON output formatter."""

    def test_basic_json_output(self, sample_content):
        """Test basic JSON formatting."""
        json_str = to_json(sample_content)
        data = json.loads(json_str)

        assert data["url"] == "https://example.com/article"
        assert data["title"] == "Test Article Title"
        assert data["author"] == "Jane Doe"
        assert data["word_count"] == 8
        assert len(data["images"]) == 2

    def test_json_compact(self, sample_content):
        """Test compact JSON output."""
        json_str = to_json(sample_content, indent=None)

        # Compact JSON should have no newlines (except in string values)
        assert json_str.count("\n") <= 2  # Allow for content with newlines

    def test_json_images_serialization(self, sample_content):
        """Test images are properly serialized."""
        json_str = to_json(sample_content)
        data = json.loads(json_str)

        assert data["images"][0]["src"] == "https://example.com/img1.jpg"
        assert data["images"][0]["alt"] == "First image"

    def test_json_unicode(self):
        """Test JSON handles unicode properly."""
        content = ExtractedContent(
            url="https://example.com",
            title="日本語タイトル",
            content="Content with émojis 🎉",
        )
        json_str = to_json(content)
        data = json.loads(json_str)

        assert data["title"] == "日本語タイトル"
        assert "🎉" in data["content"]

    def test_json_null_values(self):
        """Test JSON handles None values."""
        content = ExtractedContent(
            url="https://example.com",
            title="Test",
            author=None,
            date=None,
        )
        json_str = to_json(content)
        data = json.loads(json_str)

        assert data["author"] is None
        assert data["date"] is None


class TestHTMLToMarkdownConversion:
    """Test HTML to markdown conversion details."""

    def test_links(self):
        """Test link conversion."""
        content = ExtractedContent(
            url="",
            title="",
            content_html='<p>Visit <a href="https://example.com">Example</a> for more.</p>',
        )
        md = to_markdown(content, include_metadata=False)
        assert "[Example](https://example.com)" in md

    def test_blockquotes(self):
        """Test blockquote conversion."""
        content = ExtractedContent(
            url="",
            title="",
            content_html="<blockquote>Quoted text here</blockquote>",
        )
        md = to_markdown(content, include_metadata=False)
        assert "> Quoted text" in md

    def test_ordered_lists(self):
        """Test ordered list conversion."""
        content = ExtractedContent(
            url="",
            title="",
            content_html="<ol><li>First</li><li>Second</li><li>Third</li></ol>",
        )
        md = to_markdown(content, include_metadata=False)
        assert "1. First" in md
        assert "2. Second" in md
        assert "3. Third" in md

    def test_tables(self):
        """Test table conversion."""
        content = ExtractedContent(
            url="",
            title="",
            content_html="""
            <table>
                <thead><tr><th>Name</th><th>Value</th></tr></thead>
                <tbody><tr><td>A</td><td>1</td></tr></tbody>
            </table>
            """,
        )
        md = to_markdown(content, include_metadata=False)
        assert "| Name | Value |" in md
        assert "| --- | --- |" in md
        assert "| A | 1 |" in md

    def test_nested_formatting(self):
        """Test nested formatting."""
        content = ExtractedContent(
            url="",
            title="",
            content_html="<p>This has <strong><em>bold italic</em></strong> text.</p>",
        )
        md = to_markdown(content, include_metadata=False)
        assert "***bold italic***" in md or "**_bold italic_**" in md or "**bold italic**" in md
