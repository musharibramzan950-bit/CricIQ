"""Integration checks against an isolated running instance. Uses the standard library."""

import json
import os
import urllib.error
import urllib.request as http
from pathlib import Path

url = os.environ.get("TEST_URL", "http://127.0.0.1:8126") + "/api/"


def request(path, body=None, method=None, expected=200):
    req = http.Request(
        url + path,
        headers={"Content-Type": "application/json"},
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
    )
    try:
        r = http.urlopen(req, timeout=60)
    except urllib.error.HTTPError as e:
        r = e
    buf = r.read()
    assert r.status == expected, (path, r.status, buf[:1000])
    return json.loads(buf) if "json" in r.headers.get("Content-Type", "") else buf


cat = request("catalog")
assert cat["matches"] == sum(v["retained"] for v in cat["manifest"].values())
models = request("models")
assert len(models["results"]) == 8
for k, d in models["results"].items():
    if not k.endswith("Player"):
        assert len(d["reports"]) == 8
        assert (
            d["winner"] == min(d["reports"], key=lambda row: row["validation"])["name"]
        )
        assert all(
            sum(map(sum, row["matrix"])) == d["sizes"][-1] for row in d["reports"]
        )
for c, d in cat["competitions"].items():
    a, b = d["teams"][:2]
    v = d["venues"][0]
    m = dict(a=a, b=b, v=v, c=c)
    r = request("predict?record=false", m)
    inv = request("predict?record=false", dict(m, a=b, b=a))
    assert 0 < r["p"] < 100 and abs(r["p"] + inv["p"] - 100) < 0.11
    assert (
        r["low"] < r["score"] < r["high"]
        and r["factors"]
        and r["version"] == models["version"]
    )
    assert (
        request("predict?record=false", dict(m, toss=a, decision="field"))["batting"]
        == b
    )
    assert len(request("teams", m)) == 2
    people = request("players", m)
    assert all(len(pool) >= 11 for pool in people)
    lineup = request("xi", m)
    ids = [x["id"] for x in lineup["players"]]
    assert len(set(ids)) == 11 and any(x["role"] == "Keeper" for x in lineup["players"])
    assert lineup["overseas"] <= lineup["cap"]
    assert request("predict?record=false", dict(m, xa=ids))["score"] > 0
    sim = request("simulate", dict(m, seed=43))
    assert sum(x["count"] for x in sim["histogram"]) == 10000
    assert abs(sim["win"] + sim["lose"] + sim["tie"] - 100) < 0.16
    for card in sim["cards"]:
        assert (
            card["score"]
            == sum(x["runs"] for x in card["batting"])
            == sum(card["partnerships"])
            == sum(x["runs"] for x in card["bowling"])
        )
        assert card["wickets"] == sum(x["wickets"] for x in card["bowling"]) <= 10
    cup = request(
        "tournament", dict(c=c, v=v, teams=d["teams"][:6], locks={"0-1": a}, seed=7)
    )
    assert (
        abs(sum(x["title"] for x in cup["table"]) - 100) < 0.4
        and sum(x["points"] for x in cup["table"]) == 30
    )
    assert cup["fixtures"][0]["winner"] == a
    l = dict(m, overs="10.3", runs=81, wickets=3, target=160)
    live = request("live", l)
    assert live["balls"] == 63 and live["required"] == round(79 * 6 / live["left"], 2)
    assert request("live", dict(l, target=0))["score"] >= 81
    assert request("live", dict(l, runs=160))["p"] == 100
    assert request("live", dict(l, wickets=10))["p"] == 0
    assert request(
        "live", dict(l, overs="50" if d["format"] == "ODI" else "20.0", runs=159)
    )["tied"]
    print(c, a, b, r["p"], r["score"], r["model"], "OK", flush=True)
for bad in ["11.6", "6.55", "51", "-1", "nan"]:
    request("live", dict(l, overs=bad), expected=422)
request("predict", dict(m, a=b), expected=422)
request("predict", dict(m, xa=["bad"] * 11), expected=422)
request("tournament", dict(c=c, v=v, teams=[a, b]), expected=422)
entry = request("predict", m)
id = entry["id"]
key = "history/" + str(id)
assert any(x["id"] == id for x in request("history"))
request(key, {"favorite": True}, "PATCH")
assert any(x["id"] == id for x in request("history?favorites=true"))
pdf = request(key + "/report.pdf")
assert pdf.startswith(b"%PDF")
Path("work").mkdir(exist_ok=True)
Path("work/report.pdf").write_bytes(pdf)
assert b"Competition" in request(key + "/report.csv")
request(key, method="DELETE")
request(key + "/report.csv", expected=404)
print(
    "API, validation, probability symmetry, scorecard accounting, export and persistence checks passed."
)
