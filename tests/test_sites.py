"""
Tests for site-specific content extraction.

These tests use realistic HTML fixtures for major sites to ensure
proper extraction of content from their specific layouts.
"""

import pytest
from html_mangler import HTMLMangler


class TestGitHubREADME:
    """Test extraction from GitHub README pages."""

    GITHUB_HTML = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta property="og:title" content="anthropics/claude-code">
        <meta property="og:description" content="Claude Code is the official CLI for Claude">
        <title>anthropics/claude-code: Claude Code CLI</title>
    </head>
    <body>
        <div class="js-header-wrapper">
            <nav>GitHub Navigation</nav>
            <div class="Header-item">Sign in</div>
        </div>
        <div class="repohead">
            <h1>anthropics / claude-code</h1>
            <div>Fork 123 Star 456</div>
        </div>
        <div class="Box-header">
            <div class="file-navigation">Code Issues Pull requests</div>
        </div>
        <article class="markdown-body">
            <h1>Claude Code</h1>
            <p>Claude Code is the official CLI for Claude, built by Anthropic.</p>
            <h2>Installation</h2>
            <pre><code class="language-bash">npm install -g @anthropic-ai/claude-code</code></pre>
            <h2>Usage</h2>
            <p>Run <code>claude</code> in your terminal to start an interactive session.</p>
            <h3>Features</h3>
            <ul>
                <li>Interactive chat mode</li>
                <li>File editing capabilities</li>
                <li>Code execution</li>
            </ul>
        </article>
        <footer>
            <div class="footer">GitHub Footer Links</div>
        </footer>
    </body>
    </html>
    """

    def test_extracts_readme_content(self):
        """Should extract README content, not GitHub chrome."""
        result = HTMLMangler().extract(self.GITHUB_HTML, base_url="https://github.com/anthropics/claude-code")

        # Title should be from og:title
        assert "anthropics/claude-code" in result.title or "Claude Code" in result.title

        # Content should include README sections
        assert "Installation" in result.content
        assert "npm install" in result.content
        assert "Features" in result.content
        assert "Interactive chat" in result.content

        # Should NOT include GitHub chrome
        assert "GitHub Navigation" not in result.content
        assert "Fork 123" not in result.content
        assert "Sign in" not in result.content
        assert "GitHub Footer" not in result.content


class TestHackerNews:
    """Test extraction from Hacker News."""

    HN_ITEM_HTML = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Show HN: I built a thing | Hacker News</title>
    </head>
    <body>
        <table class="pagetop">
            <tr>
                <td><b>Hacker News</b></td>
                <td>new | past | comments | ask | show | jobs | submit</td>
            </tr>
        </table>
        <table class="fatitem">
            <tr class="athing">
                <td class="title">
                    <a href="https://example.com/thing">Show HN: I built a thing</a>
                </td>
            </tr>
            <tr>
                <td class="subtext">
                    <span class="score">500 points</span> by username
                    <span class="age">3 hours ago</span>
                </td>
            </tr>
        </table>
        <table class="comment-tree">
            <tr class="comtr">
                <td class="default">
                    <div class="comment">
                        <span class="commtext">
                            This is really impressive work! I've been looking for something like this.
                            The architecture looks solid and the performance benchmarks are great.
                        </span>
                    </div>
                </td>
            </tr>
            <tr class="comtr">
                <td class="default">
                    <div class="comment">
                        <span class="commtext">
                            Have you considered adding support for WebSockets? Would make real-time
                            updates much smoother.
                        </span>
                    </div>
                </td>
            </tr>
        </table>
        <table class="hnmore">
            <tr><td>Guidelines | FAQ | Lists | API | Security | Legal</td></tr>
        </table>
    </body>
    </html>
    """

    def test_extracts_post_and_comments(self):
        """Should extract post title and comments."""
        result = HTMLMangler().extract(self.HN_ITEM_HTML, base_url="https://news.ycombinator.com/item?id=123")

        # Should include post title/metadata
        assert "Show HN" in result.content or "built a thing" in result.content
        assert "500 points" in result.content

        # Should NOT include HN navigation
        assert "Guidelines | FAQ" not in result.content
        assert "new | past | comments" not in result.content


class TestMediumArticle:
    """Test extraction from Medium articles."""

    MEDIUM_HTML = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta property="og:title" content="How I Built My Startup in 30 Days">
        <meta property="og:description" content="A journey from idea to launch">
        <meta name="author" content="Jane Developer">
        <meta property="article:published_time" content="2024-01-15T12:00:00Z">
    </head>
    <body>
        <nav role="banner">
            <div>Medium</div>
            <div>Sign in Get started</div>
        </nav>
        <article>
            <header>
                <h1>How I Built My Startup in 30 Days</h1>
                <div class="author">Jane Developer</div>
                <div class="date">Jan 15, 2024</div>
            </header>
            <section>
                <p>It all started with a simple idea. I wanted to solve a problem that had been
                   bugging me for years.</p>
                <h2>Week 1: Research and Planning</h2>
                <p>The first week was all about validating the idea. I talked to potential users,
                   analyzed competitors, and sketched out the MVP.</p>
                <blockquote>The best time to start is now.</blockquote>
                <h2>Week 2: Building the Core</h2>
                <p>With the plan in place, I dove into coding. Using React for the frontend and
                   Node.js for the backend, I built the core functionality.</p>
            </section>
        </article>
        <aside>
            <div>Recommended Articles</div>
            <div>More from Jane Developer</div>
        </aside>
        <div class="subscribe-modal">Subscribe to get unlimited access</div>
    </body>
    </html>
    """

    def test_extracts_article_content(self):
        """Should extract article content with metadata."""
        result = HTMLMangler().extract(self.MEDIUM_HTML, base_url="https://medium.com/@jane/startup")

        assert result.title == "How I Built My Startup in 30 Days"
        assert result.author == "Jane Developer"
        assert result.date == "2024-01-15T12:00:00Z"

        # Content should include article text
        assert "simple idea" in result.content
        assert "Week 1: Research" in result.content
        assert "validating the idea" in result.content
        assert "React for the frontend" in result.content

        # Should NOT include navigation/sidebar
        assert "Sign in Get started" not in result.content
        assert "Recommended Articles" not in result.content


class TestSubstackPost:
    """Test extraction from Substack posts."""

    SUBSTACK_HTML = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta property="og:title" content="The Future of AI Development">
        <meta name="author" content="Tech Writer">
        <meta property="article:published_time" content="2024-01-20">
    </head>
    <body>
        <header>
            <nav>Home Archive About Subscribe</nav>
        </header>
        <div class="post">
            <h1 class="post-title">The Future of AI Development</h1>
            <div class="body markup">
                <p>We're at an inflection point in AI development. The tools we use today will
                   look primitive in just a few years.</p>
                <h2>The Current Landscape</h2>
                <p>Large language models have changed everything. But we're only scratching the
                   surface of what's possible.</p>
                <p>Consider the implications for software development, content creation, and
                   scientific research.</p>
                <h2>What's Coming Next</h2>
                <p>The next wave will bring multi-modal understanding, better reasoning, and
                   more reliable outputs.</p>
            </div>
        </div>
        <div class="subscribe-widget">
            <h3>Subscribe to get updates</h3>
            <input placeholder="Email">
            <button>Subscribe</button>
        </div>
        <footer>Substack Footer</footer>
    </body>
    </html>
    """

    def test_extracts_substack_post(self):
        """Should extract Substack post content."""
        result = HTMLMangler().extract(self.SUBSTACK_HTML, base_url="https://example.substack.com/p/future-ai")

        assert "Future of AI" in result.title
        assert result.author == "Tech Writer"

        # Content
        assert "inflection point" in result.content
        assert "Current Landscape" in result.content
        assert "Large language models" in result.content
        assert "multi-modal understanding" in result.content

        # No subscribe widget
        assert "Subscribe to get updates" not in result.content


class TestArxivPaper:
    """Test extraction from arXiv papers."""

    ARXIV_HTML = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>[2401.12345] Attention Is All You Need Revisited</title>
        <meta name="citation_title" content="Attention Is All You Need Revisited">
        <meta name="citation_author" content="Smith, Alice">
        <meta name="citation_author" content="Jones, Bob">
        <meta name="citation_date" content="2024/01/15">
    </head>
    <body>
        <div id="header">
            <a href="/">arXiv.org</a>
            <div class="search-block">Search</div>
        </div>
        <div class="leftcolumn">
            <div class="subheader">
                <h1 class="title">Attention Is All You Need Revisited</h1>
                <div class="authors">Alice Smith, Bob Jones</div>
            </div>
            <blockquote class="abstract">
                <span class="descriptor">Abstract:</span>
                We revisit the transformer architecture and propose several improvements
                that significantly enhance performance on language modeling tasks.
                Our method achieves state-of-the-art results on multiple benchmarks
                while reducing computational requirements.
            </blockquote>
            <div class="ltx_page_content">
                <h2>1. Introduction</h2>
                <p>The transformer architecture has revolutionized natural language processing.
                   Since its introduction, numerous variants have been proposed.</p>
                <h2>2. Background</h2>
                <p>Self-attention mechanisms allow models to weigh the importance of different
                   parts of the input when producing an output.</p>
            </div>
        </div>
        <div class="rightcolumn">
            <div>Download: PDF</div>
            <div>References & Citations</div>
        </div>
    </body>
    </html>
    """

    def test_extracts_arxiv_paper(self):
        """Should extract arXiv paper content."""
        result = HTMLMangler().extract(self.ARXIV_HTML, base_url="https://arxiv.org/abs/2401.12345")

        assert "Attention Is All You Need" in result.title

        # Content should include abstract and sections
        assert "revisit the transformer" in result.content
        assert "state-of-the-art" in result.content
        assert "Introduction" in result.content
        assert "revolutionized natural language" in result.content

        # Should NOT include sidebar
        assert "Download: PDF" not in result.content


class TestNewsArticle:
    """Test extraction from news sites."""

    NEWS_HTML = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta property="og:title" content="Tech Giants Announce New AI Initiative">
        <meta property="og:description" content="Major companies collaborate on AI safety">
        <meta name="author" content="News Reporter">
        <meta property="article:published_time" content="2024-01-25T09:00:00Z">
    </head>
    <body>
        <header>
            <nav>Home News Politics Tech Sports</nav>
            <div class="breaking-news-banner">Breaking News Ticker</div>
        </header>
        <article>
            <header>
                <h1>Tech Giants Announce New AI Initiative</h1>
                <div class="byline">By News Reporter | January 25, 2024</div>
            </header>
            <div class="article-body">
                <p>In a landmark announcement today, several major technology companies
                   revealed plans for a new collaborative AI safety initiative.</p>
                <p>The initiative, which includes participants from academia and industry,
                   aims to establish best practices for AI development.</p>
                <h2>Industry Response</h2>
                <p>Experts have praised the move as a significant step forward in
                   responsible AI development.</p>
                <p>"This is exactly what the industry needs," said one researcher.</p>
            </div>
        </article>
        <aside class="sidebar">
            <div class="ad-container">Advertisement</div>
            <div class="related-articles">Related Articles</div>
            <div class="newsletter-signup">Subscribe to our newsletter</div>
        </aside>
        <div class="cookie-consent">We use cookies. Accept all.</div>
        <footer>News Site Footer Links</footer>
    </body>
    </html>
    """

    def test_extracts_news_article(self):
        """Should extract news article content."""
        result = HTMLMangler().extract(self.NEWS_HTML, base_url="https://news.example.com/tech/ai-initiative")

        assert "Tech Giants" in result.title
        assert result.author == "News Reporter"
        assert result.date == "2024-01-25T09:00:00Z"

        # Content
        assert "landmark announcement" in result.content
        assert "collaborative AI safety" in result.content
        assert "Industry Response" in result.content
        assert "exactly what the industry needs" in result.content

        # No ads/sidebar
        assert "Advertisement" not in result.content
        assert "Related Articles" not in result.content
        assert "newsletter" not in result.content
        assert "cookies" not in result.content.lower()


class TestTwitterEmbed:
    """Test extraction from Twitter/X embeds."""

    TWITTER_HTML = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Post by @techuser</title>
    </head>
    <body>
        <div role="banner">
            <nav>Home Explore Notifications Messages</nav>
        </div>
        <main>
            <article data-testid="tweet">
                <div data-testid="User-Name">
                    <span>Tech User</span>
                    <span>@techuser</span>
                </div>
                <div data-testid="tweetText">
                    Just shipped a major update to our product! Here's what's new:

                    - Faster performance (2x improvement)
                    - New dashboard UI
                    - Better error handling
                    - Dark mode support

                    Thanks to everyone who gave feedback!
                </div>
                <div>10:30 AM · Jan 25, 2024</div>
            </article>
        </main>
        <div data-testid="sidebarColumn">
            <div>Trending Topics</div>
            <div>Who to follow</div>
        </div>
    </body>
    </html>
    """

    def test_extracts_tweet_content(self):
        """Should extract tweet text content."""
        result = HTMLMangler().extract(self.TWITTER_HTML, base_url="https://twitter.com/techuser/status/123")

        # Should include tweet content
        assert "major update" in result.content
        assert "Faster performance" in result.content
        assert "Dark mode support" in result.content

        # Should NOT include sidebar
        assert "Trending Topics" not in result.content
        assert "Who to follow" not in result.content


class TestPaywalledContent:
    """Test paywall detection for various sites."""

    def test_nytimes_style_paywall(self):
        """Detect NYTimes-style paywall."""
        html = """
        <html>
        <body>
            <article>
                <h1>Breaking News Story</h1>
                <p>This is the article preview...</p>
                <div class="paywall">
                    <h2>Subscriber exclusive</h2>
                    <p>Already a subscriber? Sign in</p>
                    <p>Subscribe to read the full article</p>
                </div>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert result.is_paywalled is True

    def test_medium_style_paywall(self):
        """Detect Medium-style membership gate."""
        html = """
        <html>
        <body>
            <article>
                <p>Article content preview...</p>
                <div class="membership-gate">
                    <p>Become a member to read this story.</p>
                    <p>Unlock this article and get unlimited access.</p>
                </div>
            </article>
        </body>
        </html>
        """
        result = HTMLMangler().extract(html)
        assert result.is_paywalled is True
