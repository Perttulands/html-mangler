"""
html-mangler: Ruthless HTML content extraction

A robust HTML processor that extracts meaningful content from complex web pages,
handling SPAs, templates, paywalls, and modern web cruft.
"""

from .extractor import HTMLMangler, ExtractedContent
from .formatters import to_markdown, to_clean_html, to_json

__version__ = "0.1.0"
__all__ = ["HTMLMangler", "ExtractedContent", "to_markdown", "to_clean_html", "to_json"]
