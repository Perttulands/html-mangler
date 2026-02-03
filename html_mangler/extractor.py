"""
Core content extraction engine for html-mangler.

Handles DOM analysis, content detection, and extraction from complex HTML.
"""

import hashlib
import re
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse, urljoin

from bs4 import BeautifulSoup, Tag, NavigableString


@dataclass
class ExtractedImage:
    """Extracted image with metadata."""
    src: str
    alt: str = ""
    title: str = ""
    width: Optional[int] = None
    height: Optional[int] = None


@dataclass
class ExtractedContent:
    """Result of content extraction."""
    url: str
    title: str
    author: Optional[str] = None
    date: Optional[str] = None
    description: str = ""
    content: str = ""
    content_html: str = ""
    images: List[ExtractedImage] = field(default_factory=list)
    domain: str = ""
    content_hash: str = ""
    word_count: int = 0
    is_paywalled: bool = False
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class HTMLMangler:
    """
    Ruthless HTML content extractor.

    Extracts meaningful content from complex web pages, handling:
    - SPAs and JavaScript-rendered content (with browser mode)
    - Template tags, web components, slots
    - Paywalled content detection
    - Complex layouts with sidebars and ads
    """

    # Elements to always remove
    REMOVE_TAGS = [
        'script', 'style', 'noscript', 'iframe', 'svg', 'canvas',
        'video', 'audio', 'embed', 'object', 'param', 'source',
        'track', 'map', 'area', 'picture'
    ]

    # Elements that are typically navigation/chrome
    CHROME_TAGS = ['nav', 'header', 'footer', 'aside', 'menu', 'menuitem']

    # Common ad/tracking class patterns
    AD_PATTERNS = re.compile(
        r'(^ad[-_]|[-_]ad[-_]|[-_]ad$|^ads[-_]|[-_]ads[-_]|[-_]ads$|'
        r'advertisement|sponsored|promo(tion)?|banner|sidebar|'
        r'social[-_]?share|share[-_]?button|newsletter|subscribe|'
        r'popup|modal|overlay|cookie|consent|gdpr|'
        r'related[-_]?post|recommended|trending|popular|'
        r'comment(s)?[-_]?(section|form|box)|disqus)',
        re.IGNORECASE
    )

    # Content container selectors (priority order)
    CONTENT_SELECTORS = [
        # Article-specific
        'article[role="main"]',
        'article.post-content',
        'article.article-content',
        'article.entry-content',
        'article',

        # Main content areas
        'main[role="main"]',
        'main',
        '[role="main"]',

        # Common content classes
        '.post-content',
        '.article-content',
        '.entry-content',
        '.content-body',
        '.article-body',
        '.post-body',
        '.story-body',
        '.markdown-body',  # GitHub
        '.readme',

        # Substack
        '.post',
        '.body.markup',

        # Medium
        'article section',

        # Generic
        '#content',
        '#main-content',
        '#article',
        '.content',
        '#main',
    ]

    # Paywall indicators
    PAYWALL_INDICATORS = [
        'subscribe to read',
        'subscription required',
        'sign in to continue',
        'create an account to',
        'premium content',
        'members only',
        'paywall',
        'register to read',
        'already a subscriber',
        'become a member',
        'unlock this article',
        'free trial',
        'start your free',
    ]

    def __init__(
        self,
        use_browser: bool = False,
        browser_timeout: int = 30000,
        remove_chrome: bool = True,
        extract_images: bool = True,
        max_content_size: int = 100 * 1024,  # 100KB default
    ):
        """
        Initialize the HTML mangler.

        Args:
            use_browser: Use Playwright for JavaScript rendering
            browser_timeout: Browser timeout in milliseconds
            remove_chrome: Remove navigation/header/footer elements
            extract_images: Extract image information
            max_content_size: Maximum content size in bytes
        """
        self.use_browser = use_browser
        self.browser_timeout = browser_timeout
        self.remove_chrome = remove_chrome
        self.extract_images = extract_images
        self.max_content_size = max_content_size
        self._browser = None
        self._playwright = None

    def extract(self, source: str, base_url: Optional[str] = None) -> ExtractedContent:
        """
        Extract content from HTML string or URL.

        Args:
            source: HTML string or URL to fetch
            base_url: Base URL for resolving relative links (required if source is HTML)

        Returns:
            ExtractedContent with extracted data
        """
        url = ""
        html = ""

        # Determine if source is URL or HTML
        if source.startswith(('http://', 'https://')):
            url = source
            try:
                html = self._fetch(url)
            except Exception as e:
                return ExtractedContent(
                    url=url,
                    title="",
                    domain=self._get_domain(url),
                    error=f"Fetch error: {str(e)}"
                )
        else:
            html = source
            url = base_url or ""

        if not html:
            return ExtractedContent(
                url=url,
                title="",
                domain=self._get_domain(url),
                error="Empty HTML"
            )

        return self._extract_from_html(html, url)

    def _fetch(self, url: str) -> str:
        """Fetch HTML from URL, optionally using browser."""
        if self.use_browser:
            return self._fetch_with_browser(url)
        return self._fetch_with_httpx(url)

    def _fetch_with_httpx(self, url: str) -> str:
        """Fetch URL with httpx."""
        import httpx

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }

        with httpx.Client(timeout=30, follow_redirects=True) as client:
            response = client.get(url, headers=headers)
            response.raise_for_status()
            return response.text

    def _fetch_with_browser(self, url: str) -> str:
        """Fetch URL with Playwright browser for JS-rendered content."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise ImportError(
                "Playwright is required for browser mode. "
                "Install with: pip install playwright && playwright install chromium"
            )

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.goto(url, timeout=self.browser_timeout, wait_until='networkidle')
                # Wait a bit for any late JS
                page.wait_for_timeout(1000)
                html = page.content()
                return html
            finally:
                browser.close()

    def _extract_from_html(self, html: str, url: str) -> ExtractedContent:
        """Extract content from HTML string."""
        soup = BeautifulSoup(html, 'html.parser')
        domain = self._get_domain(url)

        # Apply site-specific preprocessing
        self._preprocess_site(soup, domain)

        # Extract metadata first (before cleaning)
        title = self._extract_title(soup)
        author = self._extract_author(soup)
        date = self._extract_date(soup)
        description = self._extract_description(soup)
        metadata = self._extract_metadata(soup)

        # Check for paywall
        is_paywalled = self._detect_paywall(html, soup)

        # Clean the DOM
        self._clean_dom(soup)

        # Find main content
        content_element = self._find_content_element(soup, domain)

        # Extract images before text extraction
        images = []
        if self.extract_images and content_element:
            images = self._extract_images(content_element, url)

        # Extract text content
        if content_element:
            content_html = str(content_element)
            content = self._element_to_text(content_element)
        else:
            body = soup.find('body')
            content_html = str(body) if body else ""
            content = self._element_to_text(body) if body else ""

        # Apply site-specific post-processing
        content = self._postprocess_content(content, domain)

        # Truncate if needed
        if len(content) > self.max_content_size:
            content = content[:self.max_content_size] + '\n\n[Content truncated...]'

        # Calculate stats
        word_count = len(content.split())
        content_hash = hashlib.sha256(content.encode()).hexdigest()[:12]

        return ExtractedContent(
            url=url,
            title=title,
            author=author,
            date=date,
            description=description,
            content=content,
            content_html=content_html,
            images=images,
            domain=domain,
            content_hash=content_hash,
            word_count=word_count,
            is_paywalled=is_paywalled,
            metadata=metadata,
        )

    def _get_domain(self, url: str) -> str:
        """Extract domain from URL."""
        if not url:
            return ""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except Exception:
            return ""

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title with fallbacks."""
        # Try structured data first
        for prop in ['og:title', 'twitter:title']:
            meta = soup.find('meta', property=prop) or soup.find('meta', attrs={'name': prop})
            if meta and meta.get('content'):
                return meta['content'].strip()

        # Try h1
        h1 = soup.find('h1')
        if h1:
            text = h1.get_text(strip=True)
            if text and len(text) < 200:
                return text

        # Try title tag
        title = soup.find('title')
        if title and title.string:
            # Clean up common title patterns
            text = title.string.strip()
            # Remove site name suffixes
            for sep in [' | ', ' - ', ' :: ', ' — ', ' · ']:
                if sep in text:
                    parts = text.split(sep)
                    if len(parts[0]) > 10:  # Keep if first part is substantial
                        return parts[0].strip()
            return text

        return ""

    def _extract_author(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract author information."""
        # Meta tags
        for prop in ['author', 'article:author', 'og:article:author']:
            meta = soup.find('meta', attrs={'name': prop}) or soup.find('meta', property=prop)
            if meta and meta.get('content'):
                return meta['content'].strip()

        # Schema.org
        author_elem = soup.find(attrs={'itemprop': 'author'})
        if author_elem:
            name = author_elem.find(attrs={'itemprop': 'name'})
            if name:
                return name.get_text(strip=True)
            return author_elem.get_text(strip=True)

        # Common author classes
        for selector in ['.author', '.byline', '.author-name', '[rel="author"]']:
            elem = soup.select_one(selector)
            if elem:
                text = elem.get_text(strip=True)
                # Clean up "By Author Name" patterns
                text = re.sub(r'^by\s+', '', text, flags=re.IGNORECASE)
                if text and len(text) < 100:
                    return text

        return None

    def _extract_date(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract publication date."""
        # Meta tags
        for prop in ['article:published_time', 'og:article:published_time',
                     'date', 'pubdate', 'datePublished']:
            meta = soup.find('meta', attrs={'name': prop}) or soup.find('meta', property=prop)
            if meta and meta.get('content'):
                return meta['content'].strip()

        # Schema.org
        for prop in ['datePublished', 'dateCreated']:
            elem = soup.find(attrs={'itemprop': prop})
            if elem:
                return elem.get('content') or elem.get('datetime') or elem.get_text(strip=True)

        # Time elements
        time_elem = soup.find('time')
        if time_elem:
            return time_elem.get('datetime') or time_elem.get_text(strip=True)

        return None

    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract page description."""
        for prop in ['og:description', 'twitter:description', 'description']:
            meta = soup.find('meta', property=prop) or soup.find('meta', attrs={'name': prop})
            if meta and meta.get('content'):
                return meta['content'].strip()
        return ""

    def _extract_metadata(self, soup: BeautifulSoup) -> Dict[str, Any]:
        """Extract additional metadata."""
        metadata = {}

        # Extract all og: and twitter: meta tags
        for meta in soup.find_all('meta'):
            prop = meta.get('property') or meta.get('name') or ''
            content = meta.get('content')
            if content and (prop.startswith('og:') or prop.startswith('twitter:')):
                metadata[prop] = content

        # Extract canonical URL
        canonical = soup.find('link', rel='canonical')
        if canonical and canonical.get('href'):
            metadata['canonical_url'] = canonical['href']

        # Extract language
        html_tag = soup.find('html')
        if html_tag and html_tag.get('lang'):
            metadata['language'] = html_tag['lang']

        return metadata

    def _detect_paywall(self, html: str, soup: BeautifulSoup) -> bool:
        """Detect if content is paywalled."""
        html_lower = html.lower()

        # Check for paywall indicators
        for indicator in self.PAYWALL_INDICATORS:
            if indicator in html_lower:
                return True

        # Check for paywall-specific elements
        paywall_selectors = [
            '.paywall', '#paywall', '[class*="paywall"]',
            '.subscriber-only', '.premium-content',
            '[class*="subscribe"]', '[class*="membership"]'
        ]
        for selector in paywall_selectors:
            if soup.select_one(selector):
                return True

        return False

    def _clean_dom(self, soup: BeautifulSoup) -> None:
        """Remove unwanted elements from DOM."""
        # Remove scripts, styles, etc.
        for tag in self.REMOVE_TAGS:
            for elem in soup.find_all(tag):
                elem.decompose()

        # Remove chrome elements if configured
        if self.remove_chrome:
            for tag in self.CHROME_TAGS:
                for elem in soup.find_all(tag):
                    elem.decompose()

        # Remove elements with ad-like classes/ids
        for elem in list(soup.find_all(True)):
            if not isinstance(elem, Tag):
                continue
            if elem.attrs is None:
                continue
            classes = ' '.join(elem.get('class', []) or [])
            elem_id = elem.get('id', '') or ''
            combined = f"{classes} {elem_id}"
            if self.AD_PATTERNS.search(combined):
                elem.decompose()

        # Remove hidden elements
        for elem in soup.find_all(style=re.compile(r'display\s*:\s*none', re.I)):
            elem.decompose()
        for elem in soup.find_all(attrs={'hidden': True}):
            elem.decompose()
        for elem in soup.find_all(attrs={'aria-hidden': 'true'}):
            elem.decompose()

        # Remove empty elements (but keep br, hr, img)
        keep_empty = {'br', 'hr', 'img', 'input', 'meta', 'link'}
        for elem in soup.find_all(True):
            if isinstance(elem, Tag) and elem.name not in keep_empty:
                if not elem.get_text(strip=True) and not elem.find_all(['img', 'video', 'audio']):
                    elem.decompose()

    def _find_content_element(self, soup: BeautifulSoup, domain: str) -> Optional[Tag]:
        """Find the main content element."""
        # Try site-specific selectors first
        site_selector = self._get_site_selector(domain)
        if site_selector:
            elem = soup.select_one(site_selector)
            if elem:
                return elem

        # Try common content selectors
        for selector in self.CONTENT_SELECTORS:
            elem = soup.select_one(selector)
            if elem and self._is_substantial(elem):
                return elem

        # Fall back to largest text block
        return self._find_largest_content_block(soup)

    def _get_site_selector(self, domain: str) -> Optional[str]:
        """Get site-specific content selector."""
        selectors = {
            'github.com': '.markdown-body',
            'medium.com': 'article section',
            'substack.com': '.body.markup, .post',
            'twitter.com': '[data-testid="tweetText"]',
            'x.com': '[data-testid="tweetText"]',
            'news.ycombinator.com': '.fatitem, .comment-tree',
            'arxiv.org': '.leftcolumn',
            'reddit.com': '[data-test-id="post-content"]',
            'old.reddit.com': '.expando .usertext-body',
            'stackoverflow.com': '.question, .answer',
            'nytimes.com': 'article section[name="articleBody"]',
            'washingtonpost.com': '.article-body',
            'bbc.com': 'article',
            'theguardian.com': '.article-body-commercial-selector',
        }
        return selectors.get(domain)

    def _is_substantial(self, elem: Tag) -> bool:
        """Check if element has substantial content."""
        text = elem.get_text(strip=True)
        word_count = len(text.split())
        return word_count > 50  # At least 50 words

    def _find_largest_content_block(self, soup: BeautifulSoup) -> Optional[Tag]:
        """Find the element with the most text content."""
        best_elem = None
        best_score = 0

        for elem in soup.find_all(['div', 'section', 'article', 'main']):
            if not isinstance(elem, Tag):
                continue

            # Calculate content score
            text = elem.get_text(strip=True)
            word_count = len(text.split())

            # Penalize elements with too many links (likely navigation)
            links = elem.find_all('a')
            link_text = sum(len(a.get_text(strip=True).split()) for a in links)
            link_ratio = link_text / max(word_count, 1)

            if link_ratio > 0.5:  # More than 50% links
                continue

            # Score based on word count and paragraph density
            paragraphs = elem.find_all('p')
            para_score = len(paragraphs) * 10

            score = word_count + para_score

            if score > best_score:
                best_score = score
                best_elem = elem

        return best_elem

    def _element_to_text(self, elem: Optional[Tag]) -> str:
        """Convert element to clean text."""
        if not elem:
            return ""

        # Get text with proper spacing
        lines = []
        for child in elem.descendants:
            if isinstance(child, NavigableString):
                text = str(child).strip()
                if text:
                    lines.append(text)
            elif isinstance(child, Tag):
                # Add line breaks for block elements
                if child.name in ['p', 'div', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                                  'li', 'tr', 'blockquote', 'pre']:
                    lines.append('\n')

        text = ' '.join(lines)

        # Clean up whitespace
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n[ \t]+', '\n', text)
        text = re.sub(r'[ \t]+\n', '\n', text)
        text = re.sub(r'\n{3,}', '\n\n', text)

        return text.strip()

    def _extract_images(self, elem: Tag, base_url: str) -> List[ExtractedImage]:
        """Extract images from element."""
        images = []
        seen_srcs = set()

        for img in elem.find_all('img'):
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
            if not src:
                continue

            # Resolve relative URLs
            if base_url and not src.startswith(('http://', 'https://', 'data:')):
                src = urljoin(base_url, src)

            # Skip duplicates and tiny images (likely icons)
            if src in seen_srcs:
                continue
            seen_srcs.add(src)

            # Skip base64 data URLs for icons
            if src.startswith('data:') and len(src) < 1000:
                continue

            width = img.get('width')
            height = img.get('height')

            images.append(ExtractedImage(
                src=src,
                alt=img.get('alt', ''),
                title=img.get('title', ''),
                width=int(width) if width and width.isdigit() else None,
                height=int(height) if height and height.isdigit() else None,
            ))

        return images

    def _preprocess_site(self, soup: BeautifulSoup, domain: str) -> None:
        """Apply site-specific preprocessing."""
        if domain in ('github.com',):
            # Remove GitHub navigation and file browser
            for selector in ['.js-header-wrapper', '.repohead', '.file-navigation',
                           '.Box-header', '.commit-tease', '.pagehead']:
                for elem in soup.select(selector):
                    elem.decompose()

        elif domain == 'news.ycombinator.com':
            # Keep only the main content
            for selector in ['.pagetop', '.hnmore']:
                for elem in soup.select(selector):
                    elem.decompose()

        elif domain in ('twitter.com', 'x.com'):
            # Remove Twitter chrome
            for selector in ['[data-testid="sidebarColumn"]', '[role="banner"]']:
                for elem in soup.select(selector):
                    elem.decompose()

    def _postprocess_content(self, content: str, domain: str) -> str:
        """Apply site-specific post-processing to content."""
        # Common noise patterns
        noise_patterns = [
            r'Skip to content\s*',
            r'You signed (in|out) with another tab or window\.[^.]*\.',
            r'Reload to refresh your session\.',
            r'Notifications\s*Fork\s*Star\s*',
            r'©\s*\d{4}.*?(?:All rights reserved|Inc\.|LLC\.?)',
            r'Terms of Service\s*\|?\s*Privacy Policy',
            r'Cookie (Settings|Preferences|Policy)',
        ]

        for pattern in noise_patterns:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)

        # Clean up whitespace
        content = re.sub(r'\n{3,}', '\n\n', content)
        content = content.strip()

        return content

    def close(self) -> None:
        """Clean up resources."""
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()
