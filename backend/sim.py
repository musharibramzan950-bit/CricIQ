"""Empirical ball simulations and full-quota round robin competitions."""

from itertools import combinations

import numpy as np

from .engine import infer, overs, pct
from .features import fmt


def innings(s, rng, expected, n, target=None):
    # Reweight empirical phase frequencies towards the innings forecast.
    full = s.limit
    rates = np.array([[row[i] for i in range(8)] for row in s.hist], float)
    baseline = rates.sum(axis=0)
    values = np.array([0, 1, 2, 3, 4, 5, 6, 0])
    par = baseline @ values / baseline.sum() * full
    scale = np.clip(expected / par, 0.58, 1.6)
    rates[:, 1:7] *= scale**1.55
    rates[:, 7] /= scale**0.4
    grid = rates.cumsum(1) / rates.sum(1)[:, None]
    balls = np.empty((n, full), np.int8)
    for j, (i, k) in enumerate(
        zip(
            [0, full // 5 if full == 300 else 36, 240 if full == 300 else 90],
            [60 if full == 300 else 36, 240 if full == 300 else 90, full],
        )
    ):
        balls[:, i:k] = np.searchsorted(grid[j], rng.random((n, k - i)))
    wickets = (balls == 7).cumsum(1, dtype=np.int16)
    total = values[balls].cumsum(1, dtype=np.int16)
    done = wickets >= 10
    if target is not None:
        done |= total >= target[:, None]
    ends = np.where(done.any(1), done.argmax(1), full - 1)
    match = np.arange(n), ends
    return total[match], wickets[match], ends + 1, balls[0, : ends[0] + 1].tolist()


def card(s, t, u, bat, bowl, events):
    bat = sorted(bat, key=lambda k: -s.player(k)[1])
    bowl = sorted(bowl, key=lambda k: -s.player(k)[5])[:5]
    batting = [
        dict(name=s.names.get(p, p), runs=0, balls=0, fours=0, sixes=0, out=False)
        for p in bat
    ]
    bowling = [dict(name=s.names.get(p, p), runs=0, balls=0, wickets=0) for p in bowl]
    partnerships = []
    history = []
    score = wk = last = 0
    i, j = 0, 1
    for n, ball in enumerate(events, 1):
        batter = batting[i]
        bowler = bowling[((n - 1) // 6) % 5]
        batter["balls"] += 1
        bowler["balls"] += 1
        if ball == 7:
            wk += 1
            bowler["wickets"] += 1
            batter["out"] = True
            partnerships.append(score - last)
            last = score
            i = wk + 1
        else:
            score += ball
            batter["runs"] += ball
            bowler["runs"] += ball
            if ball == 4:
                batter["fours"] += 1
            if ball == 6:
                batter["sixes"] += 1
            if ball % 2:
                i, j = j, i
        if n % 6 == 0:
            i, j = j, i
        history.append(
            dict(
                over=overs(n),
                score=score,
                wickets=wk,
                event="W" if ball == 7 else str(ball),
                player=batter["name"],
                bowler=bowler["name"],
            )
        )
    if wk < 10:
        partnerships.append(score - last)
    return dict(
        team=t,
        opponent=u,
        score=score,
        wickets=wk,
        batting=batting,
        bowling=bowling,
        partnerships=partnerships,
        history=history,
    )


def simulate(engine, m):
    rng = np.random.default_rng(m.seed)
    c, a, b, v = m.c, m.a, m.b, m.v
    s = engine.validate(c, a, b, v, m.xa, m.xb)
    toss = m.toss or rng.choice([a, b])
    dec = m.decision or rng.choice(["bat", "field"])
    if toss not in (a, b):
        raise ValueError("Choose a toss winner.")
    first = (toss == a) == (dec == "bat")
    A, B, xi, xj = (a, b, m.xa, m.xb) if first else (b, a, m.xb, m.xa)
    xa = xi or s.last[A]
    xb = xj or s.last[B]
    if min(len(xa), len(xb)) < 11:
        raise ValueError("Set full playing XIs for this simulation.")
    pack = engine.packs[fmt(c) + " / Pre-match"]
    X = np.array(
        [
            s.features(A, B, v, int(toss == A), engine.cities.get(v, ""), xa, xb, c),
            s.features(B, A, v, int(toss == B), engine.cities.get(v, ""), xb, xa, c),
        ]
    )
    par = pack["score"].predict(X)
    tilt = (infer(pack, X)[0] - 0.5) * 0.34
    r, w, n, events = innings(s, rng, par[0] * (1 + tilt), 10000)
    z, h, l, events2 = innings(s, rng, par[1] * (1 - tilt), 10000, r + 1)
    win, tie = pct((r > z).mean()), pct((r == z).mean())
    counts, edges = np.histogram(r, bins=18)
    return dict(
        first=A,
        second=B,
        toss=str(toss),
        decision=str(dec),
        win=win,
        tie=tie,
        lose=pct((z > r).mean()),
        mean=round(float(r.mean()), 1),
        histogram=[dict(runs=round(e), count=int(x)) for x, e in zip(counts, edges)],
        cards=[card(s, A, B, xa, xb, events), card(s, B, A, xb, xa, events2)],
    )


def tournament(engine, m):
    teams = m.teams
    c = m.c
    n = len(teams)
    runs = 2000
    if not 4 <= n <= 10 or len(set(teams)) != n:
        raise ValueError("Select 4 to 10 different teams.")
    s = engine.validate(c, *teams[:2], m.v)
    pairs = list(combinations(range(n), 2))
    X = []
    for i, j in pairs:
        X.extend([x for _, x in engine.scenarios(c, teams[i], teams[j], m.v, "", "")])
    pack = engine.packs[fmt(c) + " / Pre-match"]
    p = infer(pack, X).reshape(-1, 4)
    # A bats first in scenarios 0 and 3.
    P = np.zeros((n, n))
    for (i, j), q in zip(pairs, p):
        P[i, j] = (q[0] + 1 - q[1] + 1 - q[2] + q[3]) / 4
        P[j, i] = 1 - P[i, j]
    rng = np.random.default_rng(m.seed)
    if not set(m.locks) <= set(f"{i}-{j}" for i, j in pairs):
        raise ValueError("Unknown fixture")
    points, scored, faced, allowed, bowled = [np.zeros((runs, n)) for _ in range(5)]
    first = [r[0] for r in s.grounds[m.v]]
    par = (sum(first) + 7 * s.par) / (len(first) + 7)
    fixtures = []
    for i, j in pairs:
        k = f"{i}-{j}"
        winner = m.locks.get(k)
        if winner and winner not in [teams[i], teams[j]]:
            raise ValueError("Invalid fixture pick")
        iw = (
            (rng.random(runs) < P[i, j])
            if not winner
            else np.full(runs, winner == teams[i])
        )
        points[:, i] += iw * 2
        points[:, j] += (~iw) * 2
        target = np.maximum(30, np.rint(rng.normal(par, 0.17 * par, runs)))
        defence = rng.random(runs) < 0.5
        margin = np.maximum(1, np.rint(abs(rng.normal(0, 0.16 * par, runs))))
        high = np.where(defence, target, target + rng.integers(1, 5, runs))
        low = np.where(defence, np.maximum(1, target - margin), target)
        # Full quota for every unsuccessful innings, including early all outs.
        balls = np.where(
            defence,
            s.limit,
            np.clip(np.rint(s.limit * rng.beta(12, 1.3, runs)), 6, s.limit),
        )
        for u, v, won in [(i, j, iw), (j, i, ~iw)]:
            a = np.where(won, high, low)
            b = np.where(won, balls, s.limit)
            scored[:, u] += a
            allowed[:, v] += a
            faced[:, u] += b
            bowled[:, v] += b
        fixtures.append(
            dict(
                id=k,
                a=teams[i],
                b=teams[j],
                p=pct(P[i, j]),
                winner=teams[i if iw[0] else j],
            )
        )
    net = 6 * (scored / faced - allowed / bowled)
    order = np.lexsort((rng.random((runs, n)), -net, -points), axis=1)

    def play(a, b):
        return np.where(rng.random(runs) < P[a, b], a, b)

    f1 = play(order[:, 0], order[:, 3])
    f2 = play(order[:, 1], order[:, 2])
    champ = play(f1, f2)
    return dict(
        fixtures=fixtures,
        champion=teams[champ[0]],
        final=[teams[f1[0]], teams[f2[0]]],
        table=[
            dict(
                team=teams[i],
                points=int(points[0, i]),
                played=n - 1,
                won=int(points[0, i] / 2),
                nrr=round(float(net[0, i]), 3),
                qualify=pct((order[:, :4] == i).any(axis=1).mean()),
                final=pct(((f1 == i) | (f2 == i)).mean()),
                title=pct((champ == i).mean()),
            )
            for i in order[0]
        ],
    )
