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


def build_list(merged, still_open):
    projects = {}
    for state, pulls in (("merged", merged), ("open", still_open)):
        for pull in pulls:
            name = pull["repository_url"].split("/repos/")[1]
            projects.setdefault(name, []).append((state, pull))
    lines = []
    for name, pulls in projects.items():
        state, pull = pulls[0]
        title = re.sub(r"([\\`*_\[\]<>])", r"\\\1", pull["title"])
        line = f"- **{name}**: [{title}]({pull['html_url']}) ({state})"
        if len(pulls) > 1:
            query = urllib.parse.quote_plus(f"author:{LOGIN} type:pr repo:{name}")
            line += f", [{len(pulls) - 1} more](https://github.com/search?type=pullrequests&q={query})"
        lines.append(line)
    return "\n".join(lines)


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
