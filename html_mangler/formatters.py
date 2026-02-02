"""
Output formatters for html-mangler.

Convert ExtractedContent to markdown, clean HTML, or JSON.
"""

import json
import re
from typing import Optional
from dataclasses import asdict

from bs4 import BeautifulSoup, Tag, NavigableString

from .extractor import ExtractedContent


def to_markdown(content: ExtractedContent, include_metadata: bool = True) -> str:
    """
    Convert extracted content to markdown format.

    Args:
        content: ExtractedContent object
        include_metadata: Include title, author, date as header

    Returns:
        Markdown string
    """
    parts = []

    if include_metadata:
        if content.title:
            parts.append(f"# {content.title}\n")

        meta_parts = []
        if content.author:
            meta_parts.append(f"**Author:** {content.author}")
        if content.date:
            meta_parts.append(f"**Date:** {content.date}")
        if content.url:
            meta_parts.append(f"**Source:** {content.url}")

        if meta_parts:
            parts.append(" | ".join(meta_parts))
            parts.append("")

        if content.description:
            parts.append(f"> {content.description}")
            parts.append("")

        parts.append("---\n")

    # Convert HTML to markdown if we have content_html
    if content.content_html:
        md_content = _html_to_markdown(content.content_html)
        parts.append(md_content)
    else:
        parts.append(content.content)

    # Add images section if present
    if content.images:
        parts.append("\n\n---\n")
        parts.append("## Images\n")
        for img in content.images:
            alt = img.alt or "Image"
            parts.append(f"![{alt}]({img.src})")

    return "\n".join(parts)


def to_clean_html(content: ExtractedContent, include_metadata: bool = True) -> str:
    """
    Convert extracted content to clean HTML.

    Args:
        content: ExtractedContent object
        include_metadata: Include title, author, date as header

    Returns:
        Clean HTML string
    """
    parts = ['<!DOCTYPE html>', '<html>', '<head>',
             '<meta charset="UTF-8">',
             f'<title>{_escape_html(content.title)}</title>',
             '</head>', '<body>']

    if include_metadata:
        parts.append('<article>')

        if content.title:
            parts.append(f'<h1>{_escape_html(content.title)}</h1>')

        meta_parts = []
        if content.author:
            meta_parts.append(f'<span class="author">{_escape_html(content.author)}</span>')
        if content.date:
            meta_parts.append(f'<time>{_escape_html(content.date)}</time>')
        if content.url:
            meta_parts.append(f'<a href="{_escape_html(content.url)}" class="source">Source</a>')

        if meta_parts:
            parts.append(f'<header class="meta">{" | ".join(meta_parts)}</header>')

        if content.description:
            parts.append(f'<p class="description"><em>{_escape_html(content.description)}</em></p>')

        parts.append('<hr>')

    # Use cleaned HTML content if available
    if content.content_html:
        clean = _clean_html_content(content.content_html)
        parts.append(f'<div class="content">{clean}</div>')
    else:
        # Convert plain text to paragraphs
        paragraphs = content.content.split('\n\n')
        for para in paragraphs:
            para = para.strip()
            if para:
                parts.append(f'<p>{_escape_html(para)}</p>')

    if include_metadata:
        parts.append('</article>')

    parts.extend(['</body>', '</html>'])

    return '\n'.join(parts)


def to_json(content: ExtractedContent, indent: Optional[int] = 2) -> str:
    """
    Convert extracted content to JSON format.

    Args:
        content: ExtractedContent object
        indent: JSON indentation (None for compact)

    Returns:
        JSON string
    """
    data = asdict(content)

    # Convert images to dicts
    data['images'] = [asdict(img) if hasattr(img, '__dataclass_fields__') else img
                      for img in data.get('images', [])]

    return json.dumps(data, indent=indent, ensure_ascii=False, default=str)


def _html_to_markdown(html: str) -> str:
    """Convert HTML to markdown."""
    soup = BeautifulSoup(html, 'html.parser')
    return _element_to_markdown(soup)


def _element_to_markdown(element) -> str:
    """Recursively convert element to markdown."""
    if isinstance(element, NavigableString):
        text = str(element)
        # Collapse whitespace but preserve single spaces
        text = re.sub(r'\s+', ' ', text)
        return text

    if not isinstance(element, Tag):
        return ""

    tag = element.name
    children_md = ''.join(_element_to_markdown(c) for c in element.children)

    # Handle different tags
    if tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
        level = int(tag[1])
        return f"\n\n{'#' * level} {children_md.strip()}\n\n"

    elif tag == 'p':
        return f"\n\n{children_md.strip()}\n\n"

    elif tag == 'br':
        return "\n"

    elif tag == 'hr':
        return "\n\n---\n\n"

    elif tag == 'strong' or tag == 'b':
        return f"**{children_md}**"

    elif tag == 'em' or tag == 'i':
        return f"*{children_md}*"

    elif tag == 'code':
        return f"`{children_md}`"

    elif tag == 'pre':
        # Check for code block
        code = element.find('code')
        if code:
            lang = ''
            classes = code.get('class', [])
            for cls in classes:
                if cls.startswith('language-'):
                    lang = cls[9:]
                    break
            code_text = code.get_text()
            return f"\n\n```{lang}\n{code_text}\n```\n\n"
        return f"\n\n```\n{children_md}\n```\n\n"

    elif tag == 'blockquote':
        lines = children_md.strip().split('\n')
        quoted = '\n'.join(f"> {line}" for line in lines)
        return f"\n\n{quoted}\n\n"

    elif tag == 'a':
        href = element.get('href', '')
        text = children_md.strip() or href
        if href:
            return f"[{text}]({href})"
        return text

    elif tag == 'img':
        src = element.get('src', '')
        alt = element.get('alt', 'Image')
        if src:
            return f"![{alt}]({src})"
        return ""

    elif tag == 'ul':
        items = []
        for li in element.find_all('li', recursive=False):
            item_text = _element_to_markdown(li).strip()
            items.append(f"- {item_text}")
        return "\n\n" + "\n".join(items) + "\n\n"

    elif tag == 'ol':
        items = []
        for i, li in enumerate(element.find_all('li', recursive=False), 1):
            item_text = _element_to_markdown(li).strip()
            items.append(f"{i}. {item_text}")
        return "\n\n" + "\n".join(items) + "\n\n"

    elif tag == 'li':
        return children_md

    elif tag == 'table':
        return _table_to_markdown(element)

    elif tag in ['div', 'section', 'article', 'main', 'span', 'figure', 'figcaption']:
        return children_md

    elif tag in ['script', 'style', 'nav', 'header', 'footer', 'aside']:
        return ""

    else:
        return children_md


def _table_to_markdown(table: Tag) -> str:
    """Convert HTML table to markdown table."""
    rows = []

    # Get header row
    thead = table.find('thead')
    if thead:
        header_cells = thead.find_all(['th', 'td'])
        if header_cells:
            headers = [c.get_text(strip=True) for c in header_cells]
            rows.append('| ' + ' | '.join(headers) + ' |')
            rows.append('| ' + ' | '.join(['---'] * len(headers)) + ' |')

    # Get body rows
    tbody = table.find('tbody') or table
    for tr in tbody.find_all('tr'):
        cells = tr.find_all(['td', 'th'])
        if cells:
            cell_texts = [c.get_text(strip=True) for c in cells]
            rows.append('| ' + ' | '.join(cell_texts) + ' |')

    if rows:
        return "\n\n" + "\n".join(rows) + "\n\n"
    return ""


def _clean_html_content(html: str) -> str:
    """Clean HTML content, keeping only safe tags."""
    soup = BeautifulSoup(html, 'html.parser')

    # Allowed tags
    allowed_tags = {
        'p', 'br', 'hr',
        'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'strong', 'b', 'em', 'i', 'u', 's', 'strike',
        'code', 'pre', 'blockquote',
        'ul', 'ol', 'li',
        'a', 'img',
        'table', 'thead', 'tbody', 'tr', 'th', 'td',
        'figure', 'figcaption',
        'div', 'span', 'section', 'article',
    }

    # Allowed attributes per tag
    allowed_attrs = {
        'a': ['href', 'title'],
        'img': ['src', 'alt', 'title', 'width', 'height'],
        'td': ['colspan', 'rowspan'],
        'th': ['colspan', 'rowspan'],
    }

    def clean_element(elem):
        if isinstance(elem, NavigableString):
            return str(elem)

        if not isinstance(elem, Tag):
            return ""

        if elem.name not in allowed_tags:
            # Return only text content for disallowed tags
            return elem.get_text()

        # Clean attributes
        tag_allowed = allowed_attrs.get(elem.name, [])
        attrs_to_remove = [a for a in elem.attrs if a not in tag_allowed]
        for attr in attrs_to_remove:
            del elem[attr]

        # Recursively clean children
        for child in list(elem.children):
            if isinstance(child, Tag):
                clean_element(child)

        return str(elem)

    # Clean all elements
    for elem in soup.find_all(True):
        clean_element(elem)

    return str(soup)


def _escape_html(text: str) -> str:
    """Escape HTML special characters."""
    return (text
            .replace('&', '&amp;')
            .replace('<', '&lt;')
            .replace('>', '&gt;')
            .replace('"', '&quot;')
            .replace("'", '&#39;'))
