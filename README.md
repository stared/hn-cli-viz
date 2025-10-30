# HN Top Stories Browser

A minimal CLI tool for browsing Hacker News top stories by hierarchical date navigation (year ’ month ’ week ’ day).

## Features

- Browse HN stories by drilling down from years to specific days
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
1. Select a year (2007-present)
2. Select a month
3. Select a week within that month
4. Select a day within that week
5. View top 30 stories for that day

Navigation allows you to go back at any level or exit the program.

## Dependencies

- `httpx` - HTTP client for API requests
- `questionary` - Interactive CLI prompts

## API

Uses the [HN Algolia Search API](https://hn.algolia.com/api) with date-based filtering using Unix timestamps.
