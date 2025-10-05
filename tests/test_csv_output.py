"""Tests for CSV output functionality."""

import csv
import tempfile
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from scoring import SubredditData


def test_csv_writing():
    """Test writing subreddit data to CSV."""
    from reddit_music_subs import save_results_csv

    test_data: list[SubredditData] = [
        {
            'subreddit': 'testsubreddit1',
            'title': 'Test Subreddit 1',
            'subscribers': 10000,
            'posts_analyzed': 100,
            'keyword_hits': 25,
            'posts_per_day': 4.76,
            'score': 1.2345,
            'about_url': 'https://www.reddit.com/r/testsubreddit1/about',
            'is_nsfw': False,
            'is_restricted': False,
        },
        {
            'subreddit': 'testsubreddit2',
            'title': 'Test Subreddit 2',
            'subscribers': 50000,
            'posts_analyzed': 150,
            'keyword_hits': 75,
            'posts_per_day': 7.14,
            'score': 2.5678,
            'about_url': 'https://www.reddit.com/r/testsubreddit2/about',
            'is_nsfw': True,
            'is_restricted': False,
        },
    ]

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        output_path = Path(f.name)

    try:
        save_results_csv(test_data, output_path)

        # Verify file exists and has correct content
        assert output_path.exists()

        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 2

        # Check first row
        assert rows[0]['subreddit'] == 'testsubreddit1'
        assert rows[0]['title'] == 'Test Subreddit 1'
        assert rows[0]['subscribers'] == '10000'
        assert rows[0]['posts_analyzed'] == '100'
        assert rows[0]['keyword_hits'] == '25'
        assert rows[0]['score'] == '1.2345'
        assert rows[0]['is_nsfw'] == 'False'

        # Check second row
        assert rows[1]['subreddit'] == 'testsubreddit2'
        assert rows[1]['is_nsfw'] == 'True'

    finally:
        output_path.unlink()


def test_csv_column_order():
    """Test that CSV columns are in the correct order."""
    from reddit_music_subs import save_results_csv

    test_data: list[SubredditData] = [
        {
            'subreddit': 'test',
            'title': 'Test',
            'subscribers': 1000,
            'posts_analyzed': 50,
            'keyword_hits': 10,
            'posts_per_day': 2.38,
            'score': 0.5,
            'about_url': 'https://www.reddit.com/r/test/about',
            'is_nsfw': False,
            'is_restricted': False,
        },
    ]

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        output_path = Path(f.name)

    try:
        save_results_csv(test_data, output_path)

        with open(output_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            header = next(reader)

        expected_columns = [
            'subreddit',
            'title',
            'subscribers',
            'posts_analyzed',
            'keyword_hits',
            'posts_per_day',
            'score',
            'about_url',
            'is_nsfw',
            'is_restricted',
        ]

        assert header == expected_columns

    finally:
        output_path.unlink()


def test_empty_results():
    """Test handling of empty results."""
    from reddit_music_subs import save_results_csv

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        output_path = Path(f.name)

    try:
        save_results_csv([], output_path)

        # File should not be created or should be empty
        # (implementation chooses not to create file)
        if output_path.exists():
            with open(output_path, 'r') as f:
                content = f.read()
            assert content == ''

    finally:
        if output_path.exists():
            output_path.unlink()
