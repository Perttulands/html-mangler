<p align="center">
  <img src="https://raw.githubusercontent.com/Perttulands/html-mangler/master/.github/logo.svg" alt="html-mangler logo" width="120" />
</p>

<h1 align="center">html-mangler</h1>

<p align="center">
  <strong>Ruthless HTML content extraction.</strong><br>
  Extract signal from noise.
</p>

<p align="center">
  <a href="https://pypi.org/project/html-mangler/"><img src="https://img.shields.io/pypi/v/html-mangler?color=blue" alt="PyPI"></a>
  <a href="https://pypi.org/project/html-mangler/"><img src="https://img.shields.io/pypi/pyversions/html-mangler" alt="Python"></a>
  <a href="https://github.com/Perttulands/html-mangler/blob/master/LICENSE"><img src="https://img.shields.io/github/license/Perttulands/html-mangler" alt="License"></a>
</p>

<p align="center">
  <code>pip install html-mangler</code>
</p>

---

## The Problem

Web pages are a **disaster**. Scripts, tracking pixels, nested frameworks, cookie banners, React hydration cruft, infinite scroll loaders — it's all noise when you just want the *content*.

Current extractors (readability, newspaper3k, trafilatura) struggle with:

- **SPAs** — JavaScript-rendered content that isn't in the initial HTML
- **Paywalls** — Partial content with subscription prompts
- **Modern layouts** — Sidebars, footers, and ads embedded in articles
- **Template cruft** — Web components, slots, shadow DOM leftovers

**html-mangler** rips through all of it.

---

## Installation

```bash
pip install html-mangler
```

For JavaScript-rendered content (SPAs, React sites):

```bash
pip install "html-mangler[browser]"
playwright install chromium
```

---

## Quick Start

### Command Line

```bash
# Extract article to markdown
html-mangler process https://example.com/article

# Output as JSON
html-mangler process https://example.com/article --format json

# Use browser for JavaScript-rendered content
html-mangler process https://spa-site.com/page --browser

# Save to file with verbose stats
html-mangler process https://example.com/article -o article.md -v
```

### Python API

```python
from html_mangler import HTMLMangler, to_markdown

mangler = HTMLMangler()
result = mangler.extract("https://example.com/article")

print(f"Title: {result.title}")
print(f"Words: {result.word_count}")
print(to_markdown(result))
```

---

## CLI Examples

### Extract a news article

```bash
$ html-mangler process https://www.nytimes.com/article -v

# The AI Revolution Is Already Here
# **Author:** Jane Doe | **Date:** 2024-01-15 | **Source:** nytimes.com

Artificial intelligence is transforming industries at an unprecedented pace...

--- Stats ---
Title: The AI Revolution Is Already Here
Author: Jane Doe
Date: 2024-01-15
Word count: 1,247
Images: 3
Paywalled: False
Content hash: a3f2b8c91d4e
```

### Extract a GitHub README

```bash
$ html-mangler process https://github.com/astral-sh/ruff --format md

# Ruff

An extremely fast Python linter and code formatter, written in Rust.

## Installation

pip install ruff

...
```

### Process a local HTML file

```bash
$ html-mangler process saved_page.html --format json

{
  "url": "file:///path/to/saved_page.html",
  "title": "Article Title",
  "author": "John Smith",
  "content": "...",
  "word_count": 842,
  "images": [...]
}
```

### Handle JavaScript-rendered content

```bash
$ html-mangler process https://spa-heavy-site.com --browser

# Content that only appears after JavaScript execution
```

---

## Python API Examples

### Basic extraction

```python
from html_mangler import HTMLMangler, to_markdown, to_json

mangler = HTMLMangler()

# From URL
result = mangler.extract("https://example.com/article")

print(f"Title: {result.title}")
print(f"Author: {result.author}")
print(f"Date: {result.date}")
print(f"Words: {result.word_count}")
print(f"Paywalled: {result.is_paywalled}")

# Convert to markdown
md = to_markdown(result)

# Or JSON
json_str = to_json(result)
```

### Browser mode for SPAs

```python
from html_mangler import HTMLMangler

# Enable browser rendering
mangler = HTMLMangler(use_browser=True, browser_timeout=30000)
result = mangler.extract("https://react-app.com/page")

# Don't forget to close when done
mangler.close()
```

### From HTML string

```python
from html_mangler import HTMLMangler

html = """
<html>
<body>
    <nav>Skip this</nav>
    <article>
        <h1>My Article</h1>
        <p>The actual content you want.</p>
    </article>
    <footer>Skip this too</footer>
</body>
</html>
"""

mangler = HTMLMangler()
result = mangler.extract(html, base_url="https://example.com")

print(result.content)
# Output: My Article\n\nThe actual content you want.
```

### Access extracted metadata

```python
result = mangler.extract(url)

# All available fields
result.url           # Source URL
result.title         # Article title
result.author        # Author name (if found)
result.date          # Publication date (if found)
result.description   # Meta description
result.content       # Plain text content
result.content_html  # Cleaned HTML
result.images        # List of ExtractedImage objects
result.domain        # Source domain
result.word_count    # Word count
result.content_hash  # SHA256 hash (first 12 chars)
result.is_paywalled  # Paywall detection
result.metadata      # Additional OpenGraph/meta data
```

---

## Output Formats

### Markdown (default)

```markdown
# Article Title

**Author:** John Doe | **Date:** 2024-01-15 | **Source:** example.com

> Article description or lead paragraph

---

The full article content converted to clean markdown...
```

### JSON

```json
{
  "url": "https://example.com/article",
  "title": "Article Title",
  "author": "John Doe",
  "date": "2024-01-15",
  "description": "Article description",
  "content": "Plain text content...",
  "content_html": "<p>HTML content...</p>",
  "word_count": 1247,
  "images": [
    {"src": "https://...", "alt": "Image description"}
  ],
  "domain": "example.com",
  "content_hash": "a3f2b8c91d4e",
  "is_paywalled": false
}
```

### Clean HTML

```html
<!DOCTYPE html>
<html>
<head><title>Article Title</title></head>
<body>
<article>
  <h1>Article Title</h1>
  <p>Sanitized HTML with only safe tags...</p>
</article>
</body>
</html>
```

---

## Supported Sites

html-mangler includes optimized extraction for:

| Site | What's extracted |
|------|------------------|
| **GitHub** | README files, issues, discussions |
| **Medium** | Articles with full formatting |
| **Substack** | Newsletter posts |
| **Twitter/X** | Tweet content and threads |
| **Reddit** | Posts and comments |
| **Hacker News** | Stories and discussions |
| **Stack Overflow** | Questions and answers |
| **arXiv** | Paper abstracts and metadata |
| **News sites** | NYT, WaPo, BBC, Guardian, etc. |

Generic extraction works on any site with semantic HTML.

---

## Configuration

```python
HTMLMangler(
    use_browser=False,       # Use Playwright for JS rendering
    browser_timeout=30000,   # Browser timeout (ms)
    remove_chrome=True,      # Remove nav/header/footer
    extract_images=True,     # Extract image metadata
    max_content_size=102400  # Max content size (bytes)
)
```

---

## How It Works

1. **Fetch** — Downloads HTML (or renders with browser)
2. **Strip** — Removes scripts, styles, tracking elements
3. **Identify** — Finds main content container using selectors and heuristics
4. **Clean** — Removes ads, navigation, social buttons
5. **Extract** — Pulls title, author, date, content
6. **Format** — Outputs as markdown, JSON, or clean HTML

---

## Development

```bash
# Clone
git clone https://github.com/Perttulands/html-mangler.git
cd html-mangler

# Install with dev dependencies
pip install -e ".[dev,browser]"

# Run tests
pytest

# Run specific tests
pytest tests/test_extractor.py -v
```

---

## License

MIT License. See [LICENSE](LICENSE) for details.

---

<p align="center">
  <sub>Built for humans who just want the content.</sub>
</p>
