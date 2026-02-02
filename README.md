# html-mangler

Ruthless HTML content extraction. Extract signal from noise.

## The Problem

Web content is a disaster. Scripts, tracking pixels, nested frameworks, cookie banners, React hydration cruft - it's all noise when you just want the *content*.

Current extractors (readability, newspaper3k, etc.) choke on:
- SPA/hydrated content
- Paywalled article previews
- Script-injected content
- Complex layouts (sidebars, footers embedded in articles)
- Prototyped HTML with template tags

## Installation

```bash
pip install -e .
```

For JavaScript-rendered content (SPAs):
```bash
pip install -e ".[browser]"
playwright install chromium
```

## Usage

### Command Line

```bash
# Extract from URL to markdown
html-mangler process https://example.com/article

# Output as JSON
html-mangler process https://example.com/article --format json

# Use browser for JavaScript-rendered content
html-mangler process https://spa-site.com/page --browser

# Save to file
html-mangler process https://example.com/article -o article.md

# From local HTML file
html-mangler process page.html --format html

# Verbose mode (show stats)
html-mangler process https://example.com/article -v
```

### Python API

```python
from html_mangler import HTMLMangler, to_markdown, to_json

# Create extractor
mangler = HTMLMangler()

# Extract from URL
result = mangler.extract("https://example.com/article")

print(f"Title: {result.title}")
print(f"Author: {result.author}")
print(f"Content: {result.content[:500]}...")

# Convert to markdown
md = to_markdown(result)

# Or JSON
json_data = to_json(result)
```

### Browser Mode for SPAs

```python
from html_mangler import HTMLMangler

# Enable browser mode for JavaScript-rendered content
mangler = HTMLMangler(use_browser=True)
result = mangler.extract("https://spa-site.com/page")
```

### From HTML String

```python
from html_mangler import HTMLMangler

html = """
<html>
<body>
    <article>
        <h1>My Article</h1>
        <p>Content here...</p>
    </article>
</body>
</html>
"""

mangler = HTMLMangler()
result = mangler.extract(html, base_url="https://example.com")
```

## Output Formats

### Markdown (`--format md`)
Clean markdown with optional metadata header:
```markdown
# Article Title

**Author:** John Doe | **Date:** 2024-01-15 | **Source:** https://...

> Article description

---

Article content here...
```

### Clean HTML (`--format html`)
Sanitized HTML with only safe tags:
```html
<!DOCTYPE html>
<html>
<head><title>Article Title</title></head>
<body>
<article>
  <h1>Article Title</h1>
  <p>Content...</p>
</article>
</body>
</html>
```

### JSON (`--format json`)
Structured data:
```json
{
  "url": "https://...",
  "title": "Article Title",
  "author": "John Doe",
  "date": "2024-01-15",
  "content": "...",
  "word_count": 500,
  "images": [...]
}
```

## Extracted Data

- `url` - Source URL
- `title` - Article title
- `author` - Author name (if found)
- `date` - Publication date (if found)
- `description` - Meta description
- `content` - Plain text content
- `content_html` - Cleaned HTML content
- `images` - List of images with src, alt, dimensions
- `domain` - Source domain
- `content_hash` - SHA256 hash of content (first 12 chars)
- `word_count` - Word count
- `is_paywalled` - Paywall detection flag
- `metadata` - Additional OpenGraph/meta data

## Site-Specific Handling

html-mangler has optimized extraction for:
- GitHub READMEs
- Medium articles
- Substack posts
- Twitter/X posts
- Hacker News threads
- arXiv papers
- Reddit posts
- Stack Overflow Q&A
- Major news sites (NYT, WaPo, BBC, Guardian)

## API Reference

### HTMLMangler

```python
HTMLMangler(
    use_browser=False,      # Use Playwright for JS rendering
    browser_timeout=30000,  # Browser timeout in ms
    remove_chrome=True,     # Remove nav/header/footer
    extract_images=True,    # Extract image info
    max_content_size=102400 # Max content size in bytes
)
```

### Formatters

```python
to_markdown(content, include_metadata=True)  # -> str
to_clean_html(content, include_metadata=True)  # -> str
to_json(content, indent=2)  # -> str
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run specific test
pytest tests/test_extractor.py -v
```

## License

MIT
