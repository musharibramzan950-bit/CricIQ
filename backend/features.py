"""Point-in-time features shared between training and serving."""

import gzip
import json
from collections import Counter, defaultdict
from itertools import groupby

COMP = {
    "T20I": "International T20",
    "ODI": "International ODI",
    "PSL": "Pakistan Super League",
    "IPL": "Indian Premier League",
    "BBL": "Big Bash League",
    "T20WC": "ICC T20 World Cup",
    "CWC": "ICC Cricket World Cup",
}


def base(c):
    return {"T20WC": "T20I", "CWC": "ODI"}.get(c, c)


def fmt(c):
    return "ODI" if base(c) == "ODI" else "T20"


def cup(g):
    e = g["event"].lower()
    if ("world cup" in e or "world twenty20" in e or "world t20" in e) and not any(
        s in e for s in ["qualif", "region", "league", "challenge", "warm", "premier"]
    ):
        if g["comp"] == "T20I":
            return "T20WC"
        if g["comp"] == "ODI":
            return "CWC"


def games():
    with gzip.open("data/games.json.gz", "rt", encoding="utf8") as f:
        for line in f:
            yield json.loads(line)


def rate(n, d, prior=0, k=0):
    return (n + k * prior) / (d + k) if d + k else prior


def avg(a, default=0):
    return sum(a) / len(a) if a else default


def roll(rows, i, n=12):
    return avg([r[i] for r in rows[-n:]])


def home(t, v, city):
    countries = {
        "India": "Delhi Mumbai Kolkata Chennai Ahmedabad Bengaluru Bangalore Dharamsala Hyderabad Pune Indore Nagpur Rajkot Jaipur Lucknow Mohali Cuttack Visakhapatnam Guwahati Kanpur Ranchi",
        "Pakistan": "Lahore Karachi Multan Rawalpindi Faisalabad Peshawar",
        "Australia": "Sydney Melbourne Adelaide Perth Brisbane Hobart Canberra",
        "New Zealand": "Auckland Wellington Hamilton Christchurch Dunedin Napier",
        "England": "London Manchester Nottingham Leeds Southampton Birmingham Bristol Cardiff",
        "Sri Lanka": "Colombo Kandy Pallekele Dambulla Hambantota",
        "Bangladesh": "Dhaka Chattogram Chittagong Mirpur Sylhet",
        "South Africa": "Durban Centurion Johannesburg Paarl Pretoria Gqeberha Bloemfontein Cape_Town",
        "Zimbabwe": "Harare Bulawayo",
        "Ireland": "Dublin Belfast",
        "United Arab Emirates": "Dubai Abu_Dhabi Sharjah",
    }
    keys = countries.get(
        t,
        t.split()[0] if " " in t and t not in ["West Indies", "United States"] else "",
    )
    return int(
        any(
            k.replace("_", " ").lower() in (v + " " + city).lower()
            for k in keys.split()
        )
    )


FEATURES = [
    "Elo gap",
    "Recent form",
    "Historical wins",
    "Head to head",
    "Venue wins",
    "Home advantage",
    "Batting rate",
    "Bowling economy edge",
    "Powerplay",
    "Middle overs",
    "Death overs",
    "Wicket pressure",
    "XI batting",
    "XI strike rate",
    "XI wickets",
    "XI economy edge",
    "Venue scoring",
    "Venue wickets",
    "Defending record",
    "Toss won by batting side",
    "International",
    "Batting rating",
    "Bowling rating",
    "Batting run rate",
    "Opponent economy",
]
LIVE = [
    "Runs",
    "Wickets lost",
    "Balls left",
    "Current rate",
    "Target",
    "Required rate",
    "Rate margin",
    "Runs needed",
    "Batters strike rate",
    "Bowler economy",
]
PLAYER = [
    "Appearances",
    "Runs per game",
    "Strike rate",
    "Wickets per game",
    "Economy",
    "Balls bowled",
    "Recent runs",
    "Recent wickets",
    "Ground runs",
    "Opponent Elo",
    "Batting first",
]


class State:
    def __init__(self, form):
        self.form = form
        self.limit = 300 if form == "ODI" else 120
        self.par = 245 if self.limit == 300 else 155
        self.teams = defaultdict(list)
        self.elo = defaultdict(lambda: 1500.0)
        self.grounds = defaultdict(list)
        self.versus = defaultdict(list)
        self.at = defaultdict(list)
        self.people = defaultdict(list)
        self.names = {}
        self.keep = set()
        self.origins = {}
        self.squad = defaultdict(dict)
        self.last = {}
        self.hist = [Counter() for i in range(3)]

    def player(self, p, v="", opp=1500, first=1):
        rows = self.people[p][-30:]
        n = len(rows)
        r, b, overs, con, w = [sum(x[j] for x in rows) for j in [0, 1, 4, 5, 6]]
        at = [x[0] for x in rows if x[9] == v]
        return [
            n,
            rate(r, n, self.par / 11, 3),
            100 * rate(r, b, self.par / self.limit, 40),
            rate(w, n, 0.55, 4),
            6 * rate(con, overs, self.par / self.limit, 36),
            rate(overs, n, self.limit / 11, 3),
            avg([x[0] for x in rows[-5:]], self.par / 11),
            avg([x[6] for x in rows[-5:]], 0.55),
            rate(sum(at), len(at), rate(r, n, self.par / 11, 3), 4),
            opp,
            first,
        ]

    def strength(self, t, xi):
        pool = xi or self.last.get(t, [])
        p = [self.player(k) for k in pool]
        if not p:
            p = [self.player("")]
        return [
            avg(sorted([x[j] for x in p], reverse=rev)[:k])
            for j, rev, k in [(1, True, 7), (2, True, 7), (3, True, 5), (4, False, 5)]
        ]

    def features(self, a, b, v, toss, city="", xa=None, xb=None, c="T20I"):
        ra, rb = self.teams[a], self.teams[b]
        prior = self.par * 6 / self.limit

        def record(h):
            return rate(sum(h), len(h), 0.5, 6)

        def recent(h):
            return record([x[0] for x in h[-6:]])

        def form(h):
            return record([x[0] for x in h])

        def perf(h, i, mu=prior):
            rows = [x[i] for x in h[-15:] if x[i] != None]
            return rate(sum(rows), len(rows), mu, 5)

        gr = self.grounds[v]
        sa, sb = self.strength(a, xa), self.strength(b, xb)
        return [
            self.elo[a] - self.elo[b],
            recent(ra) - recent(rb),
            form(ra) - form(rb),
            record(self.versus[a, b]) - 0.5,
            record(self.at[a, v]) - record(self.at[b, v]),
            home(a, v, city) - home(b, v, city),
            perf(ra, 1) - perf(rb, 1),
            perf(rb, 2) - perf(ra, 2),
            *[perf(ra, j) - perf(rb, j) for j in [3, 4, 5]],
            perf(ra, 6, 6) - perf(rb, 6, 6),
            sa[0] - sb[0],
            sa[1] - sb[1],
            sa[2] - sb[2],
            sb[3] - sa[3],
            rate(sum(x[0] for x in gr), len(gr), self.par, 7),
            rate(sum(x[1] for x in gr), len(gr), 6, 7),
            record([x[2] for x in gr]),
            toss,
            int(c not in ("PSL", "IPL", "BBL")),
            self.elo[a],
            self.elo[b],
            perf(ra, 1),
            perf(rb, 2),
        ]

    def live(self, x, r, w, balls, target=0, p="", q="", bow=""):
        left = self.limit - balls
        rr = rate(6 * r, balls)
        req = rate(6 * (target - r), left) if target else 0
        return x + [
            r,
            w,
            left,
            rr,
            target,
            req,
            rr - req,
            target - r if target else 0,
            (self.player(p)[2] + self.player(q)[2]) / 2,
            self.player(bow)[4],
        ]

    def update(self, g):
        a, b = g["teams"]
        v = g["venue"]
        win = g["win"]
        shift = 24 * (win - 1 / (1 + 10 ** ((self.elo[b] - self.elo[a]) / 400)))
        self.elo[a] += shift
        self.elo[b] -= shift
        first = g["innings"][0]
        self.grounds[v].append([first["r"], first["w"], win])
        self.names.update(g["names"])
        self.keep.update(g["keepers"])
        for j, (t, u, y) in enumerate([(a, b, win), (b, a, 1 - win)]):
            h = g["innings"][j]
            o = g["innings"][1 - j]
            self.at[t, v].append(y)
            self.versus[t, u].append(y)
            self.teams[t].append(
                [
                    y,
                    6 * h["r"] / h["b"],
                    6 * o["r"] / o["b"],
                    *[6 * r / balls if balls else None for r, balls, w in h["phase"]],
                    o["w"],
                    h["r"],
                    u,
                    g["date"],
                    v,
                    h["w"],
                    o["r"],
                    o["w"],
                    g["id"],
                    self.elo[t],
                ]
            )
            self.last[t] = list(g["players"][j])[:11]
            for p, row in g["players"][j].items():
                self.people[p].append(row + [v, g["date"], t])
                self.squad[t][p] = g["date"]
                if g["comp"] in ["T20I", "ODI"]:
                    self.origins[p] = t
            for index, hh in enumerate(h["hist"]):
                self.hist[index].update(dict(enumerate(hh)))


def build():
    states = {f: State(f) for f in ["T20", "ODI"]}
    out = defaultdict(list)
    for date, batch in groupby(games(), key=lambda g: g["date"]):
        group = list(batch)
        for g in group:
            f = fmt(g["comp"])
            s = states[f]
            a, b = g["teams"]
            v = g["venue"]
            x = s.features(a, b, v, g["toss"], g["city"], c=g["comp"])
            for j, h in enumerate(g["innings"]):
                y = g["win"] if j == 0 else 1 - g["win"]
                if not j:
                    out[f, "Pre-match"].append((date, x, y, h["r"]))
                target = 0 if not j else g["innings"][0]["r"] + 1
                for r, w, n, p, q, bow in h["samples"]:
                    if target and r >= target:
                        continue
                    z = s.live(x, r, w, n, target, p, q, bow)
                    out[f, "Chase" if j else "First innings"].append(
                        (date, z, y, h["r"] - r)
                    )
                for p, row in g["players"][j].items():
                    if len(s.people[p]) >= 3:
                        z = s.player(p, v, s.elo[g["teams"][1 - j]], 1 - j)
                        out[f, "Player"].append(
                            (
                                date,
                                z,
                                [
                                    row[0],
                                    row[6],
                                    row[0] * 100 / row[1] if row[1] else None,
                                ],
                            )
                        )
        for g in group:
            states[fmt(g["comp"])].update(g)
    return out
