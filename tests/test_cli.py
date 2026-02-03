"""
Tests for the CLI interface.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.fixture
def sample_html_file(tmp_path):
    """Create a sample HTML file for testing."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Test Article</title>
        <meta name="author" content="Test Author">
    </head>
    <body>
        <article>
            <h1>Test Article</h1>
            <p>This is test content with enough words to be substantial.</p>
            <p>More paragraphs to ensure the content is extracted properly.</p>
        </article>
    </body>
    </html>
    """
    file_path = tmp_path / "test.html"
    file_path.write_text(html)
    return file_path


class TestCLIHelp:
    """Test CLI help and version."""

    def test_help(self):
        """Test --help flag."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "--help"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert "html-mangler" in result.stdout
        assert "process" in result.stdout

    def test_version(self):
        """Test --version flag."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "--version"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert "0.1.0" in result.stdout

    def test_process_help(self):
        """Test process subcommand help."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", "--help"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert "--format" in result.stdout
        assert "--browser" in result.stdout


class TestCLIProcess:
    """Test CLI process command."""

    def test_process_file_markdown(self, sample_html_file):
        """Test processing a file to markdown."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", str(sample_html_file)],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert "Test Article" in result.stdout
        assert "test content" in result.stdout

    def test_process_file_json(self, sample_html_file):
        """Test processing a file to JSON."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", str(sample_html_file), "--format", "json"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["title"] == "Test Article"
        assert "test content" in data["content"]

    def test_process_file_html(self, sample_html_file):
        """Test processing a file to clean HTML."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", str(sample_html_file), "--format", "html"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert "<!DOCTYPE html>" in result.stdout
        assert "<h1>Test Article</h1>" in result.stdout

    def test_process_file_output(self, sample_html_file, tmp_path):
        """Test processing to output file."""
        output_file = tmp_path / "output.md"
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", str(sample_html_file), "-o", str(output_file)],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert output_file.exists()
        content = output_file.read_text()
        assert "Test Article" in content

    def test_process_nonexistent_file(self):
        """Test error handling for nonexistent file."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", "/nonexistent/file.html"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 1
        assert "not found" in result.stderr.lower() or "error" in result.stderr.lower()

    def test_process_verbose(self, sample_html_file):
        """Test verbose output."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", str(sample_html_file), "-v"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        assert "Stats" in result.stderr
        assert "Word count" in result.stderr

    def test_process_no_metadata(self, sample_html_file):
        """Test --no-metadata flag."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", str(sample_html_file), "--no-metadata"],
            capture_output=True,
            text=True
        )
        assert result.returncode == 0
        # Should not have the metadata header
        assert "**Author:**" not in result.stdout
        # But should still have content
        assert "test content" in result.stdout


class TestCLIURLProcessing:
    """Test CLI with actual URLs (integration tests)."""

    @pytest.mark.slow
    def test_process_url(self):
        """Test processing a URL."""
        result = subprocess.run(
            [sys.executable, "-m", "html_mangler.cli", "process", "https://example.com", "--format", "json"],
            capture_output=True,
            text=True,
            timeout=30
        )
        assert result.returncode == 0
        data = json.loads(result.stdout)
        assert data["domain"] == "example.com"
        assert "Example Domain" in data["title"]
