"""Supplement missing player roles and countries from published registrations."""

import json
import re
import subprocess
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

from .features import games

URL = "https://psl-t20.com/hbl-psl-players-registration-list/"


class Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = []
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag == "td":
            self.cell = ""

    def handle_endtag(self, tag):
        if tag == "td" and self.cell is not None:
            self.row.append(self.cell.strip())
            self.cell = None
        if tag == "tr" and len(self.row) >= 4:
            self.rows.append(self.row)

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data


def clean(s):
    return re.sub("[^a-z ]", "", s.lower()).strip()


def main():
    path = Path("raw/registrations.html")
    if not path.exists():
        subprocess.run(
            ["curl", "-fsSL", "--retry", "3", URL, "-o", str(path)], check=True
        )
    table = Rows()
    table.feed(path.read_text(encoding="utf-8"))
    if len(table.rows) < 100:
        raise ValueError("Registration list unavailable")
    rows = defaultdict(list)
    for _, name, country, role, *rest in table.rows:
        rows[clean(name)].append((name, country, role))
        words = name.split()
        if len(words) > 1:
            rows[clean("".join(w[0] for w in words[:-1]) + " " + words[-1])].append(
                (name, country, role)
            )
    clubs = {}
    origin = {}
    recent = set()
    for g in games():
        if g["comp"] in ["PSL", "BBL", "IPL"]:
            clubs.update(g["names"])
            if g["comp"] == "PSL" and g["date"] >= "2024":
                recent.update(g["names"])
        else:
            for t, team in zip(g["teams"], g["players"]):
                for k in team:
                    origin[k] = t
    extra = {
        "BR Hampton": "New Zealand",
        "JM Clarke": "England",
        "DW Lawrence": "England",
        "PI Walter": "England",
        "Noor Ahmad": "Afghanistan",
        "Azmatullah Omarzai": "Afghanistan",
        "Rashid Khan": "Afghanistan",
        "Mujeeb Ur Rahman": "Afghanistan",
        "Mohammad Nabi": "Afghanistan",
        "Fazalhaq Farooqi": "Afghanistan",
        "Rahmanullah Gurbaz": "Afghanistan",
        "Naveen-ul-Haq": "Afghanistan",
        "Gulbadin Naib": "Afghanistan",
    }
    result = {}
    for key, name in clubs.items():
        hits = rows[clean(name)]
        if len(hits) == 1 and (
            (key in recent and clean(name) == clean(hits[0][0]) and key not in origin)
            or origin.get(key) == hits[0][1]
        ):
            full, country, role = hits[0]
            result[key] = dict(name=name, full=full, country=country, role=role)
        if name in extra and key not in origin:
            result.setdefault(key, dict(name=name, country=extra[name], role=""))
    Path("data/registrations.json").write_text(json.dumps(result, indent=2))
    print(len(result), "linked registrations and supplemental country records.")


if __name__ == "__main__":
    main()
