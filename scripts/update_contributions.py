
import os
import re
import json
import textwrap

from pathlib import Path
from datetime import datetime
from html import escape
from urllib.request import Request, urlopen
from urllib.parse import urlencode

USERNAME = "Xenohhhh"
TOKEN = os.environ["GITHUB_TOKEN"]

README = Path("README.md")
SVG = Path("assets/contributions.svg")

START = "<!-- CONTRIBUTIONS:START -->"
END = "<!-- CONTRIBUTIONS:END -->"

# Sakura theme
BG = "#0D1117"
CARD = "#1C1F2B"
PINK = "#E8A0BF"
PURPLE = "#C084FC"
TEXT = "#C9D1D9"
MUTED = "#8B949E"
BORDER = "#563748"

# Fetch merged pull requests
query = {
    "q": f"is:pr is:merged is:public author:{USERNAME} -user:{USERNAME}",
    "sort": "updated",
    "order": "desc",
    "per_page": 100,
}

request = Request(
    "https://api.github.com/search/issues?" + urlencode(query),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    },
)

with urlopen(request, timeout=30) as response:
    data = json.load(response)

if data.get("incomplete_results"):
    raise RuntimeError("GitHub returned incomplete search results.")

pull_requests = [
    pr for pr in data["items"]
    if pr.get("pull_request", {}).get("merged_at")
]

pull_requests.sort(
    key=lambda pr: pr["pull_request"]["merged_at"],
    reverse=True,
)

recent = pull_requests[:5]
total = data["total_count"]

# SVG dimensions
width = 800
row_height = 92
height = 90 + max(len(recent), 1) * row_height + 12

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'width="{width}" height="{height}" '
    f'viewBox="0 0 {width} {height}" '
    f'role="img" aria-labelledby="title description">',

    '<title id="title">Open Source Contributions</title>',
    f'<desc id="description">{total} merged external pull requests</desc>',

    f'<rect x="1" y="1" width="{width - 2}" '
    f'height="{height - 2}" rx="12" '
    f'fill="{BG}" stroke="{BORDER}"/>',

    '<g font-family="Segoe UI, Arial, sans-serif">',

    f'<text x="24" y="34" fill="{PINK}" '
    f'font-size="21" font-weight="600">'
    'Open Source Contributions</text>',

    f'<text x="24" y="61" fill="{TEXT}" '
    f'font-size="14">'
    f'{total} merged external pull requests</text>',
]

links = []

for index, pr in enumerate(recent):
    repo = pr["repository_url"].split("/repos/")[-1]
    title = pr["title"]
    number = pr["number"]

    merged = datetime.fromisoformat(
        pr["pull_request"]["merged_at"].replace("Z", "+00:00")
    ).strftime("%d %b %Y")

    y = 82 + index * row_height

    repo_label = textwrap.shorten(
        f"{repo} #{number}",
        width=55,
        placeholder="..."
    )

    title_lines = textwrap.wrap(title, width=76)

    if len(title_lines) > 2:
        title_lines = title_lines[:2]
        title_lines[1] = title_lines[1][:73] + "..."

    # Card background
    svg.append(
        f'<rect x="14" y="{y}" width="772" '
        f'height="82" rx="8" fill="{CARD}"/>'
    )

    # Sakura accent
    svg.append(
        f'<rect x="14" y="{y + 10}" width="3" '
        f'height="62" rx="2" fill="{PINK}"/>'
    )

    # Merged PR icon
    svg.append(
        f'<g transform="translate(30,{y + 17})" '
        f'stroke="{PURPLE}" stroke-width="2" fill="none">'
        '<circle cx="4" cy="3" r="3"/>'
        '<circle cx="4" cy="27" r="3"/>'
        '<circle cx="18" cy="3" r="3"/>'
        '<path d="M4 6V24 M18 6V11Q18 17 4 17"/>'
        '</g>'
    )

    # Repository
    svg.append(
        f'<text x="62" y="{y + 24}" '
        f'fill="{PINK}" font-size="13" font-weight="600">'
        f'{escape(repo_label)}</text>'
    )

    # Pull request title
    for line_index, line in enumerate(title_lines):
        svg.append(
            f'<text x="62" y="{y + 45 + line_index * 16}" '
            f'fill="{TEXT}" font-size="12">'
            f'{escape(line)}</text>'
        )

    # Date
    svg.append(
        f'<text x="770" y="{y + 24}" '
        f'fill="{MUTED}" font-size="12" text-anchor="end">'
        f'{merged}</text>'
    )

    # Merged status
    svg.append(
        f'<text x="770" y="{y + 66}" '
        f'fill="{PURPLE}" font-size="11" '
        f'font-weight="600" text-anchor="end">MERGED</text>'
    )

    links.append(
        f"[{repo.split('/')[-1]} #{number}]({pr['html_url']})"
    )

if not recent:
    svg.append(
        f'<text x="24" y="120" fill="{MUTED}" font-size="14">'
        'No merged pull requests yet.</text>'
    )

svg.extend(["</g>", "</svg>"])

# Prepare README update
content = README.read_text(encoding="utf-8")

if content.count(START) != 1 or content.count(END) != 1:
    raise RuntimeError("Contribution markers missing or duplicated.")

lines = [
    START,
    "",
    "![Open Source Contributions](./assets/contributions.svg)",
    "",
]

if links:
    lines.extend([
        "**Pull requests:** " + " · ".join(links),
        "",
    ])

lines.append(END)

replacement = "\n".join(lines)

updated = re.sub(
    re.escape(START) + r".*?" + re.escape(END),
    lambda _: replacement,
    content,
    count=1,
    flags=re.DOTALL,
)

# Save generated SVG
SVG.parent.mkdir(parents=True, exist_ok=True)
SVG.write_text("\n".join(svg), encoding="utf-8")

# Save README
if updated != content:
    README.write_text(updated, encoding="utf-8")

print(f"Generated Sakura contribution card with {total} merged PRs.")
