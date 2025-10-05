"""Scoring functions for ranking subreddits."""

import math
from typing import TypedDict


class ScoreWeights(TypedDict):
    """Weights for scoring components."""
    density: float
    subscribers: float
    activity: float


DEFAULT_WEIGHTS: ScoreWeights = {
    'density': 1.0,
    'subscribers': 1.0,
    'activity': 1.0,
}


def calculate_density(keyword_hits: int, posts_analyzed: int) -> float:
    """
    Calculate keyword density.

    Args:
        keyword_hits: Number of keyword matches found
        posts_analyzed: Number of posts analyzed

    Returns:
        Density score (hits per post)
    """
    if posts_analyzed == 0:
        return 0.0

    return keyword_hits / posts_analyzed


def calculate_subscriber_score(subscribers: int) -> float:
    """
    Calculate log-scaled subscriber score.

    Args:
        subscribers: Number of subreddit subscribers

    Returns:
        Log-scaled score
    """
    return math.log10(subscribers + 1)


def calculate_activity_factor(posts_analyzed: int, posts_cap: int) -> float:
    """
    Calculate activity factor based on posts analyzed.

    Args:
        posts_analyzed: Number of posts successfully analyzed
        posts_cap: Maximum posts attempted to fetch

    Returns:
        Activity factor between 0 and 1
    """
    if posts_cap == 0:
        return 0.0

    # Normalize to [0, 1] range
    raw_factor = posts_analyzed / posts_cap
    return min(1.0, raw_factor)


def calculate_posts_per_day(posts_analyzed: int, days_window: int) -> float:
    """
    Estimate posts per day.

    Args:
        posts_analyzed: Number of posts analyzed
        days_window: Number of days in the analysis window

    Returns:
        Estimated posts per day
    """
    if days_window <= 0:
        return 0.0

    return posts_analyzed / days_window


def calculate_subreddit_score(
    keyword_hits: int,
    posts_analyzed: int,
    subscribers: int,
    posts_cap: int,
    weights: ScoreWeights | None = None,
) -> float:
    """
    Calculate overall subreddit relevance score.

    Default formula:
        score = density * log10(subscribers + 1) * (0.5 + 0.5 * activity_factor)

    Where:
        - density = keyword_hits / posts_analyzed
        - activity_factor ∈ [0,1] = min(1, posts_analyzed / posts_cap)

    The activity component uses 0.5 + 0.5*factor to ensure subreddits
    with some activity still get credit (baseline 0.5) while rewarding
    higher activity up to a multiplier of 1.0.

    Args:
        keyword_hits: Number of keyword matches
        posts_analyzed: Number of posts analyzed
        subscribers: Subscriber count
        posts_cap: Maximum posts to analyze (for activity normalization)
        weights: Optional custom weights for score components

    Returns:
        Calculated score (higher is better)
    """
    if weights is None:
        weights = DEFAULT_WEIGHTS

    # Calculate components
    density = calculate_density(keyword_hits, posts_analyzed)
    sub_score = calculate_subscriber_score(subscribers)
    activity_factor = calculate_activity_factor(posts_analyzed, posts_cap)

    # Activity multiplier: 0.5 baseline + 0.5 scaled by activity
    activity_multiplier = 0.5 + 0.5 * activity_factor

    # Apply weights and combine
    score = (
        (density ** weights['density']) *
        (sub_score ** weights['subscribers']) *
        (activity_multiplier ** weights['activity'])
    )

    return score


class SubredditData(TypedDict):
    """Data structure for subreddit analysis results."""
    subreddit: str
    title: str
    subscribers: int
    posts_analyzed: int
    keyword_hits: int
    posts_per_day: float
    score: float
    about_url: str
    is_nsfw: bool
    is_restricted: bool


def create_subreddit_data(
    name: str,
    title: str,
    subscribers: int,
    posts_analyzed: int,
    keyword_hits: int,
    days_window: int,
    posts_cap: int,
    is_nsfw: bool,
    is_restricted: bool,
    weights: ScoreWeights | None = None,
) -> SubredditData:
    """
    Create a complete subreddit data record.

    Args:
        name: Subreddit name (without r/ prefix)
        title: Subreddit title/display name
        subscribers: Number of subscribers
        posts_analyzed: Number of posts successfully analyzed
        keyword_hits: Number of keyword matches found
        days_window: Days in analysis window
        posts_cap: Maximum posts cap
        is_nsfw: Whether subreddit is marked NSFW
        is_restricted: Whether subreddit is restricted
        weights: Optional scoring weights

    Returns:
        Complete SubredditData dictionary
    """
    score = calculate_subreddit_score(
        keyword_hits=keyword_hits,
        posts_analyzed=posts_analyzed,
        subscribers=subscribers,
        posts_cap=posts_cap,
        weights=weights,
    )

    posts_per_day = calculate_posts_per_day(posts_analyzed, days_window)

    return SubredditData(
        subreddit=name,
        title=title,
        subscribers=subscribers,
        posts_analyzed=posts_analyzed,
        keyword_hits=keyword_hits,
        posts_per_day=round(posts_per_day, 2),
        score=round(score, 4),
        about_url=f"https://www.reddit.com/r/{name}/about",
        is_nsfw=is_nsfw,
        is_restricted=is_restricted,
    )
