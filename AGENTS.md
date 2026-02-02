# html.mangler - Mission Brief

## THE PROBLEM

Web content is a disaster. Scripts, tracking pixels, nested frameworks, cookie banners, React hydration cruft - it's all noise when you just want the *content*.

Current extractors (readability, newspaper3k, etc.) choke on:
- SPA/hydrated content
- Paywalled article previews
- Script-injected content
- Complex layouts (sidebars, footers embedded in articles)
- Prototyped HTML with `<template>` tags and slots

## YOUR MISSION

Build **html.mangler** - a ruthless HTML processor that:

1. **Accepts complex HTML** - full pages with scripts, styles, the works
2. **Extracts signal** - the actual content, not the framework garbage
3. **Handles prototypes** - `<template>`, web components, shadow DOM
4. **Outputs clean** - markdown, plain HTML, or structured JSON

## ARCHITECTURE

```
Input: Raw HTML (string or URL)
   ↓
[Script Execution] - optional puppeteer/playwright for SPAs
   ↓
[DOM Analysis] - identify content vs chrome
   ↓
[Content Extraction] - main content, metadata, images
   ↓
[Format Output] - markdown/clean-html/json
```

## REQUIREMENTS

- Python CLI tool: `html-mangler process <url-or-file>`
- Handle JavaScript-rendered content (optional browser mode)
- Extract: title, author, date, main content, images
- Output formats: `--format md|html|json`
- Integration-ready for chaos-ingest pipeline

## EXISTING CONTEXT

Check `/home/chrote/workspace/clawd/tools/chaos-ingest/content_extractor.py` - this is what we currently use. Your tool should be better and replace it.

## DELIVERABLES

1. `html_mangler.py` - main module
2. `cli.py` - CLI interface
3. `README.md` - usage docs
4. Tests for complex HTML cases
5. Integration example with chaos-ingest

## EDGE CASES TO NAIL

- Twitter/X embeds
- GitHub READMEs
- Medium articles (paywall preview)
- Substack posts
- HN comment threads
- arXiv papers
- News sites with ad-heavy layouts

Go wild. Make it robust.
