"""Tests for keywords module."""

import re
import tempfile
from pathlib import Path

import pytest

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from keywords import (
    DEFAULT_KEYWORDS,
    build_keyword_regex,
    count_keyword_matches,
    get_keyword_set,
    load_keywords_from_file,
)


class TestBuildKeywordRegex:
    """Tests for build_keyword_regex function."""

    def test_basic_pattern(self):
        """Test basic regex compilation."""
        pattern = build_keyword_regex(['music', 'audio'])
        assert isinstance(pattern, re.Pattern)

    def test_case_insensitive(self):
        """Test case-insensitive matching."""
        pattern = build_keyword_regex(['Ableton'])
        assert pattern.search('I use ableton live')
        assert pattern.search('ABLETON is great')
        assert pattern.search('Ableton Live')

    def test_plural_matching(self):
        """Test automatic plural handling."""
        pattern = build_keyword_regex(['synthesizer'])

        # Should match both singular and plural
        assert pattern.search('I have a synthesizer')
        assert pattern.search('I have multiple synthesizers')

    def test_word_boundaries(self):
        """Test word boundary matching."""
        pattern = build_keyword_regex(['mix'])

        # Should match 'mix' as a word
        assert pattern.search('I need to mix this track')

        # Should match 'mixes' (plural)
        assert pattern.search('I did three mixes')

    def test_special_characters(self):
        """Test handling of special regex characters."""
        pattern = build_keyword_regex(['C++', 'A.B.C'])

        # Should escape special characters
        assert pattern.search('I code in C++')
        assert pattern.search('Using A.B.C framework')


class TestCountKeywordMatches:
    """Tests for count_keyword_matches function."""

    def test_empty_text(self):
        """Test with empty text."""
        pattern = build_keyword_regex(['music'])
        assert count_keyword_matches('', pattern) == 0
        assert count_keyword_matches(None, pattern) == 0

    def test_no_matches(self):
        """Test text with no matches."""
        pattern = build_keyword_regex(['music'])
        assert count_keyword_matches('this is about cooking', pattern) == 0

    def test_single_match(self):
        """Test single keyword match."""
        pattern = build_keyword_regex(['music'])
        assert count_keyword_matches('I love music production', pattern) == 1

    def test_multiple_matches(self):
        """Test multiple keyword matches."""
        pattern = build_keyword_regex(['music', 'audio'])
        text = 'I love music and audio production'
        assert count_keyword_matches(text, pattern) == 2

    def test_repeated_matches(self):
        """Test repeated keyword matches."""
        pattern = build_keyword_regex(['music'])
        text = 'music music music'
        assert count_keyword_matches(text, pattern) == 3

    def test_plural_counted_separately(self):
        """Test that plurals are counted as separate matches."""
        pattern = build_keyword_regex(['synth'])
        text = 'I have a synth and multiple synths'
        assert count_keyword_matches(text, pattern) == 2


class TestLoadKeywordsFromFile:
    """Tests for load_keywords_from_file function."""

    def test_load_txt_file(self):
        """Test loading from .txt file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write('keyword1\n')
            f.write('keyword2\n')
            f.write('\n')  # Empty line
            f.write('keyword3\n')
            filepath = Path(f.name)

        try:
            keywords = load_keywords_from_file(filepath)
            assert keywords == ['keyword1', 'keyword2', 'keyword3']
        finally:
            filepath.unlink()

    def test_load_json_file(self):
        """Test loading from .json file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write('["keyword1", "keyword2", "keyword3"]')
            filepath = Path(f.name)

        try:
            keywords = load_keywords_from_file(filepath)
            assert keywords == ['keyword1', 'keyword2', 'keyword3']
        finally:
            filepath.unlink()

    def test_file_not_found(self):
        """Test error handling for missing file."""
        with pytest.raises(FileNotFoundError):
            load_keywords_from_file(Path('/nonexistent/file.txt'))

    def test_unsupported_format(self):
        """Test error handling for unsupported format."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            filepath = Path(f.name)

        try:
            with pytest.raises(ValueError, match='Unsupported file format'):
                load_keywords_from_file(filepath)
        finally:
            filepath.unlink()

    def test_invalid_json(self):
        """Test error handling for invalid JSON format."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write('{"not": "an array"}')
            filepath = Path(f.name)

        try:
            with pytest.raises(ValueError, match='array of strings'):
                load_keywords_from_file(filepath)
        finally:
            filepath.unlink()


class TestGetKeywordSet:
    """Tests for get_keyword_set function."""

    def test_default_keywords(self):
        """Test getting default keywords."""
        keywords, pattern = get_keyword_set()

        assert isinstance(keywords, list)
        assert len(keywords) > 0
        assert isinstance(pattern, re.Pattern)

        # Check some expected keywords
        assert 'music production' in keywords
        assert 'Ableton' in keywords

    def test_with_extra_file(self):
        """Test extending with additional keywords."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write('custom1\n')
            f.write('custom2\n')
            filepath = Path(f.name)

        try:
            keywords, pattern = get_keyword_set(filepath)

            assert 'custom1' in keywords
            assert 'custom2' in keywords

            # Should also have defaults
            assert 'music production' in keywords
        finally:
            filepath.unlink()

    def test_duplicate_removal(self):
        """Test that duplicates are removed."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            # Add a keyword that's already in defaults
            f.write('Ableton\n')
            f.write('ableton\n')  # Different case
            filepath = Path(f.name)

        try:
            keywords, _ = get_keyword_set(filepath)

            # Count occurrences (case-insensitive)
            ableton_count = sum(1 for k in keywords if k.lower() == 'ableton')
            assert ableton_count == 1
        finally:
            filepath.unlink()


class TestDefaultKeywords:
    """Tests for default keyword list."""

    def test_contains_key_categories(self):
        """Test that default keywords cover key categories."""
        keywords_lower = [k.lower() for k in DEFAULT_KEYWORDS]

        # Check for DAWs
        assert any('ableton' in k for k in keywords_lower)
        assert any('logic' in k for k in keywords_lower)
        assert any('fl studio' in k for k in keywords_lower)

        # Check for roles
        assert any('audio engineer' in k for k in keywords_lower)
        assert any('music producer' in k for k in keywords_lower)

        # Check for AI music
        assert any('ai music' in k for k in keywords_lower)

        # Check for equipment
        assert any('synthesizer' in k for k in keywords_lower)
        assert any('audio interface' in k for k in keywords_lower)

    def test_no_duplicates(self):
        """Test that default keywords have no case-insensitive duplicates."""
        seen = set()
        for keyword in DEFAULT_KEYWORDS:
            lower = keyword.lower()
            assert lower not in seen, f"Duplicate keyword: {keyword}"
            seen.add(lower)
