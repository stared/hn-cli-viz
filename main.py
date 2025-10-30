#!/usr/bin/env python3
"""
HN Top Stories - Browse Hacker News stories by date hierarchy
Each level shows all periods with their top story as preview
"""
from datetime import datetime, timedelta
import httpx
import questionary
from typing import Optional


API_BASE = "https://hn.algolia.com/api/v1"


def get_top_story(start_ts: int, end_ts: int) -> Optional[dict]:
    """Fetch the single top story for a date range."""
    url = f"{API_BASE}/search_by_date"
    params = {
        "tags": "story",
        "numericFilters": f"created_at_i>{start_ts},created_at_i<{end_ts}",
        "hitsPerPage": 1000,  # Fetch many to find actual top stories
    }

    try:
        response = httpx.get(url, params=params, timeout=30.0)
        response.raise_for_status()
        data = response.json()

        hits = data.get("hits", [])
        if not hits:
            return None

        # Filter out stories with no points (likely spam/deleted)
        valid_hits = [h for h in hits if h.get("points", 0) > 0]
        if not valid_hits:
            return None

        # Return the story with most points
        return max(valid_hits, key=lambda x: x.get("points", 0))
    except Exception as e:
        print(f"Error fetching stories: {e}")
        return None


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


def format_story_preview(story: Optional[dict]) -> str:
    """Format a story for preview display."""
    if not story:
        return "No stories found"

    title = story.get("title", "No title")
    points = story.get("points", 0)
    return f"{title} ({points} pts)"


def display_stories(stories: list, title: str):
    """Display full list of stories."""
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


def browse_years():
    """Show all years with top story for each."""
    current_year = datetime.now().year
    years = list(range(current_year, 2006, -1))

    print("\nFetching top stories for each year...")

    choices = []
    for year in years:
        start = datetime(year, 1, 1, 0, 0, 0)
        # For current year, only up to now
        if year == current_year:
            end = datetime.now()
        else:
            end = datetime(year, 12, 31, 23, 59, 59)

        start_ts = int(start.timestamp())
        end_ts = int(end.timestamp())

        top_story = get_top_story(start_ts, end_ts)
        preview = format_story_preview(top_story)

        choices.append(f"{year}: {preview}")

    choices.append("Exit")

    selection = questionary.select(
        "Select a year:",
        choices=choices,
    ).ask()

    if selection == "Exit" or selection is None:
        return None

    # Extract year from selection
    year = int(selection.split(":")[0])
    return year


def browse_months(year: int):
    """Show all months in a year with top story for each."""
    months = [
        ("January", 1), ("February", 2), ("March", 3), ("April", 4),
        ("May", 5), ("June", 6), ("July", 7), ("August", 8),
        ("September", 9), ("October", 10), ("November", 11), ("December", 12)
    ]

    current_date = datetime.now()

    # Filter months if it's the current year
    if year == current_date.year:
        months = [(name, num) for name, num in months if num <= current_date.month]

    print(f"\nFetching top stories for each month in {year}...")

    choices = []
    for name, num in months:
        from calendar import monthrange
        _, last_day = monthrange(year, num)

        start = datetime(year, num, 1, 0, 0, 0)
        # For current month, only up to now
        if year == current_date.year and num == current_date.month:
            end = current_date
        else:
            end = datetime(year, num, last_day, 23, 59, 59)

        start_ts = int(start.timestamp())
        end_ts = int(end.timestamp())

        top_story = get_top_story(start_ts, end_ts)
        preview = format_story_preview(top_story)

        choices.append(f"{name}: {preview}")

    choices.append("Back")

    selection = questionary.select(
        f"Select a month in {year}:",
        choices=choices,
    ).ask()

    if selection == "Back" or selection is None:
        return None

    # Extract month name from selection
    month_name = selection.split(":")[0]
    month_num = next(num for name, num in months if name == month_name)
    return month_num


def browse_weeks(year: int, month: int):
    """Show all weeks in a month with top story for each."""
    from calendar import monthrange

    _, last_day = monthrange(year, month)
    start_date = datetime(year, month, 1)

    current_date = datetime.now()
    if year == current_date.year and month == current_date.month:
        end_date = current_date
    else:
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

    month_name = start_date.strftime("%B")
    print(f"\nFetching top stories for each week in {month_name} {year}...")

    choices = []
    for week in weeks:
        start_ts = int(week["start"].timestamp())
        end_ts = int(week["end"].timestamp())

        top_story = get_top_story(start_ts, end_ts)
        preview = format_story_preview(top_story)

        choices.append(f"{week['label']}: {preview}")

    choices.append("Back")

    selection = questionary.select(
        f"Select a week:",
        choices=choices,
    ).ask()

    if selection == "Back" or selection is None:
        return None

    # Extract week label from selection
    week_label = selection.split(": ")[0]
    selected_week = next(w for w in weeks if w["label"] == week_label)
    return selected_week


def browse_days(year: int, month: int, week: dict):
    """Show all days in a week with top story for each."""
    days = []
    current = week["start"]

    while current <= week["end"]:
        day_end = current.replace(hour=23, minute=59, second=59)
        if day_end > week["end"]:
            day_end = week["end"]

        days.append({
            "label": current.strftime("%A, %B %d"),
            "full_label": current.strftime("%A, %B %d, %Y"),
            "start": current,
            "end": day_end,
        })

        current = (current + timedelta(days=1)).replace(hour=0, minute=0, second=0)

    print(f"\nFetching top stories for each day...")

    choices = []
    for day in days:
        start_ts = int(day["start"].timestamp())
        end_ts = int(day["end"].timestamp())

        top_story = get_top_story(start_ts, end_ts)
        preview = format_story_preview(top_story)

        choices.append(f"{day['label']}: {preview}")

    choices.append("Back")

    selection = questionary.select(
        f"Select a day:",
        choices=choices,
    ).ask()

    if selection == "Back" or selection is None:
        return None

    # Extract day label from selection
    day_label = selection.split(": ")[0]
    selected_day = next(d for d in days if d["label"] == day_label)
    return selected_day


def main():
    """Main entry point for the CLI."""
    print("HN Top Stories - Browse by date hierarchy\n")

    while True:
        year = browse_years()
        if year is None:
            print("\nGoodbye!")
            break

        while True:
            month = browse_months(year)
            if month is None:
                break

            while True:
                week = browse_weeks(year, month)
                if week is None:
                    break

                while True:
                    day = browse_days(year, month, week)
                    if day is None:
                        break

                    # Fetch and display all stories for the selected day
                    start_ts = int(day["start"].timestamp())
                    end_ts = int(day["end"].timestamp())

                    stories = get_stories(start_ts, end_ts, limit=30)
                    display_stories(stories, f"Top Stories for {day['full_label']}")

                    # Ask if user wants to continue or go back
                    cont = questionary.select(
                        "\nWhat next?",
                        choices=["View another day", "Back to days list"],
                    ).ask()

                    if cont == "Back to days list" or cont is None:
                        break


if __name__ == "__main__":
    main()
