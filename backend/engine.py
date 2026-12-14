import json
import warnings
from collections import Counter
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np

from .features import COMP, FEATURES, State, avg, cup, fmt, games, rate

warnings.filterwarnings("ignore", message="X does not have valid feature names")


def infer(pack, X):
    X = np.asarray(X, dtype=np.float32)
    p = np.mean([clf.predict_proba(X)[:, 1] for clf in pack["models"]], axis=0)
    return pack["cal"].predict_proba(p[:, None])[:, 1]


def pct(n):
    return round(float(n) * 100, 1)


def overs(n):
    return f"{n // 6}.{n % 6}"


def calc_balls(s, limit):
    import re

    if not re.fullmatch(r"\d{1,2}(?:\.[0-5])?", s):
        raise ValueError(
            "Enter overs as 0.0 to quota, with 0–5 legal balls after the dot."
        )
    a, _, b = s.partition(".")
    n = int(a) * 6 + int(b or 0)
    if n > limit:
        raise ValueError("Overs exceed this format’s limit.")
    return n


def record(rows):
    return dict(played=len(rows), won=sum(r[0] for r in rows))


def describe(s, t, v, other):
    rows = s.teams[t]
    recent = rows[-12:]

    def field(j):
        return round(avg([r[j] for r in recent if r[j] != None]), 2)

    return dict(
        name=t,
        elo=round(s.elo[t]),
        **record(rows),
        form=[r[0] for r in rows[-5:]],
        batting=field(1),
        economy=field(2),
        power=field(3),
        middle=field(4),
        death=field(5),
        wickets=field(6),
        ground=record([r for r in rows if r[10] == v]),
        h2h=record([r for r in rows if r[8] == other]),
        recent=[
            dict(
                win=r[0],
                score=r[7],
                opp=r[8],
                date=r[9],
                venue=r[10],
                wk=r[11],
                against=r[12],
                lost=r[13],
                id=r[14],
                elo=round(r[15]),
            )
            for r in recent
        ],
    )


class Engine:
    def __init__(self):
        self.states = {f: State(f) for f in ["T20", "ODI"]}
        self.catalog = {
            c: dict(
                label=label, format=fmt(c), teams=Counter(), venues=Counter(), count=0
            )
            for c, label in COMP.items()
        }
        self.registrations = (
            json.loads(Path("data/registrations.json").read_text())
            if Path("data/registrations.json").exists()
            else {}
        )
        self.latest = []
        self.cities = {}
        self.n = 0
        self.origins = {}
        self.keep = set()
        for g in games():
            self.n += 1
            if self.n == 1:
                self.start = g["date"]
            self.end = g["date"]
            s = self.states[fmt(g["comp"])]
            s.update(g)
            if g["city"]:
                self.cities[g["venue"]] = g["city"]
            for code in filter(None, [g["comp"], cup(g)]):
                d = self.catalog[code]
                d["teams"].update(g["teams"])
                d["venues"][g["venue"]] += 1
                d["count"] += 1
            self.latest.append(
                dict(
                    date=g["date"],
                    teams=g["teams"],
                    comp=g["comp"],
                    venue=g["venue"],
                    winner=g["teams"][1 - g["win"]],
                    scores=[str(h["r"]) + "/" + str(h["w"]) for h in g["innings"]],
                )
            )
            self.latest = self.latest[-10:]
        for s in self.states.values():
            self.origins.update(s.origins)
            self.keep.update(s.keep)
        for c, d in self.catalog.items():
            d["teams"] = [k for k, n in d["teams"].most_common() if n >= 3]
            d["venues"] = [k for k, n in d["venues"].most_common()]
            d["cities"] = {v: self.cities.get(v, "") for v in d["venues"]}
        self.load()

    def load(self):
        version = Path("models/current.txt").read_text().strip()
        packs = joblib.load(f"models/{version}.joblib")
        scores = json.loads(Path(f"models/{version}.json").read_text())
        self.packs, self.scores, self.version = packs, scores, version
        self.predict.cache_clear()

    def validate(self, c, a, b, v, xa=(), xb=()):
        if c not in self.catalog:
            raise ValueError("Invalid competition")
        d = self.catalog[c]
        if a == b or a not in d["teams"] or b not in d["teams"]:
            raise ValueError("Select two different eligible teams.")
        if v not in d["venues"]:
            raise ValueError("Choose a venue in this competition.")
        s = self.states[fmt(c)]
        for xi, t in [(xa, a), (xb, b)]:
            if xi and (
                len(xi) != 11 or len(set(xi)) != 11 or set(xi) - s.squad[t].keys()
            ):
                raise ValueError("Select eleven different players from the team.")
        if set(xa) & set(xb):
            raise ValueError("A player cannot represent both teams.")
        return s

    def scenarios(self, c, a, b, v, toss, decision, xa=(), xb=()):
        s = self.validate(c, a, b, v, xa, xb)
        if toss not in ("", a, b):
            raise ValueError("Invalid toss winner")
        for winner in [toss] if toss else [a, b]:
            for dec in [decision] if decision else ["bat", "field"]:
                first = (winner == a) == (dec == "bat")
                t, u, x, y = (a, b, xa, xb) if first else (b, a, xb, xa)
                yield (
                    first,
                    s.features(
                        t, u, v, int(winner == t), self.cities.get(v, ""), x, y, c
                    ),
                )

    @lru_cache(maxsize=256)
    def predict(self, c, a, b, v, toss="", decision="", xa=(), xb=()):
        seq = list(self.scenarios(c, a, b, v, toss, decision, xa, xb))
        s = self.states[fmt(c)]
        key = fmt(c) + " / Pre-match"
        pack = self.packs[key]
        X = np.array([x for first, x in seq], dtype=np.float32)
        # Paired paths from the training median approximate Shapley contributions.
        rng = np.random.default_rng(11)
        n, k = X.shape
        order = np.array([rng.permutation(k) for _ in range(24)])
        paths = np.tile(pack["reference"], (len(order), n, k + 1, 1))
        for j, perm in enumerate(order):
            for step, col in enumerate(perm):
                paths[j, :, step + 1 :, col] = X[:, None, col]
        predictions = infer(pack, paths.reshape(-1, k)).reshape(len(order), n, k + 1)
        sign = np.array([1 if first else -1 for first, x in seq])
        p = np.mean(0.5 + sign * (predictions[0, :, -1] - 0.5))
        delta = (np.diff(predictions, axis=2) * sign[None, :, None]).mean(axis=1)
        effect = np.take_along_axis(delta, np.argsort(order, axis=1), axis=1).mean(
            axis=0
        )
        factors = [
            dict(label=FEATURES[i], value=round(float(effect[i]) * 100, 2))
            for i in np.argsort(-np.abs(effect))[:7]
        ]
        info = self.scores[key]
        estimates = pack["score"].predict(X)
        score = int(round(float(estimates.mean())))
        lo, hi = info["regression"]["Runs"]["span"]
        ground = s.grounds[v]
        return dict(
            p=pct(p),
            score=score,
            low=max(0, round(float(min(estimates)) + lo)),
            high=round(float(max(estimates)) + hi),
            batting=(a if seq[0][0] else b) if len(seq) == 1 else "",
            factors=factors,
            model=info["winner"],
            version=self.version,
            density=info["regression"]["Runs"].get("hist", []),
            edges=info["regression"]["Runs"].get("edges", []),
            venue=dict(
                games=len(ground),
                average=round(avg([r[0] for r in ground])),
                defended=pct(avg([r[2] for r in ground])),
            ),
            teams=[describe(s, a, v, b), describe(s, b, v, a)],
        )

    def live(self, m):
        c, a, b, v = m.c, m.a, m.b, m.v
        s = self.validate(c, a, b, v)
        n = calc_balls(m.overs, s.limit)
        left = s.limit - n
        r, w, target = m.runs, m.wickets, m.target
        for p, t in [(m.p, a), (m.q, a), (m.bow, b)]:
            if p and p not in s.squad[t]:
                raise ValueError("Invalid player")
        if m.p and m.p == m.q:
            raise ValueError("Choose different batters.")
        first, second = (b, a) if target else (a, b)
        X = [
            s.features(first, second, v, t, self.cities.get(v, ""), c=c) for t in [0, 1]
        ]
        stage = "Chase" if target else "First innings"
        key = fmt(c) + " / " + stage
        pack = self.packs[key]
        Z = [s.live(x, r, w, n, target, m.p, m.q, m.bow) for x in X]
        end = not left or w == 10 or (target and r >= target)
        p = infer(pack, Z).mean()
        extra = max(0, round(float(pack["score"].predict(Z).mean())))
        score = r if end else r + extra
        if target:
            score = min(score, max(r, target + 2))
            if end:
                p = 1 if r >= target else 0.5 if r == target - 1 else 0
        elif end:
            key = fmt(c) + " / Chase"
            chase = self.packs[key]
            p = 1 - infer(chase, [s.live(x, 0, 0, 0, r + 1) for x in X]).mean()
        if not target and not n and not r and not w:
            key = fmt(c) + " / Pre-match"
            pre = self.packs[key]
            p = infer(pre, X).mean()
            score = round(float(pre["score"].predict(np.array(X)).mean()))
        return dict(
            p=pct(p),
            balls=n,
            left=left,
            required=round(max(0, target - r) * 6 / left, 2)
            if target and left and not end
            else None,
            current=round(r * 6 / n, 2) if n else None,
            score=score,
            complete=bool(end),
            tied=bool(end and r == target - 1),
            model=None if target and end else self.scores[key]["winner"],
        )

    @lru_cache(maxsize=200)
    def players(self, c, t, v, opp):
        s = self.validate(c, t, opp, v)
        keys = sorted(s.squad[t], key=s.squad[t].get, reverse=True)
        arr = np.array([s.player(k, v, s.elo[opp], 1) for k in keys])
        pack = self.packs[fmt(c) + " / Player"]
        y = np.array(
            [pack[label].predict(arr) for label in ["Runs", "Wickets", "Strike rate"]]
        ).T
        output = []
        for i, k in enumerate(keys):
            rows = s.people[k]
            at = [r for r in rows if r[9] == v]

            def stats(rs):
                r, b, z, con, w, outs = [
                    sum(x[j] for x in rs) for j in [0, 1, 4, 5, 6, 7]
                ]
                return dict(
                    matches=len(rs),
                    runs=r,
                    wickets=w,
                    sr=round(rate(r * 100, b), 1) if b else None,
                    economy=round(rate(con * 6, z), 2) if z else None,
                    average=round(r / outs, 2) if outs else None,
                )

            recent = [
                dict(date=x[10], runs=x[0], wickets=x[6], balls=x[1])
                for x in rows[-10:]
            ]
            name = s.names.get(k, k)
            # Role evidence must come from actual usage. The shrinkage priors used
            # for predictive features otherwise make new batters look like bowlers.
            recent_usage = rows[-30:]
            balls_bowled = avg([r[4] for r in recent_usage])
            runs_per_game = avg([r[0] for r in recent_usage])
            role = (
                "Keeper"
                if k in self.keep or name in KEEPERS
                else "All-rounder"
                if balls_bowled >= s.limit * 0.05
                and runs_per_game >= (8 if s.limit == 120 else 12)
                else "Bowler"
                if balls_bowled >= s.limit * 0.05
                else "Batter"
            )
            reg = self.registrations.get(k, {})
            country = self.origins.get(k, reg.get("country", ""))
            if "Wicketkeeper" in reg.get("role", ""):
                role = "Keeper"
            elif role != "Keeper" and reg.get("role") == "All Rounder":
                role = "All-rounder"
            predictions = [round(max(0, float(x)), 2) for x in y[i]]
            output.append(
                dict(
                    id=k,
                    name=name,
                    role=role,
                    country=country,
                    foreign=bool(c in LIMITS and country and country != LIMITS[c][0]),
                    last=s.squad[t][k],
                    recent=recent,
                    sd=round(float(np.std([x["runs"] for x in recent])), 1),
                    career=stats(rows),
                    venue=stats(at),
                    runs=predictions[0],
                    wickets=predictions[1],
                    sr=predictions[2],
                    rating=round(
                        predictions[0]
                        + predictions[1] * (25 if fmt(c) == "T20" else 31),
                        2,
                    ),
                )
            )
        return output

    def xi(self, c, t, v, opp, exclude=(), keeper=""):
        from scipy.optimize import Bounds, LinearConstraint, milp

        available = [
            p if p["id"] != keeper else dict(p, role="Keeper")
            for p in self.players(c, t, v, opp)
            if p["id"] not in exclude
        ]
        if keeper and not any(p["id"] == keeper for p in available):
            raise ValueError("Choose a member of this team.")
        pool = available[:36]
        cap = LIMITS.get(c, ("", 11))[1]

        def solve(require_keep, minimum, allround=1):
            A = np.array(
                [
                    [
                        1,
                        int(p["id"] == keeper if keeper else p["role"] == "Keeper"),
                        int(p["role"] in ("Bowler", "All-rounder")),
                        int(p["role"] != "Bowler"),
                        int(p["foreign"]),
                        int(p["role"] == "All-rounder"),
                    ]
                    for p in pool
                ]
            ).T
            constraint = LinearConstraint(
                A, [11, require_keep, 5, 6, minimum, allround], [11, 3, 9, 10, cap, 8]
            )
            return milp(
                [-p["rating"] / (1 + i / 80) for i, p in enumerate(pool)],
                integrality=1,
                bounds=Bounds(0, 1),
                constraints=constraint,
            )

        minimum = 3 if c == "PSL" else 0
        result = solve(1, minimum)
        if not result.success:
            result = solve(1, minimum, 0)
        if not result.success:
            pool = available
            result = solve(1, minimum, 0)
        if not result.success and (
            keeper or any(p["role"] == "Keeper" for p in available)
        ):
            pool = [
                dict(p, role="All-rounder")
                if p["role"] == "Batter" and p["career"]["economy"] is not None
                else p
                for p in available
            ]
            result = solve(1, minimum, 0)
        if not result.success:
            raise ValueError(
                "Insufficient role evidence for an automatic XI. Confirm the keeper below or use manual selection in Match Predictor."
            )
        picks = sorted(
            [p for p, x in zip(pool, result.x) if x > 0.5], key=lambda p: -p["rating"]
        )
        return dict(
            players=picks,
            cap=cap,
            minimum=minimum,
            known=sum(bool(p["country"]) for p in picks),
            overseas=sum(p["foreign"] for p in picks),
        )


LIMITS = {"IPL": ("India", 4), "PSL": ("Pakistan", 4), "BBL": ("Australia", 3)}
KEEPERS = {
    "Mohammad Rizwan",
    "Mohammad Haris",
    "Azam Khan",
    "Usman Khan",
    "RR Pant",
    "KL Rahul",
    "SV Samson",
    "Ishan Kishan",
    "MS Dhoni",
    "PD Salt",
    "JC Buttler",
    "JM Bairstow",
    "Q de Kock",
    "H Klaasen",
    "J Inglis",
    "AT Carey",
    "MS Wade",
    "DP Conway",
    "TL Seifert",
    "Rahmanullah Gurbaz",
    "Kusal Mendis",
    "Litton Das",
    "N Pooran",
    "Sarfraz Ahmed",
    "Kamran Akmal",
    "J Philippe",
    "T Banton",
    "N Dickwella",
    "S Billings",
}
