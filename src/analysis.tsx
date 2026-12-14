import React, { useEffect, useState } from "react";
import {
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  ResponsiveContainer,
  Tooltip,
  Legend,
} from "recharts";
import {
  Users,
  Activity,
  ChartNoAxesCombined,
  UserCheck,
  Swords,
  BarChart3,
  MapPin,
  ArrowRight,
  Medal,
  Shield,
} from "lucide-react";
import {
  api,
  Context,
  Choice,
  Load,
  Crest,
  Filters,
  useData,
  Title,
  Stats,
  Trend,
  Tabs,
  Button,
  names,
  green,
  blue,
  tip,
  Form,
} from "./core";
function Profile({ team, list, venue, side }: any) {
  const [id, set] = useState(""),
    [tab, view] = useState(0),
    [scope, filter] = useState(0);
  const p =
    list.find((x: any) => x.id === id) ||
    list.find((x: any) => ["Babar Azam", "V Kohli"].includes(x.name)) ||
    list[0];
  const stats = scope ? p.venue : p.career;
  return (
    <section className="panel stack">
      <Choice
        label={team + " player"}
        options={names(list)}
        value={p.id}
        onChange={set}
      />
      <div className="profile">
        <Crest name={p.name} face />
        <div>
          <h2>{p.name}</h2>
          <p>
            {p.role} · Last appearance for {team} on {p.last}
          </p>
        </div>
      </div>
      <Title icon={Activity}>Player forecast</Title>
      <Stats
        items={[
          ["Runs", p.runs],
          ["Wickets", p.wickets],
          ["Strike rate", p.sr],
        ]}
      />
      <Tabs
        names={["Format career", "At venue"]}
        current={scope}
        set={filter}
      />
      {scope === 1 && <p>{venue}</p>}
      <Stats
        items={[
          ["Matches", stats.matches],
          ["Runs", stats.runs],
          ["Average", stats.average],
          ["Wickets", stats.wickets],
          ["Economy", stats.economy],
          ["Strike rate", stats.sr],
        ]}
      />
      <div className="between">
        <h3>Recent form</h3>
        <Tabs names={["Batting", "Bowling"]} current={tab} set={view} />
      </div>
      <Trend
        data={p.recent}
        fields={[
          [
            tab ? "wickets" : "runs",
            tab ? "Wickets" : "Runs",
            side ? blue : green,
          ],
        ]}
        height={190}
      />
      <p>
        Run standard deviation over the last {p.recent.length} appearances is{" "}
        {p.sd}. A lower spread means more consistent totals.
      </p>
    </section>
  );
}
export function Players({ ctx }: { ctx: Context }) {
  const { m, players } = ctx;
  return (
    <>
      <Filters ctx={ctx} />
      <p>
        Compare historical squads. Career totals cover retained matches across
        this format. Forecasts assume selection and batting first, with strike
        rate conditional on facing a ball.
      </p>
      {players.data ? (
        <div className="grid2">
          {[m.a, m.b].map((t, i) => (
            <Profile
              key={t}
              side={i}
              team={t}
              list={players.data[i]}
              venue={m.v}
            />
          ))}
        </div>
      ) : (
        <Load error={players.error} />
      )}
    </>
  );
}
export function XI({ ctx }: { ctx: Context }) {
  const { m, change, nav } = ctx;
  const [keeper, choose] = useState("");
  useEffect(() => choose(""), [m.a, m.c]);
  const { data: d, error } = useData(
    "xi?keeper=" + encodeURIComponent(keeper),
    m,
  );
  return (
    <>
      <Filters ctx={ctx} />
      <div className="between">
        <h2>{m.a} XI</h2>
        <button
          className="btn"
          onClick={() => change({ a: m.b, b: m.a, xa: m.xb, xb: m.xa })}
        >
          Switch team
        </button>
      </div>
      {(error || keeper) && ctx.players.data && (
        <Choice
          label="Confirm wicketkeeper"
          empty="Automatic"
          options={names(ctx.players.data[0])}
          value={keeper}
          onChange={choose}
        />
      )}
      {!d ? (
        <Load error={error} />
      ) : (
        <>
          <section className="panel stack">
            <Title icon={Shield}>Selection balance</Title>
            <Stats
              items={["Keeper", "Batter", "All-rounder", "Bowler"].map(
                (role) => [
                  role,
                  d.players.filter((p: any) => p.role === role).length,
                ],
              )}
            />
            <p>
              Optimized for expected runs and wickets with a preference for
              recent selections. Captain and vice-captain lead on projected
              contribution. Roles use past appearances and published
              registrations.
            </p>
            {d.cap < 11 && (
              <p>
                Identified overseas players · {d.overseas} of {d.cap} allowed.{" "}
                {d.minimum > 0 ? "Target minimum " + d.minimum + ". " : ""}
                Country data available for {d.known}/11. Check uncapped players,
                emerging status and current registrations before using the XI.
              </p>
            )}
          </section>
          <section className="panel">
            <Title icon={UserCheck}>Recommended players</Title>
            {d.players.map((p: any, i: number) => (
              <div key={p.id} className="lineup">
                <small>{String(i + 1).padStart(2, "0")}</small>
                <Crest name={p.name} face />
                <div>
                  <strong>{p.name}</strong>{" "}
                  {i < 2 && <b className="lime">{i ? "VC" : "C"}</b>}
                  <p>
                    {p.role}
                    {p.foreign ? " · Overseas" : ""} ·{" "}
                    {p.role === "Keeper"
                      ? "Provides keeping cover"
                      : p.role === "Bowler"
                        ? "Adds wicket-taking depth"
                        : p.role === "Batter"
                          ? "Adds projected runs"
                          : "Contributes in both disciplines"}
                  </p>
                </div>
                <div>
                  <b>{p.runs} runs</b>
                  <p>{p.wickets} wickets</p>
                </div>
              </div>
            ))}
          </section>
          <Button
            onClick={() => {
              change({ xa: d.players.map((p: any) => p.id) });
              nav("Match Predictor");
            }}
          >
            Use XI in match predictor <ArrowRight size={17} />
          </Button>
        </>
      )}
    </>
  );
}
export function Teams({ ctx }: { ctx: Context }) {
  const { data: d, error } = useData("teams", ctx.m);
  if (!d)
    return (
      <>
        <Filters ctx={ctx} />
        <Load error={error} />
      </>
    );
  const [a, b] = d,
    k = ["batting", "power", "middle", "death", "wickets", "economy"],
    labels = ["Scoring", "Powerplay", "Middle", "Death", "Wickets", "Economy"];
  const radar = k.map((key, i) => ({
    label: labels[i],
    ...Object.fromEntries(
      d.map((t: any) => [
        t.name,
        key === "economy" ? Math.max(0, 15 - t[key]) : t[key],
      ]),
    ),
  }));
  const len = Math.min(a.recent.length, b.recent.length);
  const series = Array.from({ length: len }, (_, j) => ({
    match: String(j + 1),
    a: a.recent.at(j - len).elo,
    b: b.recent.at(j - len).elo,
  }));
  return (
    <>
      <Filters ctx={ctx} />
      <section className="panel">
        <Title icon={Swords}>Head to head · {a.h2h.played} matches</Title>
        <Stats items={d.map((t: any) => [t.name + " wins", t.h2h.won])} />
      </section>
      <div className="grid2">
        <section className="panel">
          <Title icon={Activity}>Team strengths</Title>
          <div className="chart">
            <ResponsiveContainer>
              <RadarChart data={radar} outerRadius="68%">
                <PolarGrid stroke="#334052" />
                <PolarAngleAxis
                  dataKey="label"
                  tick={{ fill: "#c3ccda", fontSize: 11 }}
                />
                {d.map((t: any, i: number) => (
                  <Radar
                    key={t.name}
                    dataKey={t.name}
                    stroke={i ? blue : green}
                    fill={i ? blue : green}
                    fillOpacity={0.18}
                  />
                ))}
                <Tooltip contentStyle={tip} />
                <Legend />
              </RadarChart>
            </ResponsiveContainer>
          </div>
          <p>
            Up to 12 recent matches. Economy is inverted as 15 minus runs
            conceded per over, so larger values indicate stronger performance.
          </p>
        </section>
        <section className="panel">
          <Title icon={ChartNoAxesCombined}>Elo trend</Title>
          <Trend
            data={series}
            fields={[
              ["a", a.name],
              ["b", b.name],
            ]}
            domain={["dataMin - 15", "dataMax + 15"]}
            x="match"
          />
          <p>Most recent {len} matches per side, oldest first.</p>
        </section>
      </div>
      <div className="grid2">
        {d.map((t: any, i: number) => (
          <section className="panel stack" key={t.name}>
            <Title action={<Form form={t.form} />}>{t.name}</Title>
            <Stats items={k.map((key, j) => [labels[j], t[key]])} />
            <p>
              {t.batting >= d[1 - i].batting
                ? "Higher or equal scoring rate."
                : "Lower scoring rate."}{" "}
              {t.economy <= d[1 - i].economy
                ? "Concedes fewer or equal runs per over."
                : "Concedes more runs per over."}
            </p>
            <Title icon={MapPin}>Venue record</Title>
            <p>
              {t.ground.won} wins in {t.ground.played} matches at {ctx.m.v}.
            </p>
            <Title icon={BarChart3}>Last five results</Title>
            {t.recent
              .slice(-5)
              .reverse()
              .map((r: any) => (
                <div className="between" key={r.id}>
                  <Form form={[r.win]} />
                  <span>{r.opp}</span>
                  <small>{r.date}</small>
                  <b>
                    {r.score}/{r.wk}
                  </b>
                </div>
              ))}
          </section>
        ))}
      </div>
    </>
  );
}
