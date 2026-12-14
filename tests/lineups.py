"""Check every selectable historical team and the manual keeper path."""

from backend.engine import Engine

e = Engine()
for c, d in e.catalog.items():
    missing = []
    manual = []
    for team in d["teams"]:
        v = d["venues"][0]
        opp = next(t for t in d["teams"] if t != team)
        try:
            result = e.xi(c, team, v, opp)
        except ValueError:
            # An arbitrary input tests the role override mechanism only.
            p = e.players(c, team, v, opp)
            try:
                result = e.xi(c, team, v, opp, keeper=p[0]["id"])
                manual.append(team)
            except ValueError:
                missing.append(team)
                continue
        assert len(result["players"]) == 11
        assert result["minimum"] <= result["overseas"] <= result["cap"]
        assert any(p["role"] == "Keeper" for p in result["players"])
    print(
        c,
        len(d["teams"]),
        "teams, manual keeper",
        manual,
        "unresolved",
        missing,
        flush=True,
    )
    assert not missing
