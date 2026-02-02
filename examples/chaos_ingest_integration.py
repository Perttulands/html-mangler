#!/usr/bin/env python3
"""
Integration example: Using html-mangler with chaos-ingest pipeline.

This shows how to replace the existing content_extractor.py with html-mangler
for improved content extraction.
"""

from dataclasses import dataclass
from typing import Optional

from html_mangler import HTMLMangler, to_json


@dataclass
class IngestResult:
    """Result compatible with chaos-ingest pipeline."""
    url: str
    title: str
    description: str
    content: str
    domain: str
    content_hash: str
    is_paywalled: bool
    error: Optional[str]


def extract_for_ingest(url: str, use_browser: bool = False) -> IngestResult:
    """
    Extract content from URL for chaos-ingest pipeline.

    Drop-in replacement for chaos-ingest content_extractor.extract_content()

    Args:
        url: URL to extract content from
        use_browser: Use browser mode for JavaScript-rendered content

    Returns:
        IngestResult compatible with chaos-ingest pipeline
    """
    mangler = HTMLMangler(
        use_browser=use_browser,
        max_content_size=50 * 1024,  # 50KB limit for ingest
    )

    try:
        result = mangler.extract(url)

        return IngestResult(
            url=result.url,
            title=result.title,
            description=result.description,
            content=result.content,
            domain=result.domain,
            content_hash=result.content_hash,
            is_paywalled=result.is_paywalled,
            error=result.error,
        )
    finally:
        mangler.close()


def batch_extract(urls: list[str], use_browser: bool = False) -> list[IngestResult]:
    """
    Extract content from multiple URLs.

    More efficient than calling extract_for_ingest() in a loop
    as it reuses the HTMLMangler instance.

    Args:
        urls: List of URLs to extract
        use_browser: Use browser mode for JavaScript-rendered content

    Returns:
        List of IngestResult objects
    """
    mangler = HTMLMangler(
        use_browser=use_browser,
        max_content_size=50 * 1024,
    )

    results = []
    try:
        for url in urls:
            result = mangler.extract(url)
            results.append(IngestResult(
                url=result.url,
                title=result.title,
                description=result.description,
                content=result.content,
                domain=result.domain,
                content_hash=result.content_hash,
                is_paywalled=result.is_paywalled,
                error=result.error,
            ))
    finally:
        mangler.close()

    return results


# Example usage
if __name__ == "__main__":
    import sys

    # Test URLs representing edge cases
    test_urls = [
        "https://github.com/anthropics/claude-code",
        "https://news.ycombinator.com/item?id=1",
    ]

    url = sys.argv[1] if len(sys.argv) > 1 else test_urls[0]

    print(f"Extracting: {url}")
    print("-" * 50)

    result = extract_for_ingest(url)

    print(f"Title: {result.title}")
    print(f"Domain: {result.domain}")
    print(f"Description: {result.description[:100]}..." if result.description else "Description: None")
    print(f"Content length: {len(result.content)} chars")
    print(f"Content hash: {result.content_hash}")
    print(f"Paywalled: {result.is_paywalled}")
    print(f"Error: {result.error}")

    print("\n" + "-" * 50)
    print("Content preview:")
    print(result.content[:500] + "..." if len(result.content) > 500 else result.content)
