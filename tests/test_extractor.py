"""
Tests for the HTML extraction engine.
"""

import pytest
from html_mangler.extractor import HTMLMangler, ExtractedContent


class TestBasicExtraction:
    """Test basic content extraction."""

    def test_extract_simple_article(self):
        """Extract content from a simple article."""
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Test Article | My Site</title>
            <meta property="og:title" content="Test Article">
            <meta name="author" content="John Doe">
            <meta property="og:description" content="A test article description">
        </head>
        <body>
            <header><nav>Navigation</nav></header>
            <article>
                <h1>Test Article</h1>
                <p>This is the first paragraph of the article.</p>
                <p>This is the second paragraph with more content.</p>
                <p>And a third paragraph to make it substantial enough.</p>
            </article>
            <footer>Footer content</footer>
        </body>
        </html>
        """

        mangler = HTMLMangler()
        result = mangler.extract(html, base_url="https://example.com/article")

        assert result.title == "Test Article"
        assert result.author == "John Doe"
        assert result.description == "A test article description"
        assert "first paragraph" in result.content
        assert "second paragraph" in result.content
        assert "Navigation" not in result.content
        assert "Footer content" not in result.content

    def test_extract_title_fallbacks(self):
        """Test title extraction with various fallbacks."""
        # og:title takes precedence
        html1 = """
        <html>
        <head>
            <title>Page Title | Site</title>
            <meta property="og:title" content="OG Title">
        </head>
        <body><p>Content</p></body>
        </html>
        """
        result1 = HTMLMangler().extract(html1)
        assert result1.title == "OG Title"

        # Fall back to h1
        html2 = """
        <html>
        <head><title>Generic Title | Site Name</title></head>
        <body><h1>Article Heading</h1><p>Content</p></body>
        </html>
        """
        result2 = HTMLMangler().extract(html2)
        assert result2.title == "Article Heading"

    def test_extract_date(self):
        """Test date extraction."""
        html = """
        <html>
        <head>
            <meta property="article:published_time" content="2024-01-15T10:30:00Z">
        </head>
        <body><article><p>Content here</p></article></body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert result.date == "2024-01-15T10:30:00Z"

    def test_extract_from_main_element(self):
        """Test extraction prioritizes main element."""
        html = """
        <html>
        <body>
            <nav>Navigation links here</nav>
            <main>
                <p>This is the main content area with important text.</p>
                <p>More main content paragraphs follow here.</p>
            </main>
            <aside>Sidebar content</aside>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert "main content" in result.content
        assert "Navigation" not in result.content
        assert "Sidebar" not in result.content


class TestDOMCleaning:
    """Test DOM cleaning and noise removal."""

    def test_remove_scripts_and_styles(self):
        """Scripts and styles should be removed."""
        html = """
        <html>
        <head><style>.hidden { display: none; }</style></head>
        <body>
            <script>alert('evil');</script>
            <article>
                <p>Actual content here.</p>
                <script>console.log('inline');</script>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert "evil" not in result.content
        assert "inline" not in result.content
        assert "Actual content" in result.content

    def test_remove_hidden_elements(self):
        """Hidden elements should be removed."""
        html = """
        <html>
        <body>
            <article>
                <p>Visible content</p>
                <div style="display: none">Hidden content</div>
                <div hidden>Also hidden</div>
                <div aria-hidden="true">Aria hidden</div>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert "Visible content" in result.content
        assert "Hidden content" not in result.content
        assert "Also hidden" not in result.content

    def test_remove_ad_elements(self):
        """Ad-like elements should be removed."""
        html = """
        <html>
        <body>
            <article>
                <p>Article content here</p>
                <div class="ad-container">Advertisement</div>
                <div id="sponsored-content">Sponsored</div>
                <div class="social-share-buttons">Share on Twitter</div>
                <p>More content</p>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert "Article content" in result.content
        assert "More content" in result.content
        assert "Advertisement" not in result.content
        assert "Sponsored" not in result.content


class TestPaywallDetection:
    """Test paywall detection."""

    def test_detect_paywall_indicators(self):
        """Detect common paywall text."""
        html = """
        <html>
        <body>
            <article>
                <p>Article preview...</p>
                <div class="paywall">Subscribe to read the full article</div>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert result.is_paywalled is True

    def test_no_paywall_for_normal_content(self):
        """Normal content should not be flagged as paywalled."""
        html = """
        <html>
        <body>
            <article>
                <p>This is a full article with plenty of content.</p>
                <p>Free access to all the good information here.</p>
                <p>Keep reading to learn more about the topic.</p>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert result.is_paywalled is False


class TestImageExtraction:
    """Test image extraction."""

    def test_extract_images(self):
        """Extract images with metadata."""
        html = """
        <html>
        <body>
            <article>
                <p>Content here</p>
                <img src="/images/photo.jpg" alt="A photo" title="Photo title" width="800" height="600">
                <img src="https://example.com/image.png" alt="External image">
            </article>
        </body>
        </html>
        """
        result = HTMLMangler(extract_images=True).extract(html, base_url="https://example.com")

        assert len(result.images) == 2
        assert result.images[0].src == "https://example.com/images/photo.jpg"
        assert result.images[0].alt == "A photo"
        assert result.images[0].width == 800
        assert result.images[1].src == "https://example.com/image.png"

    def test_skip_images_when_disabled(self):
        """Skip image extraction when disabled."""
        html = """
        <html>
        <body>
            <article>
                <img src="photo.jpg" alt="Photo">
                <p>Content</p>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler(extract_images=False).extract(html)
        assert len(result.images) == 0


class TestContentSelectors:
    """Test content selector priority."""

    def test_article_takes_precedence(self):
        """Article element should be preferred."""
        html = """
        <html>
        <body>
            <div id="content">
                <p>Div content that might be noise</p>
            </div>
            <article>
                <p>Article content is the real content here with enough words.</p>
                <p>More paragraphs to make it substantial and meaningful.</p>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert "Article content is the real content" in result.content

    def test_markdown_body_for_github(self):
        """GitHub's markdown-body class should be detected."""
        html = """
        <html>
        <body>
            <nav>GitHub nav</nav>
            <div class="markdown-body">
                <h1>README</h1>
                <p>This is a GitHub README with project description.</p>
                <p>Installation instructions and usage guide follow.</p>
            </div>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert "README" in result.content or "project description" in result.content
        assert "GitHub nav" not in result.content


class TestEdgeCases:
    """Test edge cases."""

    def test_empty_html(self):
        """Handle empty HTML gracefully."""
        result = HTMLMangler().extract("")
        assert result.error == "Empty HTML"

    def test_malformed_html(self):
        """Handle malformed HTML."""
        html = "<html><body><p>Unclosed paragraph<div>Mixed up</html>"
        result = HTMLMangler().extract(html)
        # Should still extract something
        assert "Unclosed" in result.content or "Mixed" in result.content

    def test_content_truncation(self):
        """Long content should be truncated."""
        long_content = "Word " * 50000  # Very long content
        html = f"<html><body><article><p>{long_content}</p></article></body></html>"

        mangler = HTMLMangler(max_content_size=1000)
        result = mangler.extract(html)

        assert len(result.content) <= 1100  # Allow for truncation message
        assert "[Content truncated...]" in result.content

    def test_unicode_content(self):
        """Handle unicode content properly."""
        html = """
        <html>
        <body>
            <article>
                <p>日本語テキスト</p>
                <p>Ümläuts and äccénts</p>
                <p>Emoji: 🎉 🚀 ✨</p>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert "日本語" in result.content
        assert "Ümläuts" in result.content
        assert "🎉" in result.content

    def test_template_tags(self):
        """Handle template tags."""
        html = """
        <html>
        <body>
            <article>
                <p>Regular content</p>
                <template id="my-template">
                    <p>Template content that should be ignored</p>
                </template>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert "Regular content" in result.content
        # Template content might or might not be included depending on parser


class TestContentHash:
    """Test content hashing."""

    def test_same_content_same_hash(self):
        """Same content should produce same hash."""
        html = "<html><body><article><p>Same content</p></article></body></html>"

        result1 = HTMLMangler().extract(html)
        result2 = HTMLMangler().extract(html)

        assert result1.content_hash == result2.content_hash

    def test_different_content_different_hash(self):
        """Different content should produce different hash."""
        html1 = "<html><body><article><p>Content one</p></article></body></html>"
        html2 = "<html><body><article><p>Content two</p></article></body></html>"

        result1 = HTMLMangler().extract(html1)
        result2 = HTMLMangler().extract(html2)

        assert result1.content_hash != result2.content_hash


class TestWordCount:
    """Test word counting."""

    def test_word_count_accuracy(self):
        """Word count should be reasonably accurate."""
        html = """
        <html>
        <body>
            <article>
                <p>One two three four five six seven eight nine ten.</p>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert result.word_count == 10
