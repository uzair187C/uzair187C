"""Refresh the open source list in README.md from public GitHub data."""

import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

LOGIN = "uzair187C"
README = Path(__file__).resolve().parent / "README.md"
MARKERS = r"(<!-- pull-requests:start -->\n).*?(\n<!-- pull-requests:end -->)"


def search(state):
    query = f"author:{LOGIN} -user:{LOGIN} type:pr is:public is:{state}"
    params = urllib.parse.urlencode({"q": query, "sort": "created", "per_page": 100})
    request = urllib.request.Request(
        f"https://api.github.com/search/issues?{params}",
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        body = json.load(response)
    if body["incomplete_results"]:
        raise SystemExit("GitHub returned incomplete results, so the list was left alone")
    return body["items"]


def by_project(pulls):
    projects = {}
    for pull in pulls:
        projects.setdefault(pull["repository_url"].split("/repos/")[1], []).append(pull)
    return sorted(projects.items(), key=lambda item: -len(item[1]))


def search_link(name, state):
    query = urllib.parse.quote_plus(f"author:{LOGIN} is:pr is:{state} repo:{name}")
    return f"https://github.com/search?type=pullrequests&q={query}"


def build_list(merged, still_open):
    lines = []
    for name, pulls in by_project(merged):
        latest = max(pulls, key=lambda pull: pull["closed_at"])
        title = re.sub(r"([\\`*_\[\]<>])", r"\\\1", latest["title"])
        lines.append(
            f"- **{name}**: [{len(pulls)} merged]({search_link(name, 'merged')}), "
            f"latest [{title}]({latest['html_url']})"
        )
    waiting = []
    for name, pulls in by_project(still_open):
        count = f" ({len(pulls)})" if len(pulls) > 1 else ""
        waiting.append(f"[{name}]({search_link(name, 'open')}){count}")
    if waiting:
        lines += ["", "In review: " + ", ".join(waiting)]
    return "\n".join(lines).strip()


def main():
    content = build_list(search("merged"), search("open"))
    if not content:
        raise SystemExit("No pull requests found, so the list was left alone")
    text, count = re.subn(
        MARKERS, lambda m: m[1] + content + m[2], README.read_text(encoding="utf-8"), flags=re.S
    )
    if count != 1:
        raise SystemExit(f"Expected one pull request section in README.md, found {count}")
    README.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
