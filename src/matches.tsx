import React, { useState, useEffect } from "react";
import {
  Activity,
  Radio,
  Play,
  Pause,
  RotateCcw,
  ChartColumn,
  Users,
  Medal,
  CalendarDays,
  ArrowRight,
  Table2,
  Trophy,
} from "lucide-react";
import {
  BarChart,
  Bar,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";
import {
  Context,
  api,
  useData,
  Load,
  Title,
  Stats,
  Trend,
  Tabs,
  Choice,
  Button,
  Filters,
  names,
  axis,
  tip,
  green,
  Crest,
} from "./core";
import { Probability, Stadium } from "./predict";
export function Live({ ctx }: { ctx: Context }) {
  const { m, players, catalog } = ctx;
  const [innings, set] = useState(1),
    [state, change] = useState<any>({
      runs: "84",
      wickets: "2",
      overs: "10.0",
      target: "164",
      p: "",
      q: "",
      bow: "",
    }),
    [history, record] = useState<any[]>([]);
  const [feed, setFeed] = useState(""),
    [loading, load] = useState(false);
  async function sync() {
    load(true);
    try {
      const u = new URL(feed);
      if (!["https:", "http:"].includes(u.protocol))
        throw Error("Use an HTTP or HTTPS score endpoint.");
      const response = await fetch(u, {
        credentials: "omit",
        signal: AbortSignal.timeout(8000),
      });
      if (!response.ok) throw Error("Score source unavailable");
      const score = await response.json();
      if (!["runs", "wickets", "overs"].every((k) => score[k] != null))
        throw Error("Missing runs, wickets or overs.");
      const next = {
        ...state,
        runs: String(score.runs),
        overs: String(score.overs),
        wickets: String(score.wickets),
        target: String(score.target || 0),
      };
      await api("live", {
        ...data,
        runs: +next.runs,
        wickets: +next.wickets,
        overs: next.overs,
        target: +next.target,
      });
      set(+next.target > 0 ? 1 : 0);
      change(next);
      ctx.notify("Score imported");
    } catch (e: any) {
      ctx.notify("Import failed. " + e.message);
    } finally {
      load(false);
    }
  }
  const key = [m.c, m.a, m.b, m.v, innings, innings ? state.target : ""].join(
    "/",
  );
  const setField = (k: string, v: string) =>
    change((prev: any) => ({ ...prev, [k]: v }));
  const data = {
    c: m.c,
    a: m.a,
    b: m.b,
    v: m.v,
    ...state,
    runs: Number(state.runs),
    wickets: Number(state.wickets),
    target: innings ? Number(state.target) : 0,
  };
  const valid =
    state.runs !== "" && state.wickets !== "" && (!innings || data.target > 0);
  const { data: d, error } = useData(valid ? "live" : "", data, 180);
  useEffect(() => {
    record([]);
  }, [key]);
  useEffect(() => {
    change((s: any) => ({ ...s, p: "", q: "", bow: "" }));
  }, [m.a, m.b, m.c]);
  useEffect(() => {
    if (d)
      record((old) => [
        ...old.filter((x) => x.balls < d.balls),
        { over: state.overs, p: d.p, other: 100 - d.p, balls: d.balls },
      ]);
  }, [d]);
  function field(k: string, label: string) {
    return (
      <label className="field" key={k}>
        <small>{label}</small>
        <input
          aria-label={label}
          inputMode={k === "overs" ? "decimal" : "numeric"}
          value={state[k]}
          onChange={(e) => setField(k, e.target.value)}
        />
      </label>
    );
  }
  return (
    <>
      <Filters ctx={ctx} mode="live" />
      <section className="panel stack">
        <Title
          icon={Radio}
          action={
            <Tabs
              names={["First innings", "Chase"]}
              current={innings}
              set={set}
            />
          }
        >
          Manual scoreboard
        </Title>
        <div className="fields">
          {field("runs", "Runs")}
          {field("wickets", "Wickets")}
          {field("overs", "Overs")}
          {innings === 1 && field("target", "Target")}
        </div>
        <p>
          Enter overs as completed overs and legal balls. For example, 10.3
          means 63 balls. The sample inputs are editable.
        </p>
        <details>
          <summary className="cursor-pointer text-sm">
            Import score from an API
          </summary>
          <p className="muted">
            Use a CORS-enabled JSON endpoint that returns runs, wickets, overs
            and an optional target. Choose the matching teams and venue above.
          </p>
          <div className="fields mt-3">
            <label className="field">
              <small>Score endpoint</small>
              <input
                aria-label="Score endpoint"
                type="url"
                value={feed}
                onChange={(e) => setFeed(e.target.value)}
              />
            </label>
            <Button busy={loading} disabled={!feed || loading} onClick={sync}>
              Import score
            </Button>
          </div>
        </details>
        {players.data && (
          <div className="fields">
            {["p", "q", "bow"].map((k, i) => (
              <Choice
                key={k}
                label={["Striker", "Non-striker", "Bowler"][i]}
                empty="Unspecified"
                value={state[k]}
                options={names(players.data[i === 2 ? 1 : 0])}
                onChange={(v) => setField(k, v)}
              />
            ))}
          </div>
        )}
      </section>
      {!d ? (
        <Load
          error={
            valid ? error : "Enter the score and a positive target for a chase."
          }
        />
      ) : (
        <div className="grid2">
          <Probability p={d.p} a={m.a} b={m.b} model={d.model} />
          <section className="panel">
            <Title icon={Activity}>
              {d.complete
                ? d.tied
                  ? "Tied in regulation"
                  : innings
                    ? "Chase complete"
                    : "Innings complete"
                : "Live projections"}
            </Title>
            <Stats
              items={[
                [d.complete ? "Final score" : "Projected score", d.score],
                ["Balls left", d.left],
                ["Current rate", d.current],
                ["Required rate", d.required],
              ]}
            />
            {d.tied && <p>Win chances assume an even tie-break.</p>}
          </section>
        </div>
      )}
      <section className="panel">
        <Title
          icon={Activity}
          action={
            <button onClick={() => record((h) => h.slice(-1))}>
              Clear trail
            </button>
          }
        >
          Win probability by over
        </Title>
        <p className="muted">
          Each new over you enter adds a point. Editing an earlier over replaces
          later entries.
        </p>
        <Trend
          data={history}
          fields={[
            ["p", m.a + " %"],
            ["other", m.b + " %"],
          ]}
          x="over"
          domain={[0, 100]}
        />
      </section>
    </>
  );
}
function Playback({ cards }: any) {
  const [index, tab] = useState(0),
    [pos, seek] = useState(0),
    [playing, play] = useState(false),
    [speed, setSpeed] = useState("120"),
    [mode, view] = useState(0);
  const game = cards[index],
    n = game.history.length,
    current = game.history[pos - 1];
  useEffect(() => {
    if (!playing) return;
    const timer = setInterval(
      () => seek((x) => Math.min(x + 1, n)),
      Number(speed),
    );
    return () => clearInterval(timer);
  }, [playing, speed, n]);
  useEffect(() => {
    if (pos === n && playing) {
      if (!index) {
        tab(1);
        seek(0);
      } else play(false);
    }
  }, [pos, n, playing]);
  const list = mode ? game.bowling : game.batting;
  return (
    <section className="panel stack">
      <Title
        icon={Play}
        action={
          <Tabs
            names={cards.map((r: any) => r.team)}
            current={index}
            set={(i: number) => {
              tab(i);
              seek(0);
              play(false);
            }}
          />
        }
      >
        Simulated replay
      </Title>
      <div className="replay">
        <div>
          <small>
            {game.team} · {current?.over || "0.0"} overs
          </small>
          <h2>
            {current?.score || 0} / {current?.wickets || 0}
          </h2>
          <p>
            {current
              ? current.bowler + " to " + current.player
              : "Start playback or scrub through the innings"}
          </p>
        </div>
        <div className="form">
          {game.history
            .slice(Math.max(pos - 6, 0), pos)
            .map((e: any, i: number) => (
              <span
                className={e.event === "W" ? "loss" : "win"}
                key={pos + "-" + i}
              >
                {e.event}
              </span>
            ))}
        </div>
      </div>
      <div className="controls">
        <button
          aria-label={playing ? "Pause" : "Play"}
          onClick={() => {
            if (pos === n) seek(0);
            play(!playing);
          }}
        >
          {playing ? <Pause size={18} /> : <Play size={18} />}
        </button>
        <input
          type="range"
          min={0}
          max={n}
          value={pos}
          aria-label="Ball"
          onChange={(e) => {
            play(false);
            seek(+e.target.value);
          }}
        />
        <select
          aria-label="Playback speed"
          value={speed}
          onChange={(e) => setSpeed(e.target.value)}
        >
          <option value="480">0.25×</option>
          <option value="120">1×</option>
          <option value="30">4×</option>
        </select>
      </div>
      <Trend
        data={game.history.filter(
          (_: any, i: number) => i % 6 === 5 || i === n - 1,
        )}
        fields={[["score", "Runs"]]}
        x="over"
        height={180}
      />
      <div className="between">
        <h3>
          Scorecard · {game.score}/{game.wickets}
        </h3>
        <Tabs names={["Batting", "Bowling"]} current={mode} set={view} />
      </div>
      <div className="tablewrap">
        <table>
          <thead>
            <tr>
              {(mode
                ? ["Bowler", "Balls", "Runs", "Wkts", "Econ"]
                : ["Batter", "Runs", "Balls", "4s", "6s", "SR"]
              ).map((h) => (
                <th key={h}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {list.map((p: any, i: number) => (
              <tr key={i}>
                <td>
                  {p.name}
                  {!mode && !p.out && p.balls > 0 ? " *" : ""}
                </td>
                {(mode
                  ? [
                      p.balls,
                      p.runs,
                      p.wickets,
                      p.balls ? ((p.runs * 6) / p.balls).toFixed(2) : "—",
                    ]
                  : [
                      p.runs,
                      p.balls,
                      p.fours,
                      p.sixes,
                      p.balls ? ((p.runs * 100) / p.balls).toFixed(1) : "—",
                    ]
                ).map((v: any, j: number) => (
                  <td key={j}>{v}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>Partnerships in runs · {game.partnerships.join("  /  ")}</p>
    </section>
  );
}
export function Simulator({ ctx }: { ctx: Context }) {
  const [result, show] = useState<any>(),
    [busy, set] = useState(false);
  const key = JSON.stringify(ctx.m);
  async function run() {
    set(true);
    try {
      show({ data: await api("simulate", ctx.m), key, id: Date.now() });
    } catch (e: any) {
      ctx.notify(e.message);
    } finally {
      set(false);
    }
  }
  const d = result?.key === key ? result?.data : null;
  return (
    <>
      <Stadium ctx={ctx} busy={busy} run={run} label="Simulate 10,000" />
      <p>
        Monte Carlo simulation using historical phase frequencies. Each run
        fixes one toss and lineup scenario. All generated scores are fictional.
      </p>
      {d && (
        <>
          <section className="panel">
            <Title icon={ChartColumn}>10,000 simulated matches</Title>
            <Stats
              items={[
                [d.first, d.win + "%"],
                [d.second, d.lose + "%"],
                ["Tied", d.tie + "%"],
                ["Mean 1st innings", d.mean],
              ]}
            />
            <p>
              {d.toss} won the simulated toss and chose to {d.decision}.
              First-innings totals by score band are shown below.
            </p>
            <div className="chart">
              <ResponsiveContainer>
                <BarChart data={d.histogram}>
                  <XAxis dataKey="runs" {...axis} />
                  <YAxis {...axis} />
                  <Tooltip contentStyle={tip} cursor={{ fill: "#ffffff0a" }} />
                  <Bar
                    dataKey="count"
                    name="Simulations"
                    fill={green}
                    radius={[5, 5, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </section>
          <Playback key={result.id} cards={d.cards} />
        </>
      )}
    </>
  );
}
export function Tournament({ ctx }: { ctx: Context }) {
  const { m, catalog } = ctx,
    all: string[] = catalog.competitions[m.c].teams;
  const [teams, set] = useState<string[]>(all.slice(0, 6)),
    [locks, lock] = useState<any>({}),
    [d, show] = useState<any>(),
    [busy, wait] = useState(false);
  useEffect(() => {
    set(all.slice(0, 6));
    lock({});
    show(null);
  }, [m.c]);
  useEffect(() => show(null), [m.v]);
  const key = JSON.stringify([teams, m.v, locks]);
  async function run() {
    wait(true);
    try {
      show({
        ...(await api("tournament", { teams, v: m.v, c: m.c, locks })),
        key,
      });
    } catch (e: any) {
      ctx.notify(e.message);
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <Filters ctx={ctx} mode="cup" />
      <section className="panel stack">
        <Title icon={Users}>Tournament field · {teams.length} teams</Title>
        <p>
          Select 4–10 teams for a single round robin, two semifinals and a
          final. The top four qualify on points and aggregate net run rate.
        </p>
        <div className="chips">
          {all.map((t) => (
            <button
              className={teams.includes(t) ? "selected" : ""}
              key={t}
              disabled={!teams.includes(t) && teams.length === 10}
              onClick={() => {
                set(
                  teams.includes(t)
                    ? teams.filter((x) => x !== t)
                    : [...teams, t],
                );
                lock({});
                show(null);
              }}
            >
              {t}
            </button>
          ))}
        </div>
        <Button busy={busy} disabled={teams.length < 4 || busy} onClick={run}>
          <Trophy size={16} />
          Simulate 2,000 tournaments
        </Button>
      </section>
      {d && (
        <>
          {d.key === key && (
            <section className="panel stack">
              <Title icon={Medal}>Simulated standings</Title>
              <p>
                The table shows one draw. The probability columns summarize all
                2,000 draws.
              </p>
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      {[
                        "Team",
                        "P",
                        "W",
                        "Pts",
                        "NRR",
                        "Playoffs",
                        "Final",
                        "Title",
                      ].map((x) => (
                        <th key={x}>{x}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {d.table.map((row: any) => (
                      <tr key={row.team}>
                        <td>{row.team}</td>
                        <td>{row.played}</td>
                        <td>{row.won}</td>
                        <td>{row.points}</td>
                        <td>{row.nrr.toFixed(3)}</td>
                        <td>{row.qualify}%</td>
                        <td>{row.final}%</td>
                        <td className="lime">{row.title}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p>
                Sample final · {d.final.join(" vs ")} ·{" "}
                <b className="lime">{d.champion} win</b>
              </p>
            </section>
          )}
          <section className="panel stack">
            <Title icon={CalendarDays}>Alternative outcomes</Title>
            <p>Fix the winner of any fixture, then run the tournament again.</p>
            <div className="fixturegrid">
              {d.fixtures.map((f: any) => (
                <Choice
                  key={f.id}
                  label={f.a + " vs " + f.b}
                  value={locks[f.id] || ""}
                  empty="Simulate result"
                  options={[f.a, f.b]}
                  onChange={(v) => lock({ ...locks, [f.id]: v })}
                />
              ))}
            </div>
            <Button busy={busy} onClick={run}>
              Rerun scenarios
            </Button>
          </section>
        </>
      )}
    </>
  );
}
