"""
Assign every new unassigned issue and pull request in the organization to a
Tutor maintainer.

The maintainers of a repository are the people listed in the "maintainers"
field of its pyproject.toml. An item goes to the repository maintainer who has
the least recent work, unless they all have THRESHOLD or more recently updated
items assigned to them. In that case, or when the repository has no
maintainer from the team, it goes to the team member with the least recent
work. Pull requests opened by a team member are always assigned to their
author. Otherwise, authors are never assigned their own items.

Configuration comes from environment variables:

- GH_TOKEN: token with "issues: write" and "pull_requests: write" on the org.
- MAINTAINERS: JSON object that maps GitHub logins to email addresses.
- THRESHOLD: maximum number of recent items before a maintainer is skipped.
- WINDOW_DAYS: items updated within this many days count as recent work.
- SINCE: ISO date. Items created before that date are ignored.
- DRY_RUN: "true" to print the decisions without assigning anyone.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import typing as t
import urllib.error
import urllib.parse
import urllib.request

import tomllib

ORG = os.environ.get("ORG", "overhangio")
API = "https://api.github.com"


def request(method: str, path: str, data: t.Any = None) -> t.Any:
    url = path if path.startswith("https://") else API + path
    req = urllib.request.Request(
        url,
        method=method,
        data=json.dumps(data).encode() if data is not None else None,
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req) as response:
        body = response.read()
        return json.loads(body) if body else None


def paginate(path: str) -> t.Iterator[dict[str, t.Any]]:
    separator = "&" if "?" in path else "?"
    page = 1
    while True:
        items = request("GET", f"{path}{separator}per_page=100&page={page}")
        yield from items
        if len(items) < 100:
            return
        page += 1


def parse_time(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def repo_maintainers(
    repo: dict[str, t.Any], logins_by_email: dict[str, str]
) -> list[str]:
    """
    Return the team logins listed as maintainers in the pyproject.toml of the
    default branch. Repositories without that file have no maintainer.
    """
    # Repositories are public: reading files does not need the App token
    url = (
        f"https://raw.githubusercontent.com/{ORG}/{repo['name']}/"
        f"{repo['default_branch']}/pyproject.toml"
    )
    try:
        with urllib.request.urlopen(url) as response:
            content = response.read()
    except urllib.error.HTTPError as e:
        if e.code != 404:
            print(f"Could not read {url}: {e}", file=sys.stderr)
        return []
    try:
        entries = tomllib.loads(content.decode())["project"]["maintainers"]
    except (KeyError, tomllib.TOMLDecodeError):
        return []
    logins = []
    for entry in entries:
        login = logins_by_email.get(str(entry.get("email", "")).lower())
        if login and login not in logins:
            logins.append(login)
    return logins


def assign(repo: str, number: int, login: str) -> bool:
    path = f"/repos/{ORG}/{repo}/issues/{number}/assignees"
    try:
        result = request("POST", path, {"assignees": [login]})
    except urllib.error.HTTPError as e:
        print(f"Could not assign {repo}#{number} to {login}: {e}", file=sys.stderr)
        return False
    # GitHub silently ignores assignees who cannot be assigned
    return login.lower() in [a["login"].lower() for a in result["assignees"]]


def main() -> int:
    team: dict[str, str] = json.loads(os.environ["MAINTAINERS"])
    threshold = int(os.environ.get("THRESHOLD") or 4)
    window_days = int(os.environ.get("WINDOW_DAYS") or 7)
    since = dt.datetime.fromisoformat(os.environ["SINCE"]).replace(
        tzinfo=dt.timezone.utc
    )
    dry_run = os.environ.get("DRY_RUN", "false").lower() == "true"
    logins_by_email = {email.lower(): login for login, email in team.items()}
    team_by_lower = {login.lower(): login for login in team}
    recent = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=window_days)

    # Load is counted over the open items of all repositories
    recent_load = {login: 0 for login in team}
    total_load = {login: 0 for login in team}
    unassigned: list[tuple[dict[str, t.Any], dict[str, t.Any]]] = []
    repos = [
        repo
        for repo in paginate(f"/orgs/{ORG}/repos?type=public")
        if not repo["archived"] and not repo["fork"]
    ]
    for repo in repos:
        for item in paginate(f"/repos/{ORG}/{repo['name']}/issues?state=open"):
            assignees = [
                team_by_lower.get(a["login"].lower()) for a in item["assignees"]
            ]
            for login in filter(None, assignees):
                total_load[login] += 1
                if parse_time(item["updated_at"]) >= recent:
                    recent_load[login] += 1
            if not item["assignees"] and parse_time(item["created_at"]) >= since:
                unassigned.append((repo, item))

    lines = [
        f"Threshold: {threshold}, window: {window_days} days, dry run: {dry_run}",
        "",
        "Recent load before this run: "
        + ", ".join(
            f"{login} {recent_load[login]}" for login in sorted(team, key=str.lower)
        ),
        "",
    ]
    maintainers_cache: dict[str, list[str]] = {}
    for repo, item in sorted(unassigned, key=lambda pair: pair[1]["created_at"]):
        if repo["name"] not in maintainers_cache:
            maintainers_cache[repo["name"]] = repo_maintainers(repo, logins_by_email)
        maintainers = maintainers_cache[repo["name"]]
        author = item["user"]["login"].lower()
        candidates = [login for login in team if login.lower() != author]
        ref = f"{repo['name']}#{item['number']}"

        def rank(login: str) -> tuple[int, int, int, str]:
            return (
                recent_load[login],
                0 if login in maintainers else 1,
                total_load[login],
                login.lower(),
            )

        available = [
            m for m in maintainers if m in candidates and recent_load[m] < threshold
        ]
        # Preferred choice first, then everyone else in case GitHub refuses
        choices = sorted(available, key=rank) + [
            c for c in sorted(candidates, key=rank) if c not in available
        ]
        team_author = team_by_lower.get(author)
        if team_author and "pull_request" in item:
            choices.insert(0, team_author)
        for assignee in choices:
            if assignee == team_author:
                reason = "author"
            elif assignee in available:
                reason = "maintainer"
            elif maintainers:
                reason = "maintainers busy"
            else:
                reason = "no team maintainer"
            if dry_run or assign(repo["name"], item["number"], assignee):
                break
            lines.append(f"- {ref}: could not assign {assignee}")
        else:
            lines.append(f"- {ref}: no candidate")
            continue
        lines.append(
            f"- {ref} -> {assignee} ({reason}, {recent_load[assignee]} recent)"
        )
        recent_load[assignee] += 1
        total_load[assignee] += 1

    if not unassigned:
        lines.append("Nothing to assign.")
    report = "\n".join(lines)
    print(report)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as f:
            f.write(report + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
