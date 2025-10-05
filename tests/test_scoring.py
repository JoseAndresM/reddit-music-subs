"""Tests for scoring module."""

import pytest

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from scoring import (
    DEFAULT_WEIGHTS,
    ScoreWeights,
    calculate_activity_factor,
    calculate_density,
    calculate_posts_per_day,
    calculate_subscriber_score,
    calculate_subreddit_score,
    create_subreddit_data,
)


class TestCalculateDensity:
    """Tests for calculate_density function."""

    def test_normal_density(self):
        """Test normal density calculation."""
        assert calculate_density(10, 100) == 0.1
        assert calculate_density(50, 100) == 0.5
        assert calculate_density(100, 100) == 1.0

    def test_zero_posts(self):
        """Test with zero posts analyzed."""
        assert calculate_density(10, 0) == 0.0

    def test_zero_hits(self):
        """Test with zero keyword hits."""
        assert calculate_density(0, 100) == 0.0

    def test_high_density(self):
        """Test density greater than 1 (multiple hits per post)."""
        assert calculate_density(150, 100) == 1.5


class TestCalculateSubscriberScore:
    """Tests for calculate_subscriber_score function."""

    def test_zero_subscribers(self):
        """Test with zero subscribers."""
        assert calculate_subscriber_score(0) == 0.0

    def test_small_subreddit(self):
        """Test with small subscriber count."""
        import math
        score = calculate_subscriber_score(100)
        assert score == pytest.approx(math.log10(101), rel=1e-6)

    def test_large_subreddit(self):
        """Test with large subscriber count."""
        import math
        score = calculate_subscriber_score(1_000_000)
        assert score == pytest.approx(math.log10(1_000_001), rel=1e-6)

    def test_logarithmic_scaling(self):
        """Test that score increases logarithmically."""
        score_1k = calculate_subscriber_score(1_000)
        score_10k = calculate_subscriber_score(10_000)
        score_100k = calculate_subscriber_score(100_000)

        # Should be roughly equally spaced on log scale
        diff1 = score_10k - score_1k
        diff2 = score_100k - score_10k
        assert diff1 == pytest.approx(diff2, rel=0.1)


class TestCalculateActivityFactor:
    """Tests for calculate_activity_factor function."""

    def test_no_posts(self):
        """Test with zero posts analyzed."""
        assert calculate_activity_factor(0, 100) == 0.0

    def test_partial_activity(self):
        """Test with partial activity."""
        assert calculate_activity_factor(50, 100) == 0.5

    def test_full_activity(self):
        """Test with full activity (at cap)."""
        assert calculate_activity_factor(100, 100) == 1.0

    def test_capped_activity(self):
        """Test activity capped at 1.0."""
        assert calculate_activity_factor(150, 100) == 1.0

    def test_zero_cap(self):
        """Test with zero cap."""
        assert calculate_activity_factor(50, 0) == 0.0


class TestCalculatePostsPerDay:
    """Tests for calculate_posts_per_day function."""

    def test_normal_rate(self):
        """Test normal post rate calculation."""
        assert calculate_posts_per_day(100, 10) == 10.0
        assert calculate_posts_per_day(30, 30) == 1.0

    def test_zero_days(self):
        """Test with zero days."""
        assert calculate_posts_per_day(100, 0) == 0.0

    def test_negative_days(self):
        """Test with negative days."""
        assert calculate_posts_per_day(100, -10) == 0.0

    def test_fractional_rate(self):
        """Test fractional post rate."""
        assert calculate_posts_per_day(7, 30) == pytest.approx(0.233, rel=0.01)


class TestCalculateSubredditScore:
    """Tests for calculate_subreddit_score function."""

    def test_basic_score(self):
        """Test basic score calculation."""
        score = calculate_subreddit_score(
            keyword_hits=10,
            posts_analyzed=100,
            subscribers=10_000,
            posts_cap=100,
        )

        # Score should be positive
        assert score > 0

        # With full activity (100/100), activity_multiplier = 1.0
        # density = 0.1, sub_score = log10(10001) ≈ 4.0
        # score ≈ 0.1 * 4.0 * 1.0 = 0.4
        assert score == pytest.approx(0.4, rel=0.1)

    def test_zero_activity(self):
        """Test with zero activity."""
        score = calculate_subreddit_score(
            keyword_hits=0,
            posts_analyzed=0,
            subscribers=10_000,
            posts_cap=100,
        )

        # With no activity, activity_multiplier = 0.5 (baseline)
        # density = 0, so score = 0
        assert score == 0.0

    def test_partial_activity(self):
        """Test partial activity affects score."""
        score_low = calculate_subreddit_score(
            keyword_hits=10,
            posts_analyzed=25,
            subscribers=10_000,
            posts_cap=100,
        )

        score_high = calculate_subreddit_score(
            keyword_hits=10,
            posts_analyzed=100,
            subscribers=10_000,
            posts_cap=100,
        )

        # Higher activity should yield higher score
        assert score_high > score_low

    def test_subscriber_impact(self):
        """Test subscriber count impacts score."""
        score_small = calculate_subreddit_score(
            keyword_hits=10,
            posts_analyzed=100,
            subscribers=1_000,
            posts_cap=100,
        )

        score_large = calculate_subreddit_score(
            keyword_hits=10,
            posts_analyzed=100,
            subscribers=100_000,
            posts_cap=100,
        )

        # Larger subreddit should score higher
        assert score_large > score_small

    def test_density_impact(self):
        """Test keyword density impacts score."""
        score_low = calculate_subreddit_score(
            keyword_hits=5,
            posts_analyzed=100,
            subscribers=10_000,
            posts_cap=100,
        )

        score_high = calculate_subreddit_score(
            keyword_hits=50,
            posts_analyzed=100,
            subscribers=10_000,
            posts_cap=100,
        )

        # Higher density should score higher
        assert score_high > score_low

    def test_custom_weights(self):
        """Test custom scoring weights."""
        weights = ScoreWeights(
            density=2.0,
            subscribers=1.0,
            activity=1.0,
        )

        score_default = calculate_subreddit_score(
            keyword_hits=10,
            posts_analyzed=100,
            subscribers=10_000,
            posts_cap=100,
        )

        score_weighted = calculate_subreddit_score(
            keyword_hits=10,
            posts_analyzed=100,
            subscribers=10_000,
            posts_cap=100,
            weights=weights,
        )

        # Weighted score should differ from default
        assert score_weighted != score_default

    def test_baseline_activity_multiplier(self):
        """Test that low activity still gets baseline 0.5 multiplier."""
        score = calculate_subreddit_score(
            keyword_hits=10,
            posts_analyzed=1,  # Very low activity
            subscribers=10_000,
            posts_cap=100,
        )

        # Activity factor = 1/100 = 0.01
        # Activity multiplier = 0.5 + 0.5 * 0.01 = 0.505
        # Score should be > 0 due to baseline
        assert score > 0


class TestCreateSubredditData:
    """Tests for create_subreddit_data function."""

    def test_complete_data(self):
        """Test creating complete subreddit data."""
        data = create_subreddit_data(
            name='testsubreddit',
            title='Test Subreddit',
            subscribers=10_000,
            posts_analyzed=100,
            keyword_hits=25,
            days_window=21,
            posts_cap=200,
            is_nsfw=False,
            is_restricted=False,
        )

        assert data['subreddit'] == 'testsubreddit'
        assert data['title'] == 'Test Subreddit'
        assert data['subscribers'] == 10_000
        assert data['posts_analyzed'] == 100
        assert data['keyword_hits'] == 25
        assert data['score'] > 0
        assert data['posts_per_day'] > 0
        assert data['about_url'] == 'https://www.reddit.com/r/testsubreddit/about'
        assert data['is_nsfw'] is False
        assert data['is_restricted'] is False

    def test_nsfw_and_restricted(self):
        """Test NSFW and restricted flags."""
        data = create_subreddit_data(
            name='nsfw_sub',
            title='NSFW Sub',
            subscribers=5_000,
            posts_analyzed=50,
            keyword_hits=10,
            days_window=14,
            posts_cap=100,
            is_nsfw=True,
            is_restricted=True,
        )

        assert data['is_nsfw'] is True
        assert data['is_restricted'] is True

    def test_posts_per_day_calculation(self):
        """Test posts per day is calculated correctly."""
        data = create_subreddit_data(
            name='test',
            title='Test',
            subscribers=1_000,
            posts_analyzed=42,
            keyword_hits=10,
            days_window=21,
            posts_cap=100,
            is_nsfw=False,
            is_restricted=False,
        )

        # 42 posts / 21 days = 2.0 posts/day
        assert data['posts_per_day'] == 2.0

    def test_score_rounding(self):
        """Test that score is rounded to 4 decimals."""
        data = create_subreddit_data(
            name='test',
            title='Test',
            subscribers=12_345,
            posts_analyzed=67,
            keyword_hits=8,
            days_window=30,
            posts_cap=100,
            is_nsfw=False,
            is_restricted=False,
        )

        # Check score has max 4 decimal places
        score_str = str(data['score'])
        if '.' in score_str:
            decimals = len(score_str.split('.')[1])
            assert decimals <= 4


class TestDefaultWeights:
    """Tests for default weights."""

    def test_default_weights_values(self):
        """Test default weights are all 1.0."""
        assert DEFAULT_WEIGHTS['density'] == 1.0
        assert DEFAULT_WEIGHTS['subscribers'] == 1.0
        assert DEFAULT_WEIGHTS['activity'] == 1.0
