
import os
import re
import json
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from datetime import datetime

USERNAME = "Xenohhhh"
TOKEN = os.environ["GITHUB_TOKEN"]
README = Path("README.md")

START = "<!-- CONTRIBUTIONS:START -->"
END = "<!-- CONTRIBUTIONS:END -->"

query = {
    "q": f"is:pr is:merged is:public author:{USERNAME} -user:{USERNAME}",
    "sort": "updated",
    "order": "desc",
    "per_page": 100,
}

url = "https://api.github.com/search/issues?" + urlencode(query)

request = Request(
    url,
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

lines = [
    f"**Merged external PRs: {data['total_count']}**",
    "",
    "| Repository | Pull Request | Merged |",
    "|---|---|---|",
]

for pr in pull_requests[:5]:
    repo = pr["repository_url"].split("/repos/")[-1]
    title = pr["title"].replace("|", r"\|")
    title = title.replace("\n", " ")
    title = title.replace("[", r"\[").replace("]", r"\]")
    title = title.replace("<", "&lt;").replace(">", "&gt;")
    merged = datetime.fromisoformat(
    pr["pull_request"]["merged_at"].replace("Z", "+00:00")
).strftime("%d %b %Y").replace(" ", "&nbsp;")

    lines.append(
        f"| [{repo}](https://github.com/{repo}) "
        f"| [{title}]({pr['html_url']}) "
        f"| {merged} |"
    )

if not pull_requests:
    lines.append("| — | No merged PRs found | — |")

content = README.read_text(encoding="utf-8")

if content.count(START) != 1 or content.count(END) != 1:
    raise RuntimeError("Contribution markers missing or duplicated.")

replacement = START + "\n" + "\n".join(lines) + "\n" + END

updated = re.sub(
    re.escape(START) + r".*?" + re.escape(END),
    lambda _: replacement,
    content,
    count=1,
    flags=re.DOTALL,
)

if updated != content:
    README.write_text(updated, encoding="utf-8")
    print("README updated successfully.")
else:
    print("No changes required.")
