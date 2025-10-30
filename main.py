#!/usr/bin/env python3
"""
HN Top Stories - Browse Hacker News stories by date hierarchy
Each level shows all periods with their top story as preview
"""
from datetime import datetime, timedelta
import httpx
import questionary
import webbrowser
import threading
import sys
import time
from typing import Optional


API_BASE = "https://hn.algolia.com/api/v1"


class Spinner:
    """Simple spinner animation for loading feedback."""

    def __init__(self, message="Loading"):
        self.spinner_chars = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
        self.message = message
        self.running = False
        self.thread = None

    def spin(self):
        idx = 0
        while self.running:
            sys.stdout.write(f"\r{self.message} {self.spinner_chars[idx]} ")
            sys.stdout.flush()
            idx = (idx + 1) % len(self.spinner_chars)
            time.sleep(0.1)
        sys.stdout.write("\r" + " " * (len(self.message) + 3) + "\r")
        sys.stdout.flush()

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self.spin)
        self.thread.start()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()


def get_top_story(start_ts: int, end_ts: int) -> Optional[dict]:
    """Fetch the single top story for a date range."""
    # Use /search (not /search_by_date) because it sorts by relevance/popularity
    url = f"{API_BASE}/search"
    params = {
        "tags": "story",
        "numericFilters": f"created_at_i>{start_ts},created_at_i<{end_ts}",
        "hitsPerPage": 1,  # Only need the top one
    }

    try:
        response = httpx.get(url, params=params, timeout=10.0)
        response.raise_for_status()
        data = response.json()

        hits = data.get("hits", [])
        if not hits:
            return None

        return hits[0]
    except Exception as e:
        print(f"Error fetching stories: {e}")
        return None


def get_stories(start_ts: int, end_ts: int, limit: int = 30) -> list:
    """Fetch top stories from HN Algolia API for a date range."""
    # Use /search (not /search_by_date) because it sorts by relevance/popularity
    url = f"{API_BASE}/search"
    params = {
        "tags": "story",
        "numericFilters": f"created_at_i>{start_ts},created_at_i<{end_ts}",
        "hitsPerPage": limit,
    }

    try:
        response = httpx.get(url, params=params, timeout=10.0)
        response.raise_for_status()
        data = response.json()

        # Already sorted by relevance/popularity
        hits = data.get("hits", [])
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


def format_choice(label: str, preview: str, label_width: int = 25) -> str:
    """Format a menu choice with aligned preview text."""
    # Pad label to fixed width for alignment
    padded_label = label.ljust(label_width)
    return f"{padded_label} {preview}"


def get_iso_week_ranges(year: int, month: int) -> list:
    """Get ISO week ranges (Mon-Sun) for a given month, including partial weeks."""
    from calendar import monthrange

    _, last_day = monthrange(year, month)
    month_start = datetime(year, month, 1)
    month_end = datetime(year, month, last_day, 23, 59, 59)

    current_date = datetime.now()
    if year == current_date.year and month == current_date.month:
        month_end = current_date

    # Find the Monday on or before the 1st of the month
    days_since_monday = month_start.weekday()  # Monday = 0, Sunday = 6
    week_start = month_start - timedelta(days=days_since_monday)

    weeks = []
    week_num = 1

    while week_start <= month_end:
        # Week ends on Sunday
        week_end = week_start + timedelta(days=6, hours=23, minutes=59, seconds=59)

        # Only include weeks that have at least one day in the month
        if week_end >= month_start and week_start <= month_end:
            # Clamp to month boundaries for display
            display_start = max(week_start, month_start)
            display_end = min(week_end, month_end)

            weeks.append({
                "label": f"Week {week_num} ({display_start.strftime('%b %d')} - {display_end.strftime('%b %d')})",
                "start": max(week_start, month_start),
                "end": min(week_end, month_end),
            })
            week_num += 1

        week_start = week_end + timedelta(seconds=1)
        week_start = week_start.replace(hour=0, minute=0, second=0)

    return weeks


def browse_years():
    """Show all years with top story for each."""
    current_year = datetime.now().year
    years = list(range(current_year, 2006, -1))

    spinner = Spinner("Fetching top stories for each year")
    spinner.start()

    choices = []
    year_data = []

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

        year_data.append((year, preview))

    spinner.stop()

    # Format with alignment
    for year, preview in year_data:
        choices.append(format_choice(str(year), preview, label_width=10))

    choices.append("Exit")

    selection = questionary.select(
        "Select a year:",
        choices=choices,
    ).ask()

    if selection == "Exit" or selection is None:
        return None

    # Extract year from selection
    year = int(selection.split()[0])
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

    spinner = Spinner(f"Fetching top stories for each month in {year}")
    spinner.start()

    choices = []
    month_data = []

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

        month_data.append((name, preview))

    spinner.stop()

    # Format with alignment
    for name, preview in month_data:
        choices.append(format_choice(name, preview, label_width=12))

    choices.append("Back")

    selection = questionary.select(
        f"Select a month in {year}:",
        choices=choices,
    ).ask()

    if selection == "Back" or selection is None:
        return None

    # Extract month name from selection
    month_name = selection.split()[0]
    month_num = next(num for name, num in months if name == month_name)
    return month_num


def browse_weeks(year: int, month: int):
    """Show all weeks in a month with top story for each."""
    weeks = get_iso_week_ranges(year, month)

    month_name = datetime(year, month, 1).strftime("%B")
    spinner = Spinner(f"Fetching top stories for each week in {month_name} {year}")
    spinner.start()

    choices = []
    week_data = []

    for week in weeks:
        start_ts = int(week["start"].timestamp())
        end_ts = int(week["end"].timestamp())

        top_story = get_top_story(start_ts, end_ts)
        preview = format_story_preview(top_story)

        week_data.append((week, preview))

    spinner.stop()

    # Format with alignment
    for week, preview in week_data:
        choices.append(format_choice(week['label'], preview, label_width=30))

    choices.append("Back")

    selection = questionary.select(
        f"Select a week:",
        choices=choices,
    ).ask()

    if selection == "Back" or selection is None:
        return None

    # Extract week label from selection
    week_label = selection.split("  ")[0].strip()
    selected_week = next(w for w, _ in week_data if w["label"] == week_label)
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

    spinner = Spinner("Fetching top stories for each day")
    spinner.start()

    choices = []
    day_data = []

    for day in days:
        start_ts = int(day["start"].timestamp())
        end_ts = int(day["end"].timestamp())

        top_story = get_top_story(start_ts, end_ts)
        preview = format_story_preview(top_story)

        day_data.append((day, preview))

    spinner.stop()

    # Format with alignment
    for day, preview in day_data:
        choices.append(format_choice(day['label'], preview, label_width=22))

    choices.append("Back")

    selection = questionary.select(
        f"Select a day:",
        choices=choices,
    ).ask()

    if selection == "Back" or selection is None:
        return None

    # Extract day label from selection
    day_label = selection.split("  ")[0].strip()
    selected_day = next(d for d, _ in day_data if d["label"] == day_label)
    return selected_day


def browse_stories_for_day(day: dict):
    """Show stories for a day and allow opening them."""
    start_ts = int(day["start"].timestamp())
    end_ts = int(day["end"].timestamp())

    spinner = Spinner("Fetching stories")
    spinner.start()
    stories = get_stories(start_ts, end_ts, limit=30)
    spinner.stop()

    if not stories:
        print("\nNo stories found for this period.")
        input("Press Enter to continue...")
        return

    while True:
        choices = []
        for i, story in enumerate(stories, 1):
            title = story.get("title", "No title")
            points = story.get("points", 0)
            comments = story.get("num_comments", 0)
            choices.append(f"{i:2d}. {title} ({points} pts, {comments} comments)")

        choices.append("Back")

        selection = questionary.select(
            f"Stories for {day['full_label']} (select to open HN discussion):",
            choices=choices,
        ).ask()

        if selection == "Back" or selection is None:
            break

        # Extract story index
        story_idx = int(selection.split(".")[0].strip()) - 1
        story = stories[story_idx]

        # Open HN discussion page
        hn_url = f"https://news.ycombinator.com/item?id={story.get('objectID', '')}"
        print(f"\nOpening: {hn_url}")
        webbrowser.open(hn_url)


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

                    browse_stories_for_day(day)


if __name__ == "__main__":
    main()
