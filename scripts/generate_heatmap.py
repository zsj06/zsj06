#!/usr/bin/env python3
"""Generate a dark-themed contribution heatmap SVG from GitHub GraphQL API."""

import calendar
import json
import os
import pathlib
import sys
import urllib.request

LOGIN = os.environ.get("GITHUB_LOGIN", "zsj06")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN", "")
OUTPUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "assets/contribution-heatmap.svg")

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
            weekday
          }
        }
      }
    }
  }
}
"""


def fetch_calendar():
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{LOGIN}-profile-heatmap",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def cell_color(count):
    if count <= 0:
        return "#161B22"
    if count == 1:
        return "#0b5666"
    if count == 2:
        return "#0d8ea3"
    if count == 3:
        return "#00b8d4"
    return "#00F0FF"


def render(calendar_data):
    weeks = calendar_data["weeks"]
    total = calendar_data["totalContributions"]

    cell, gap, step = 11, 3, 14
    left, top = 46, 46
    width = left + len(weeks) * step + 22
    height = top + 7 * step + 44

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="{LOGIN} contribution heatmap">',
        "<style>"
        "text{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif}"
        "</style>",
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" '
        'fill="#0D1117" stroke="#21262D"/>',
        f'<text x="{left}" y="27" fill="#C9D1D9" font-size="14" font-weight="600">'
        f'{LOGIN} · <tspan fill="#00F0FF">{total}</tspan> contributions in the last year</text>',
    ]

    labels = {1: "Mon", 3: "Wed", 5: "Fri"}
    for row, label in labels.items():
        y = top + row * step + 9
        parts.append(
            f'<text x="{left - 8}" y="{y}" fill="#8B949E" font-size="10" text-anchor="end">{label}</text>'
        )

    previous_month = None
    for week_index, week in enumerate(weeks):
        days = week["contributionDays"]
        if days:
            first_date = days[0]["date"]
            _, month = map(int, first_date.split("-")[:2])
            if month != previous_month and week_index > 0:
                x = left + week_index * step
                parts.append(
                    f'<text x="{x}" y="{top - 8}" fill="#8B949E" font-size="10">'
                    f"{calendar.month_abbr[month]}</text>"
                )
            previous_month = month

        for day in days:
            row = day.get("weekday")
            if row is None:
                row = week_index
            x = left + week_index * step
            y = top + row * step
            count = day["contributionCount"]
            label = f'{day["date"]}: {count} contribution{"s" if count != 1 else ""}'
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
                f'fill="{cell_color(count)}"><title>{label}</title></rect>'
            )

    legend_colors = ["#161B22", "#0b5666", "#0d8ea3", "#00b8d4", "#00F0FF"]
    legend_y = top + 7 * step + 14
    legend_x = width - 22 - (len(legend_colors) * (cell + gap) + 58)
    parts.append(
        f'<text x="{legend_x}" y="{legend_y + 9}" fill="#8B949E" font-size="10">Less</text>'
    )
    for index, color in enumerate(legend_colors):
        x = legend_x + 32 + index * (cell + gap)
        parts.append(
            f'<rect x="{x}" y="{legend_y}" width="{cell}" height="{cell}" rx="2" fill="{color}"/>'
        )
    parts.append(
        f'<text x="{legend_x + 32 + len(legend_colors) * (cell + gap) + 2}" y="{legend_y + 9}" '
        'fill="#8B949E" font-size="10">More</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    calendar_data = fetch_calendar()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(calendar_data), encoding="utf-8")
    print(f"Wrote {OUTPUT} ({calendar_data['totalContributions']} contributions)")


if __name__ == "__main__":
    main()
