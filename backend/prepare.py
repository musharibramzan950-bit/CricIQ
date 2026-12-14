"""Download and condense Cricsheet JSON into match, player and innings records."""

import collections
import concurrent.futures
import gzip
import hashlib
import json
import os
import subprocess
import zipfile
from pathlib import Path

SOURCES = {
    "PSL": "psl",
    "IPL": "ipl",
    "BBL": "bbl",
    "T20I": "t20s_male",
    "ODI": "odis_male",
}
ALIASES = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Rising Pune Supergiants": "Rising Pune Supergiant",
}


def download(name):
    path = Path("raw", name + ".zip")
    if not zipfile.is_zipfile(path) or os.getenv("REFRESH"):
        tmp = path.with_suffix(".part")
        subprocess.run(
            [
                "curl.exe" if os.name == "nt" else "curl",
                "-fsSL",
                "--retry",
                "3",
                f"https://cricsheet.org/downloads/{name}_json.zip",
                "-o",
                str(tmp),
            ],
            check=True,
        )
        if not zipfile.is_zipfile(tmp):
            raise IOError(name)
        tmp.replace(path)
    return path


def condense(code, game, mid):
    i = game["info"]
    inn = game["innings"]
    out = i["outcome"]
    quota = 50 if code == "ODI" else 20
    if (
        i.get("gender") != "male"
        or "winner" not in out
        or "method" in out
        or len(inn) != 2
        or i.get("overs") != quota
        or i["balls_per_over"] != 6
        or not i.get("players")
        or any("penalty_runs" in it or it.get("miscounted_overs") for it in inn)
    ):
        return
    a, b = [it["team"] for it in inn]
    event = i.get("event", {}).get("name", "")
    ids = i["registry"]["people"]

    def pid(n):
        return ids.get(n, n)

    g = dict(
        id=mid,
        date=i["dates"][0],
        comp=code,
        event=event,
        venue=i["venue"].split(",")[0].strip(),
        city=i.get("city", ""),
        win=int(out["winner"] == a),
        toss=int(i["toss"]["winner"] == a),
        teams=[ALIASES.get(t, t) for t in [a, b]],
        innings=[],
        names={},
        players=[],
        keepers=[],
    )
    for t in (a, b):
        g["names"].update({pid(n): n for n in i["players"][t]})
        g["players"].append({pid(n): [0] * 9 for n in i["players"][t]})
    for side, it in enumerate(inn):
        runs = wk = balls = 0
        stages = [[0, 0, 0] for _ in range(3)]
        samples = []
        hist = [[0] * 8 for _ in range(3)]
        for over in it["overs"]:
            phase = (
                0
                if over["over"] < (6 if quota == 20 else 10)
                else 1
                if over["over"] < (15 if quota == 20 else 40)
                else 2
            )
            for d in over["deliveries"]:
                x = d.get("extras", {})
                v = d["runs"]
                legal = int("wides" not in x and "noballs" not in x)
                w = [
                    k
                    for k in d.get("wickets", [])
                    if k["kind"] not in ["retired hurt", "retired not out"]
                ]
                striker = pid(d["batter"])
                bowler = pid(d["bowler"])
                bat = g["players"][side].setdefault(striker, [0] * 9)
                bowl = g["players"][1 - side].setdefault(bowler, [0] * 9)
                bat[0] += v["batter"]
                bat[1] += int("wides" not in x)
                bat[2] += int(v["batter"] == 4)
                bat[3] += int(v["batter"] == 6)
                bat[8] = 1
                bowl[4] += legal
                bowl[5] += v["batter"] + x.get("noballs", 0) + x.get("wides", 0)
                for k in w:
                    bowl[6] += int(
                        k["kind"]
                        in (
                            "caught",
                            "bowled",
                            "lbw",
                            "stumped",
                            "caught and bowled",
                            "hit wicket",
                        )
                    )
                    g["players"][side].setdefault(pid(k["player_out"]), [0] * 9)[7] = 1
                    if k["kind"] == "stumped":
                        g["keepers"].extend(
                            pid(f["name"]) for f in k.get("fielders", []) if "name" in f
                        )
                balls += legal
                runs += v["total"]
                wk += len(w)
                hist[phase][7 if w else min(v["total"], 6)] += 1
                s = stages[phase]
                s[0] += v["total"]
                s[1] += legal
                s[2] += len(w)
                if (
                    legal
                    and balls % (12 if quota == 20 else 30) == 0
                    and balls < quota * 6
                    and wk < 10
                ):
                    samples.append(
                        [runs, wk, balls, striker, pid(d["non_striker"]), bowler]
                    )
        if balls > quota * 6 or not balls:
            return
        g["innings"].append(
            dict(r=runs, w=wk, b=balls, phase=stages, samples=samples, hist=hist)
        )
    first, last = g["innings"]
    if (
        first["r"] == last["r"]
        or (first["r"] > last["r"]) != bool(g["win"])
        or inn[1].get("target", {}).get("overs", quota) != quota
    ):
        return
    return g


def main():
    for folder in ["raw", "data"]:
        Path(folder).mkdir(exist_ok=True)
    data = []
    meta = {}
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        futures = {pool.submit(download, v): k for k, v in SOURCES.items()}
        for future in concurrent.futures.as_completed(futures):
            code = futures[future]
            path = future.result()
            total = used = 0
            with zipfile.ZipFile(path) as z:
                Path("data/ODC-LICENSE.txt").write_bytes(z.read("LICENSE.txt"))
                for name in z.namelist():
                    if name.endswith(".json"):
                        total += 1
                        g = condense(code, json.loads(z.read(name)), name[:-5])
                        if g:
                            data.append(g)
                            used += 1
            meta[code] = dict(
                archive=total,
                retained=used,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            )
            print(code, meta[code], flush=True)
    data.sort(key=lambda g: (g["date"], g["id"]))
    print(collections.Counter(g["event"] for g in data if "World" in g["event"]))
    with gzip.open(
        "data/games.json.gz.tmp", "wt", encoding="utf8", compresslevel=5
    ) as f:
        for g in data:
            f.write(json.dumps(g, separators=(",", ":")) + "\n")
    Path("data/games.json.gz.tmp").replace("data/games.json.gz")
    Path("data/manifest.json").write_text(json.dumps(meta, indent=2))
    from .registry import main as roles

    try:
        roles()
    except Exception as exc:
        print("Optional player supplement unavailable:", exc)


if __name__ == "__main__":
    main()
