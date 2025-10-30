# HN Top Stories Browser

A minimal CLI tool for browsing Hacker News top stories by hierarchical date navigation (year � month � week � day).

## Features

- **Preview-based navigation**: Each level shows ALL periods with their top story
- **Aligned display**: Titles start at same column for easy scanning
- **Spinner animation**: Visual feedback while loading data
- **ISO weeks**: Monday-Sunday weeks with partial weeks at month boundaries
- **Clickable stories**: Select any story to open HN discussion in browser
- Browse by drilling down: year → month → week → day
- Stories sorted by popularity (points)
- Clean, minimal interface following the D3.js philosophy
- Uses the official HN Algolia API

## Installation

This project uses `uv` for dependency management:

```bash
uv sync
```

## Usage

Run the CLI tool:

```bash
uv run python main.py
```

The tool will guide you through:
1. See all years (2007-present) with top story for each → select one
2. See all months with top story for each → select one
3. See all weeks with top story for each → select one
4. See all days with top story for each → select one
5. View full list of top 30 stories for that day

At each level, you can see what was trending before drilling down. Navigation allows you to go back at any level or exit.

## Dependencies

- `httpx` - HTTP client for API requests
- `questionary` - Interactive CLI prompts

## API

Uses the [HN Algolia Search API](https://hn.algolia.com/api) with date-based filtering using Unix timestamps.
