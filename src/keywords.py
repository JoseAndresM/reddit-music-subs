"""Keyword management for subreddit discovery."""

import json
import re
from pathlib import Path
from typing import List, Set


DEFAULT_KEYWORDS = [
    # Core roles & actions
    "music producer", "audio engineer", "mixing engineer", "mastering engineer",
    "recording engineer", "sound designer", "beatmaker", "composer", "dj", "dj set",

    # Studios & workflow
    "music production", "home studio", "recording studio", "mixing studio",
    "mastering studio", "vocal booth", "studio monitors", "room treatment",
    "acoustic treatment", "audio interface", "midi keyboard", "patchbay",
    "outboard gear",

    # DAWs
    "Ableton", "Ableton Live", "Logic Pro", "FL Studio", "Pro Tools", "Cubase",
    "Studio One", "Reason", "Reaper", "Bitwig",

    # Plugins & tools
    "VST plugin", "AU plugin", "AAX plugin", "Kontakt", "Omnisphere", "Serum",
    "Massive X", "FabFilter", "iZotope", "Waves Audio", "UAD", "Slate Digital",
    "Soundtoys", "Valhalla", "Arturia", "Native Instruments",

    # Recording & mixing
    "mic preamp", "condenser mic", "dynamic mic", "ribbon mic", "DI box",
    "gain staging", "bus compression", "parallel compression", "sidechain",
    "reamping", "phase alignment", "de-esser",

    # Synthesis & modular
    "synthesizer", "analog synth", "modular synth", "eurorack", "cv gate",
    "sequencer", "envelope", "lfo", "oscillator", "filter cutoff",

    # DJ & performance
    "CDJ", "DJM mixer", "Traktor", "Rekordbox", "Serato", "DVS",

    # Sampling & design
    "sampling", "resampling", "granular", "wavetable", "drum machine", "808",
    "909", "sampler", "Akai MPC", "Elektron Octatrack",

    # AI music
    "AI music", "generative music", "stem separation", "vocal remover",
    "source separation", "Suno", "Udio", "MusicLM", "Riffusion",
]


def build_keyword_regex(keywords: List[str]) -> re.Pattern:
    """
    Build a case-insensitive regex pattern from keywords.

    Handles plural/singular variants automatically by making 's' optional
    at word boundaries.

    Args:
        keywords: List of keyword strings

    Returns:
        Compiled regex pattern
    """
    # Escape special regex characters in keywords
    escaped = [re.escape(kw) for kw in keywords]

    # Add optional 's' at the end of each keyword for plural matching
    # Use word boundaries to avoid partial matches
    patterns = [rf'\b{kw}s?\b' for kw in escaped]

    # Join with OR operator
    combined = '|'.join(patterns)

    return re.compile(combined, re.IGNORECASE)


def load_keywords_from_file(filepath: Path) -> List[str]:
    """
    Load additional keywords from a file.

    Supports:
    - Plain text files (.txt): one keyword per line
    - JSON files (.json): array of strings

    Args:
        filepath: Path to keywords file

    Returns:
        List of keyword strings

    Raises:
        ValueError: If file format is unsupported
        FileNotFoundError: If file doesn't exist
    """
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"Keywords file not found: {filepath}")

    if filepath.suffix == '.txt':
        with open(filepath, 'r', encoding='utf-8') as f:
            return [line.strip() for line in f if line.strip()]

    elif filepath.suffix == '.json':
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if not isinstance(data, list):
                raise ValueError("JSON file must contain an array of strings")
            return [str(kw) for kw in data]

    else:
        raise ValueError(f"Unsupported file format: {filepath.suffix}. Use .txt or .json")


def get_keyword_set(extra_file: Path | None = None) -> tuple[List[str], re.Pattern]:
    """
    Get the complete keyword list and compiled regex.

    Args:
        extra_file: Optional path to additional keywords file

    Returns:
        Tuple of (keyword list, compiled regex pattern)
    """
    keywords = DEFAULT_KEYWORDS.copy()

    if extra_file:
        extra_keywords = load_keywords_from_file(extra_file)
        keywords.extend(extra_keywords)

    # Remove duplicates while preserving order
    seen: Set[str] = set()
    unique_keywords = []
    for kw in keywords:
        kw_lower = kw.lower()
        if kw_lower not in seen:
            seen.add(kw_lower)
            unique_keywords.append(kw)

    regex = build_keyword_regex(unique_keywords)

    return unique_keywords, regex


def count_keyword_matches(text: str, pattern: re.Pattern) -> int:
    """
    Count keyword matches in text.

    Args:
        text: Text to search
        pattern: Compiled regex pattern

    Returns:
        Number of matches found
    """
    if not text:
        return 0

    matches = pattern.findall(text)
    return len(matches)
