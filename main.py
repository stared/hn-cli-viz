#!/usr/bin/env python3
"""
HN Top Stories - Browse Hacker News stories by date hierarchy
"""
from datetime import datetime, timedelta
import httpx
import questionary
from typing import Optional


API_BASE = "https://hn.algolia.com/api/v1"


def get_stories(start_ts: int, end_ts: int, limit: int = 30) -> list:
    """Fetch top stories from HN Algolia API for a date range."""
    url = f"{API_BASE}/search_by_date"
    params = {
        "tags": "story",
        "numericFilters": f"created_at_i>{start_ts},created_at_i<{end_ts}",
        "hitsPerPage": limit,
    }

    try:
        response = httpx.get(url, params=params, timeout=10.0)
        response.raise_for_status()
        data = response.json()

        # Sort by points (popularity)
        hits = data.get("hits", [])
        hits.sort(key=lambda x: x.get("points", 0), reverse=True)
        return hits[:limit]
    except Exception as e:
        print(f"Error fetching stories: {e}")
        return []


def display_stories(stories: list, title: str):
    """Display stories in a clean format."""
    if not stories:
        print("\nNo stories found for this period.")
        return

    print(f"\n{title}")
    print("=" * len(title))

    for i, story in enumerate(stories, 1):
        title = story.get("title", "No title")
        points = story.get("points", 0)
        author = story.get("author", "unknown")
        url = story.get("url", f"https://news.ycombinator.com/item?id={story.get('objectID', '')}")
        num_comments = story.get("num_comments", 0)

        print(f"\n{i}. {title}")
        print(f"   {points} points | {author} | {num_comments} comments")
        if url:
            print(f"   {url}")


def get_week_ranges(year: int, month: int) -> list:
    """Get week ranges for a given month."""
    from calendar import monthrange

    _, last_day = monthrange(year, month)
    start_date = datetime(year, month, 1)
    end_date = datetime(year, month, last_day, 23, 59, 59)

    weeks = []
    current = start_date
    week_num = 1

    while current <= end_date:
        week_start = current
        week_end = min(current + timedelta(days=6, hours=23, minutes=59, seconds=59), end_date)

        weeks.append({
            "label": f"Week {week_num} ({week_start.strftime('%b %d')} - {week_end.strftime('%b %d')})",
            "start": week_start,
            "end": week_end,
        })

        current = week_end + timedelta(seconds=1)
        current = current.replace(hour=0, minute=0, second=0)
        week_num += 1

    return weeks


def get_day_ranges(year: int, month: int, week_start: datetime, week_end: datetime) -> list:
    """Get day ranges for a given week."""
    days = []
    current = week_start

    while current <= week_end:
        day_end = current.replace(hour=23, minute=59, second=59)
        if day_end > week_end:
            day_end = week_end

        days.append({
            "label": current.strftime("%A, %B %d, %Y"),
            "start": current,
            "end": day_end,
        })

        current = (current + timedelta(days=1)).replace(hour=0, minute=0, second=0)

    return days


def select_year() -> Optional[int]:
    """Let user select a year."""
    current_year = datetime.now().year
    years = list(range(current_year, 2006, -1))  # HN started in 2007, but Algolia has data from ~2007

    year = questionary.select(
        "Select a year:",
        choices=[str(y) for y in years] + ["Exit"],
    ).ask()

    if year == "Exit" or year is None:
        return None

    return int(year)


def select_month(year: int) -> Optional[int]:
    """Let user select a month."""
    months = [
        ("January", 1), ("February", 2), ("March", 3), ("April", 4),
        ("May", 5), ("June", 6), ("July", 7), ("August", 8),
        ("September", 9), ("October", 10), ("November", 11), ("December", 12)
    ]

    current_date = datetime.now()

    # Filter months if it's the current year
    if year == current_date.year:
        months = [(name, num) for name, num in months if num <= current_date.month]

    month_choice = questionary.select(
        f"Select a month in {year}:",
        choices=[name for name, _ in months] + ["Back"],
    ).ask()

    if month_choice == "Back" or month_choice is None:
        return None

    return next(num for name, num in months if name == month_choice)


def select_week(year: int, month: int) -> Optional[dict]:
    """Let user select a week."""
    weeks = get_week_ranges(year, month)

    week_choice = questionary.select(
        f"Select a week:",
        choices=[w["label"] for w in weeks] + ["Back"],
    ).ask()

    if week_choice == "Back" or week_choice is None:
        return None

    return next(w for w in weeks if w["label"] == week_choice)


def select_day(year: int, month: int, week: dict) -> Optional[dict]:
    """Let user select a day."""
    days = get_day_ranges(year, month, week["start"], week["end"])

    day_choice = questionary.select(
        f"Select a day:",
        choices=[d["label"] for d in days] + ["Back"],
    ).ask()

    if day_choice == "Back" or day_choice is None:
        return None

    return next(d for d in days if d["label"] == day_choice)


def main():
    """Main entry point for the CLI."""
    print("HN Top Stories - Browse by date hierarchy\n")

    while True:
        year = select_year()
        if year is None:
            print("\nGoodbye!")
            break

        while True:
            month = select_month(year)
            if month is None:
                break

            while True:
                week = select_week(year, month)
                if week is None:
                    break

                while True:
                    day = select_day(year, month, week)
                    if day is None:
                        break

                    # Fetch and display stories for the selected day
                    start_ts = int(day["start"].timestamp())
                    end_ts = int(day["end"].timestamp())

                    stories = get_stories(start_ts, end_ts, limit=30)
                    display_stories(stories, f"Top Stories for {day['label']}")

                    # Ask if user wants to continue or go back
                    cont = questionary.select(
                        "\nWhat next?",
                        choices=["View another day", "Back to weeks"],
                    ).ask()

                    if cont == "Back to weeks" or cont is None:
                        break


if __name__ == "__main__":
    main()
