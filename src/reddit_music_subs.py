#!/usr/bin/env python3
"""
Reddit Music Subreddit Discovery Tool

Discovers, scores, and ranks subreddits with high concentration of musicians,
producers, DJs, and audio engineers.
"""

import argparse
import csv
import json
import logging
import os
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Set

import pandas as pd
import praw
from dotenv import load_dotenv
from praw.exceptions import PRAWException
from prawcore.exceptions import (
    Forbidden,
    NotFound,
    RequestException,
    ResponseException,
    TooManyRequests,
)
from tqdm import tqdm

from keywords import count_keyword_matches, get_keyword_set
from scoring import (
    DEFAULT_WEIGHTS,
    ScoreWeights,
    SubredditData,
    create_subreddit_data,
)


# Configure logging
logger = logging.getLogger(__name__)


def setup_logging(debug: bool = False) -> None:
    """Configure logging output."""
    level = logging.DEBUG if debug else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    )


def load_reddit_client() -> praw.Reddit:
    """
    Initialize Reddit API client from environment variables.

    Returns:
        Configured Reddit client

    Raises:
        ValueError: If required environment variables are missing
    """
    load_dotenv()

    client_id = os.getenv('REDDIT_CLIENT_ID')
    client_secret = os.getenv('REDDIT_CLIENT_SECRET')
    user_agent = os.getenv('REDDIT_USER_AGENT')

    if not all([client_id, client_secret, user_agent]):
        raise ValueError(
            "Missing required environment variables. Please set:\n"
            "  REDDIT_CLIENT_ID\n"
            "  REDDIT_CLIENT_SECRET\n"
            "  REDDIT_USER_AGENT\n"
            "in your .env file"
        )

    return praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
    )


def discover_candidate_subreddits(
    reddit: praw.Reddit,
    keywords: List[str],
    seed_subreddits: List[str],
    search_limit: int = 25,
) -> Set[str]:
    """
    Discover candidate subreddits via keyword search.

    Args:
        reddit: Reddit client
        keywords: List of keywords to search
        seed_subreddits: Additional subreddit names to include
        search_limit: Results per keyword search

    Returns:
        Set of unique subreddit names (lowercase)
    """
    candidates: Set[str] = set()

    # Add seed subreddits
    for sub in seed_subreddits:
        candidates.add(sub.lower().strip())

    # Search by keywords
    logger.info(f"Searching Reddit for {len(keywords)} keywords...")

    # Use a subset of most distinctive keywords for search
    search_keywords = [
        "music production", "audio engineer", "home studio", "mixing",
        "mastering", "Ableton", "FL Studio", "Pro Tools", "VST",
        "synthesizer", "modular synth", "DJ", "beatmaker",
    ]

    for keyword in tqdm(search_keywords, desc="Keyword search"):
        try:
            for subreddit in reddit.subreddits.search(keyword, limit=search_limit):
                candidates.add(subreddit.display_name.lower())
            time.sleep(0.5)  # Rate limiting
        except (RequestException, ResponseException) as e:
            logger.warning(f"Search failed for '{keyword}': {e}")
            continue
        except TooManyRequests:
            logger.warning("Rate limited, sleeping 60s...")
            time.sleep(60)
            continue

    logger.info(f"Discovered {len(candidates)} candidate subreddits")
    return candidates


def analyze_subreddit(
    reddit: praw.Reddit,
    subreddit_name: str,
    keyword_pattern: re.Pattern,
    days_window: int,
    posts_cap: int,
    min_subscribers: int,
    weights: ScoreWeights,
) -> SubredditData | None:
    """
    Analyze a single subreddit for relevance.

    Args:
        reddit: Reddit client
        subreddit_name: Name of subreddit to analyze
        keyword_pattern: Compiled keyword regex
        days_window: Number of days to analyze
        posts_cap: Maximum posts to fetch
        min_subscribers: Minimum subscriber threshold
        weights: Scoring weights

    Returns:
        SubredditData if successful, None if skipped/failed
    """
    try:
        subreddit = reddit.subreddit(subreddit_name)

        # Fetch metadata (triggers API call)
        try:
            title = subreddit.title or subreddit_name
            subscribers = subreddit.subscribers or 0
            is_nsfw = subreddit.over18 or False
            description = subreddit.public_description or ""
        except (Forbidden, NotFound):
            logger.debug(f"Skipping {subreddit_name}: private/not found")
            return None

        # Apply minimum subscriber filter
        if subscribers < min_subscribers:
            logger.debug(f"Skipping {subreddit_name}: only {subscribers} subscribers")
            return None

        # Check if restricted
        try:
            subreddit_type = subreddit.subreddit_type
            is_restricted = subreddit_type in ['private', 'restricted', 'employees_only']
        except AttributeError:
            is_restricted = False

        # Count keyword hits in subreddit metadata
        keyword_hits = 0
        keyword_hits += count_keyword_matches(title, keyword_pattern)
        keyword_hits += count_keyword_matches(description, keyword_pattern)

        # Fetch recent posts
        cutoff_date = datetime.utcnow() - timedelta(days=days_window)
        posts_analyzed = 0
        posts = []

        # Try .new() first, fallback to .hot()
        try:
            posts = list(subreddit.new(limit=posts_cap))
        except (Forbidden, NotFound, ResponseException):
            try:
                posts = list(subreddit.hot(limit=posts_cap))
            except (Forbidden, NotFound, ResponseException):
                logger.debug(f"Cannot fetch posts from {subreddit_name}")
                # Still create record with metadata-only hits
                return create_subreddit_data(
                    name=subreddit_name,
                    title=title,
                    subscribers=subscribers,
                    posts_analyzed=0,
                    keyword_hits=keyword_hits,
                    days_window=days_window,
                    posts_cap=posts_cap,
                    is_nsfw=is_nsfw,
                    is_restricted=is_restricted,
                    weights=weights,
                )

        # Analyze posts
        for post in posts:
            post_date = datetime.utcfromtimestamp(post.created_utc)
            if post_date < cutoff_date:
                continue

            posts_analyzed += 1

            # Check title
            keyword_hits += count_keyword_matches(post.title, keyword_pattern)

            # Check selftext (for text posts)
            if hasattr(post, 'selftext') and post.selftext:
                keyword_hits += count_keyword_matches(post.selftext, keyword_pattern)

        return create_subreddit_data(
            name=subreddit_name,
            title=title,
            subscribers=subscribers,
            posts_analyzed=posts_analyzed,
            keyword_hits=keyword_hits,
            days_window=days_window,
            posts_cap=posts_cap,
            is_nsfw=is_nsfw,
            is_restricted=is_restricted,
            weights=weights,
        )

    except TooManyRequests:
        logger.warning(f"Rate limited on {subreddit_name}, sleeping...")
        time.sleep(60)
        return None
    except Exception as e:
        logger.warning(f"Error analyzing {subreddit_name}: {e}")
        return None


def save_results_csv(results: List[SubredditData], output_path: Path) -> None:
    """
    Save results to CSV file.

    Args:
        results: List of subreddit data
        output_path: Output CSV file path
    """
    if not results:
        logger.warning("No results to save")
        return

    fieldnames = [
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

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    logger.info(f"Saved {len(results)} results to {output_path}")


def print_top_results(results: List[SubredditData], top_n: int = 20) -> None:
    """
    Print top N results in a readable table.

    Args:
        results: Sorted list of subreddit data
        top_n: Number of top results to display
    """
    if not results:
        print("No results to display")
        return

    display_results = results[:top_n]

    df = pd.DataFrame(display_results)
    df = df[['subreddit', 'subscribers', 'posts_analyzed', 'keyword_hits', 'score']]

    print(f"\n{'='*80}")
    print(f"TOP {len(display_results)} MUSIC PRODUCTION SUBREDDITS")
    print(f"{'='*80}\n")
    print(df.to_string(index=False))
    print(f"\n{'='*80}\n")


def parse_score_weights(weights_json: str | None) -> ScoreWeights:
    """
    Parse score weights from JSON string.

    Args:
        weights_json: JSON string with weights

    Returns:
        ScoreWeights dictionary

    Raises:
        ValueError: If JSON is invalid
    """
    if not weights_json:
        return DEFAULT_WEIGHTS

    try:
        weights = json.loads(weights_json)
        return ScoreWeights(
            density=weights.get('density', DEFAULT_WEIGHTS['density']),
            subscribers=weights.get('subscribers', DEFAULT_WEIGHTS['subscribers']),
            activity=weights.get('activity', DEFAULT_WEIGHTS['activity']),
        )
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON for --score-weights: {e}")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Discover and rank music production subreddits',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage
  python reddit_music_subs.py --out results.csv

  # Custom parameters
  python reddit_music_subs.py \\
    --days 30 \\
    --posts-cap 250 \\
    --min-subs 5000 \\
    --sleep 0.5 \\
    --out ranked_subs.csv

  # With additional keywords and seed subreddits
  python reddit_music_subs.py \\
    --keywords-file extra_keywords.txt \\
    --seed-subreddits WeAreTheMusicMakers,audioengineering \\
    --out results.csv
        """,
    )

    parser.add_argument(
        '--days',
        type=int,
        default=21,
        help='Number of days to analyze (default: 21)',
    )
    parser.add_argument(
        '--posts-cap',
        type=int,
        default=250,
        help='Maximum posts to fetch per subreddit (default: 250)',
    )
    parser.add_argument(
        '--min-subs',
        type=int,
        default=1000,
        help='Minimum subscriber count (default: 1000)',
    )
    parser.add_argument(
        '--sleep',
        type=float,
        default=0.3,
        help='Sleep duration between subreddit scans in seconds (default: 0.3)',
    )
    parser.add_argument(
        '--keywords-file',
        type=Path,
        help='Path to additional keywords file (.txt or .json)',
    )
    parser.add_argument(
        '--seed-subreddits',
        type=str,
        help='Comma-separated list of seed subreddit names',
    )
    parser.add_argument(
        '--score-weights',
        type=str,
        help='JSON string with custom weights: {"density":1.0,"subscribers":1.0,"activity":1.0}',
    )
    parser.add_argument(
        '--out',
        type=Path,
        default='ranked_music_production_subreddits.csv',
        help='Output CSV file path (default: ranked_music_production_subreddits.csv)',
    )
    parser.add_argument(
        '--lang',
        type=str,
        default='en',
        help='Language filter (currently informational only, default: en)',
    )
    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug logging',
    )

    args = parser.parse_args()

    # Setup
    setup_logging(args.debug)
    logger.info("Starting Reddit Music Subreddit Discovery")

    try:
        # Load Reddit client
        reddit = load_reddit_client()
        logger.info("✓ Connected to Reddit API")

        # Load keywords
        keywords, keyword_pattern = get_keyword_set(args.keywords_file)
        logger.info(f"✓ Loaded {len(keywords)} keywords")

        # Parse seed subreddits
        seed_subs = []
        if args.seed_subreddits:
            seed_subs = [s.strip() for s in args.seed_subreddits.split(',') if s.strip()]
            logger.info(f"✓ Added {len(seed_subs)} seed subreddits")

        # Parse weights
        weights = parse_score_weights(args.score_weights)
        logger.info(f"✓ Scoring weights: {weights}")

        # Discover candidates
        candidates = discover_candidate_subreddits(
            reddit=reddit,
            keywords=keywords,
            seed_subreddits=seed_subs,
            search_limit=25,
        )

        # Analyze each candidate
        logger.info(f"Analyzing {len(candidates)} subreddits...")
        results: List[SubredditData] = []

        for subreddit_name in tqdm(sorted(candidates), desc="Analyzing"):
            result = analyze_subreddit(
                reddit=reddit,
                subreddit_name=subreddit_name,
                keyword_pattern=keyword_pattern,
                days_window=args.days,
                posts_cap=args.posts_cap,
                min_subscribers=args.min_subs,
                weights=weights,
            )

            if result:
                results.append(result)

            # Rate limiting
            time.sleep(args.sleep)

        # Sort by score (descending)
        results.sort(key=lambda x: x['score'], reverse=True)

        # Save results
        save_results_csv(results, args.out)

        # Print top results
        print_top_results(results, top_n=20)

        logger.info(f"✓ Complete! Found {len(results)} relevant subreddits")
        return 0

    except KeyboardInterrupt:
        logger.warning("\nInterrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=args.debug)
        return 1


if __name__ == '__main__':
    sys.exit(main())
