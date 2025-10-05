# Reddit Music Subreddit Discovery Tool

A production-ready Python tool that discovers, scores, and ranks subreddits with high concentrations of musicians, producers, DJs, and audio engineers. Built to identify the best communities for sharing music production surveys and engaging with the audio community.

## Features

- **Automated Discovery**: Searches Reddit using 80+ music production keywords
- **Smart Scoring**: Ranks subreddits by keyword density, subscriber count, and activity level
- **Configurable**: Customizable scoring weights, keyword lists, and search parameters
- **Robust**: Handles rate limits, retries, and API errors gracefully
- **CSV Export**: Saves ranked results with full metadata for analysis
- **Transparent**: Shows scoring methodology and provides detailed logging

## Quick Start

### Prerequisites

- Python 3.10 or higher
- Reddit API credentials (free)

### Installation

```bash
# Clone the repository
git clone https://github.com/JoseAndresM/reddit-music-subs.git
cd reddit-music-subs

# Create a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Reddit API Setup

1. Go to https://www.reddit.com/prefs/apps
2. Click "Create App" or "Create Another App"
3. Fill in the form:
   - **Name**: `studio-survey` (or your choice)
   - **App type**: Select "script"
   - **Description**: "Music subreddit discovery tool"
   - **About URL**: `http://localhost:8080` (any valid URL)
   - **Redirect URI**: `http://localhost:8080`
4. Click "Create app"
5. Note your credentials:
   - **Client ID**: The string under "personal use script"
   - **Client Secret**: The "secret" value

### Configuration

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your credentials
# Replace the placeholders with your actual values from the Reddit app
```

Your `.env` should look like:

```
REDDIT_CLIENT_ID=your_actual_client_id_here
REDDIT_CLIENT_SECRET=your_actual_secret_here
REDDIT_USER_AGENT=studio-survey/0.1 by your_reddit_username
```

### Basic Usage

```bash
# Run with default settings
python src/reddit_music_subs.py --out results.csv

# View top 20 results in terminal
# Full results saved to results.csv
```

## Advanced Usage

### Custom Search Parameters

```bash
python src/reddit_music_subs.py \
  --days 30 \
  --posts-cap 250 \
  --min-subs 5000 \
  --sleep 0.5 \
  --out ranked_music_production_subreddits.csv
```

**Parameters:**
- `--days`: Days of post history to analyze (default: 21)
- `--posts-cap`: Maximum posts to fetch per subreddit (default: 250)
- `--min-subs`: Minimum subscriber count filter (default: 1000)
- `--sleep`: Seconds to wait between subreddit scans (default: 0.3)
- `--out`: Output CSV file path

### Adding Custom Keywords

Create a text file with additional keywords:

```bash
# keywords_extra.txt
bedroom producer
lofi hip hop
trap production
sample pack
```

Or JSON format:

```json
["bedroom producer", "lofi hip hop", "trap production", "sample pack"]
```

Run with custom keywords:

```bash
python src/reddit_music_subs.py \
  --keywords-file keywords_extra.txt \
  --out results.csv
```

### Seed Subreddits

Include specific subreddits in your search:

```bash
python src/reddit_music_subs.py \
  --seed-subreddits WeAreTheMusicMakers,audioengineering,edmproduction \
  --out results.csv
```

### Custom Scoring Weights

Adjust the scoring formula by providing custom weights:

```bash
python src/reddit_music_subs.py \
  --score-weights '{"density":1.5,"subscribers":1.0,"activity":0.8}' \
  --out results.csv
```

**Scoring Formula:**

```
score = (density^w1) * (log10(subscribers + 1)^w2) * ((0.5 + 0.5*activity_factor)^w3)

where:
  density = keyword_hits / posts_analyzed
  activity_factor = min(1.0, posts_analyzed / posts_cap)
  w1, w2, w3 = custom weights (default: 1.0 each)
```

### Debug Mode

Enable detailed logging:

```bash
python src/reddit_music_subs.py --debug --out results.csv
```

## Output Format

### CSV Columns

The output CSV contains the following columns:

| Column | Description |
|--------|-------------|
| `subreddit` | Subreddit name (without r/ prefix) |
| `title` | Display name/title of the subreddit |
| `subscribers` | Number of subscribers |
| `posts_analyzed` | Number of posts successfully analyzed |
| `keyword_hits` | Total keyword matches found |
| `posts_per_day` | Estimated posting frequency |
| `score` | Calculated relevance score (higher = better) |
| `about_url` | Direct link to subreddit about page |
| `is_nsfw` | Whether subreddit is marked NSFW |
| `is_restricted` | Whether subreddit is restricted/private |

### Terminal Output

Top 20 results are displayed in a formatted table:

```
================================================================================
TOP 20 MUSIC PRODUCTION SUBREDDITS
================================================================================

          subreddit  subscribers  posts_analyzed  keyword_hits   score
WeAreTheMusicMakers       500000             250           320  12.5678
    audioengineering       350000             245           280  11.2341
       edmproduction       280000             240           265  10.8923
...
```

## Default Keywords

The tool searches for 80+ keywords across these categories:

- **Roles**: music producer, audio engineer, mixing engineer, DJ, etc.
- **DAWs**: Ableton, Logic Pro, FL Studio, Pro Tools, Cubase, etc.
- **Plugins**: VST, FabFilter, iZotope, Waves, Serum, etc.
- **Equipment**: synthesizer, audio interface, studio monitors, etc.
- **Techniques**: mixing, mastering, sampling, sidechain, etc.
- **AI Music**: stem separation, Suno, Udio, generative music, etc.

See `src/keywords.py` for the complete list.

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/test_scoring.py

# Verbose output
pytest -v
```

## Docker Usage

Build and run with Docker:

```bash
# Build the image
docker build -t reddit-music-subs .

# Run the container
docker run --rm \
  -v $(pwd)/output:/app/output \
  --env-file .env \
  reddit-music-subs \
  --out /app/output/results.csv
```

Results will be saved to `./output/results.csv` on your host machine.

## Project Structure

```
reddit-music-subs/
├── src/
│   ├── __init__.py
│   ├── reddit_music_subs.py  # Main CLI script
│   ├── keywords.py            # Keyword management
│   └── scoring.py             # Scoring functions
├── tests/
│   ├── __init__.py
│   ├── test_keywords.py       # Keyword tests
│   ├── test_scoring.py        # Scoring tests
│   └── test_csv_output.py     # CSV output tests
├── requirements.txt
├── .env.example
├── .gitignore
├── Dockerfile
└── README.md
```

## Troubleshooting

### Rate Limiting

If you encounter rate limit errors:

- Increase `--sleep` parameter (e.g., `--sleep 1.0`)
- Reduce `--posts-cap` to fetch fewer posts per subreddit
- The tool automatically waits 60s when rate limited

### Authentication Errors

```
ValueError: Missing required environment variables
```

**Solution**: Verify your `.env` file exists and contains valid credentials.

### No Results Found

- Check your internet connection
- Verify Reddit API credentials are correct
- Try increasing `--posts-cap` or decreasing `--min-subs`
- Enable `--debug` to see detailed error messages

### Import Errors

```
ModuleNotFoundError: No module named 'praw'
```

**Solution**: Activate your virtual environment and reinstall dependencies:

```bash
source venv/bin/activate
pip install -r requirements.txt
```

## Use Cases

1. **Survey Distribution**: Identify top communities to share music production surveys
2. **Market Research**: Find where musicians discuss specific tools/techniques
3. **Community Analysis**: Understand the Reddit music production landscape
4. **Competitor Analysis**: See which communities discuss specific products
5. **Content Strategy**: Identify engaged communities for content sharing

## Ethics & Compliance

- **Read-only**: This tool only reads public subreddit data
- **Respectful**: Includes rate limiting and API best practices
- **No automation**: Does not post, comment, or message automatically
- **Subreddit rules**: Always check and follow individual subreddit rules before posting

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass: `pytest`
5. Submit a pull request

## License

MIT License - see LICENSE file for details

## Support

For issues or questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Include debug logs (`--debug`) when reporting bugs

## Changelog

### v0.1.0 (2025-10-05)
- Initial release
- Keyword-based subreddit discovery
- Configurable scoring system
- CSV export functionality
- Comprehensive test suite
- Docker support
