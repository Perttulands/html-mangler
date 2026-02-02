#!/usr/bin/env python3
"""
Command-line interface for html-mangler.

Usage:
    html-mangler process <url-or-file> [--format md|html|json] [--browser] [--output FILE]
    html-mangler --help
"""

import argparse
import sys
from pathlib import Path

from .extractor import HTMLMangler
from .formatters import to_markdown, to_clean_html, to_json


def main():
    parser = argparse.ArgumentParser(
        prog='html-mangler',
        description='Ruthless HTML content extraction - extract signal from noise'
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Process command
    process_parser = subparsers.add_parser(
        'process',
        help='Process a URL or HTML file'
    )
    process_parser.add_argument(
        'source',
        help='URL or path to HTML file'
    )
    process_parser.add_argument(
        '-f', '--format',
        choices=['md', 'markdown', 'html', 'json'],
        default='md',
        help='Output format (default: md)'
    )
    process_parser.add_argument(
        '-b', '--browser',
        action='store_true',
        help='Use browser for JavaScript-rendered content'
    )
    process_parser.add_argument(
        '-o', '--output',
        type=str,
        help='Output file (default: stdout)'
    )
    process_parser.add_argument(
        '--no-metadata',
        action='store_true',
        help='Exclude metadata from output'
    )
    process_parser.add_argument(
        '--no-images',
        action='store_true',
        help='Skip image extraction'
    )
    process_parser.add_argument(
        '--max-size',
        type=int,
        default=100,
        help='Maximum content size in KB (default: 100)'
    )
    process_parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Verbose output (show stats)'
    )

    # Version
    parser.add_argument(
        '--version',
        action='version',
        version='html-mangler 0.1.0'
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == 'process':
        run_process(args)


def run_process(args):
    """Run the process command."""
    # Determine if source is file or URL
    source = args.source
    base_url = None

    if not source.startswith(('http://', 'https://')):
        # Assume it's a file
        path = Path(source)
        if not path.exists():
            print(f"Error: File not found: {source}", file=sys.stderr)
            sys.exit(1)

        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            source = f.read()
        base_url = f"file://{path.absolute()}"

    # Create extractor
    mangler = HTMLMangler(
        use_browser=args.browser,
        extract_images=not args.no_images,
        max_content_size=args.max_size * 1024,
    )

    try:
        # Extract content
        result = mangler.extract(source, base_url)

        if result.error:
            print(f"Error: {result.error}", file=sys.stderr)
            sys.exit(1)

        # Format output
        fmt = args.format.lower()
        include_meta = not args.no_metadata

        if fmt in ('md', 'markdown'):
            output = to_markdown(result, include_metadata=include_meta)
        elif fmt == 'html':
            output = to_clean_html(result, include_metadata=include_meta)
        elif fmt == 'json':
            output = to_json(result)
        else:
            output = to_markdown(result, include_metadata=include_meta)

        # Write output
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output)
            if args.verbose:
                print(f"Wrote {len(output)} bytes to {args.output}", file=sys.stderr)
        else:
            print(output)

        # Verbose stats
        if args.verbose:
            print(f"\n--- Stats ---", file=sys.stderr)
            print(f"Title: {result.title}", file=sys.stderr)
            print(f"Author: {result.author or 'Unknown'}", file=sys.stderr)
            print(f"Date: {result.date or 'Unknown'}", file=sys.stderr)
            print(f"Word count: {result.word_count}", file=sys.stderr)
            print(f"Images: {len(result.images)}", file=sys.stderr)
            print(f"Paywalled: {result.is_paywalled}", file=sys.stderr)
            print(f"Content hash: {result.content_hash}", file=sys.stderr)

    finally:
        mangler.close()


def cli_entry():
    """Entry point for setuptools."""
    main()


if __name__ == '__main__':
    main()
