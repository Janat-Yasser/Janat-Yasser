# Copyright (c) 2026 Janat Yasser. All rights reserved.
"""
Saves my GitHub contribution calendar, every year of it, to data/contributions.json.

    GITHUB_TOKEN=... python scripts/fetch_contributions.py

If GitHub can't be reached, the saved calendar is left alone and the cards are
drawn from that.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

USER = "Janat-Yasser"
DATA = Path(__file__).resolve().parent.parent / "data" / "contributions.json"


def graphql(query):
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"Bearer {os.environ.get('GITHUB_TOKEN', '')}", "User-Agent": "profile-calendar"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if out.get("errors"):
        raise RuntimeError(out["errors"][0].get("message", "GraphQL error"))
    return out["data"]["user"]


def fetch():
    years = graphql(f'{{user(login:"{USER}"){{contributionsCollection{{contributionYears}}}}}}'
                    )["contributionsCollection"]["contributionYears"]
    fields = " ".join(
        f'y{y}: contributionsCollection(from:"{y}-01-01T00:00:00Z", to:"{y}-12-31T23:59:59Z")'
        "{contributionCalendar{weeks{contributionDays{date contributionCount}}}}" for y in years)
    user = graphql(f'{{user(login:"{USER}"){{{fields}}}}}') if years else {}
    days = {d["date"]: d["contributionCount"]
            for y in user.values() for w in y["contributionCalendar"]["weeks"]
            for d in w["contributionDays"] if d["contributionCount"]}
    return dict(sorted(days.items()))


def main():
    try:
        days = fetch()
    except Exception as e:  # a missing calendar should never stop the log from updating
        print(f"::warning::calendar not updated: {e}", file=sys.stderr)
        return
    if days:
        DATA.write_text(json.dumps({"source": "contributions", "days": days}, indent=1) + "\n", encoding="utf-8")
        print(f"calendar: {sum(days.values())} contributions")


if __name__ == "__main__":
    main()
