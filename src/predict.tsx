import React, { useState, useEffect, useRef } from "react";
import { motion } from "framer-motion";
import {
  Zap,
  ArrowLeftRight,
  Users,
  ChevronDown,
  Coins,
  Target,
  BarChart3,
  Sparkles,
  Bookmark,
  Activity,
  TrendingUp,
  MapPin,
  Download,
  X,
  Check,
  ArrowRight,
  Info,
  ChartNoAxesCombined,
  ChartPie,
  Radio,
} from "lucide-react";
import {
  api,
  Context,
  Match,
  Load,
  Crest,
  Choice,
  Comp,
  Ground,
  Form,
  useData,
  Title,
  Stats,
  Button,
  saveFile,
  Trend,
  Tabs,
  Filters,
  names,
  media,
} from "./core";
export function Probability({ p, a, b, model }: any) {
  return (
    <section className="panel probability">
      <Title icon={ChartPie}>Win probability</Title>
      <div className="pair">
        {[a, b].map((t, i) => (
          <div key={t}>
            <div className="country">
              <Crest flag name={t} />
              {t}
            </div>
            <b>
              {(i ? 100 - p : p).toFixed(1)}
              <span>%</span>
            </b>
          </div>
        ))}
      </div>
      <div className="track" aria-label="Probability split">
        <motion.div
          initial={{ width: 0 }}
          animate={{ width: p + "%" }}
          transition={{ duration: 0.7 }}
        />
      </div>
      {model && <p className="muted">Calibrated model · {model}</p>}
    </section>
  );
}
export function Score({ r }: any) {
  const [show, set] = useState(false);
  return (
    <section className="panel score">
      <Title
        icon={TrendingUp}
        action={
          <button
            className="icon"
            title="How the interval is estimated"
            onClick={() => set(!show)}
          >
            <Info size={16} />
          </button>
        }
      >
        Projected 1st innings
      </Title>
      <div className="scorebody">
        <div>
          <b>{r.score}</b> <span>runs</span>
          <p>
            Range{" "}
            <strong>
              {r.low} – {r.high}
            </strong>
          </p>
        </div>
        <div
          className="distribution"
          aria-label="Historical validation error distribution"
        >
          {(r.density || []).map((value: number, i: number) => (
            <motion.i
              key={i}
              title={
                Math.round(r.score + r.edges[i]) +
                " to " +
                Math.round(r.score + r.edges[i + 1]) +
                " runs · " +
                value +
                " observations"
              }
              initial={{ height: 0 }}
              animate={{
                height:
                  Math.max(3, (value / Math.max(...r.density)) * 100) + "%",
              }}
              transition={{ duration: 0.45, delay: i * 0.012 }}
              style={{
                opacity:
                  r.score + r.edges[i] < r.low || r.score + r.edges[i] > r.high
                    ? 0.24
                    : 1,
              }}
            />
          ))}
        </div>
      </div>
      <p className="muted">
        {show
          ? "Bounds use the 10th and 90th percentiles of historical validation errors. Bars show validation errors shifted by the projection."
          : r.batting
            ? r.batting + " batting first"
            : "Averaged across batting orders"}
      </p>
    </section>
  );
}
function Lineup({ ctx, close }: any) {
  const [tab, set] = useState(0),
    [picks, pick] = useState<string[][]>([ctx.m.xa, ctx.m.xb]),
    { m, players } = ctx;
  const data = players.data?.[tab],
    sel = picks[tab],
    error =
      picks.some((a) => a.length !== 0 && a.length !== 11) ||
      picks[0].some((x) => picks[1].includes(x));
  function update(next: string[]) {
    pick(picks.map((a, i) => (i === tab ? next : a)));
  }
  async function suggest() {
    try {
      const d = await api("xi", {
        ...m,
        a: tab ? m.b : m.a,
        b: tab ? m.a : m.b,
        xa: [],
        xb: picks[1 - tab],
      });
      update(d.players.map((p: any) => p.id));
    } catch (e: any) {
      ctx.notify(e.message);
    }
  }
  return (
    <div className="shade" onClick={close}>
      <section className="panel modal" onClick={(e) => e.stopPropagation()}>
        <Title
          icon={Users}
          action={
            <button aria-label="Close" onClick={close}>
              <X size={18} />
            </button>
          }
        >
          Playing XI
        </Title>
        <Tabs names={[m.a, m.b]} current={tab} set={set} />
        <p className="muted">
          Select 11 per side or leave a side empty to use its latest lineup.
          Historical squads may include former players.
        </p>
        <div className="between">
          <b>{sel.length} / 11</b>
          <button onClick={suggest}>Suggest XI</button>
          <button onClick={() => update([])}>Reset</button>
        </div>
        <div className="roster">
          {data ? (
            data.map((p: any) => (
              <label key={p.id}>
                <input
                  type="checkbox"
                  disabled={!sel.includes(p.id) && sel.length >= 11}
                  checked={sel.includes(p.id)}
                  onChange={(e) =>
                    update(
                      e.target.checked
                        ? [...sel, p.id]
                        : sel.filter((k) => k !== p.id),
                    )
                  }
                />
                {p.name}
                <small>{p.role}</small>
              </label>
            ))
          ) : (
            <Load error={players.error} />
          )}
        </div>
        {error && (
          <p className="muted">Complete each XI without shared players.</p>
        )}
        <Button
          disabled={error}
          onClick={() => {
            ctx.change({ xa: picks[0], xb: picks[1] });
            close();
          }}
        >
          Apply lineups
        </Button>
      </section>
    </div>
  );
}
export function Stadium({ ctx, run, busy, label = "Predict Match" }: any) {
  const { m, catalog, change } = ctx,
    d = catalog.competitions[m.c];
  const [editor, edit] = useState(false);
  const form = useData("teams", m);
  function side(i: number) {
    const t = i ? m.b : m.a;
    return (
      <div className={"side side" + i}>
        <Crest name={t} />
        <Choice
          classes={"teamname " + (t.length > 13 ? "long" : "")}
          label={i ? "Team B" : "Team A"}
          value={t}
          options={d.teams.filter((n: string) => n !== (i ? m.a : m.b))}
          onChange={(n) => change(i ? { b: n } : { a: n })}
        />
        {form.data ? (
          <Form form={form.data[i].form} />
        ) : (
          <div className="form" />
        )}
      </div>
    );
  }
  return (
    <>
      <section className="stadium">
        <div className="pitch">
          <div className="between setup">
            <Comp ctx={ctx} classes="league" />
            <button className="glass" onClick={() => edit(true)}>
              <Users size={16} />
              {m.xa.length || m.xb.length ? "Edit Playing XI" : "Playing XI"}
              <ChevronDown size={14} />
            </button>
          </div>
          <div className="duel">
            {side(0)}
            <div className="versus">
              <em>VS</em>
              <button
                className="swap"
                title="Swap teams"
                aria-label="Swap teams"
                onClick={() =>
                  change({
                    a: m.b,
                    b: m.a,
                    xa: m.xb,
                    xb: m.xa,
                    toss: m.toss,
                    decision: m.decision,
                  })
                }
              >
                <ArrowLeftRight size={16} />
              </button>
            </div>
            {side(1)}
          </div>
        </div>
        <div className="matchbar">
          <Ground ctx={ctx} />
          <Choice
            label="Toss winner"
            icon={Coins}
            value={m.toss}
            options={[m.a, m.b]}
            empty="Unknown"
            onChange={(toss) => change({ toss })}
          />
          <Choice
            label="Decision"
            icon={Target}
            value={m.decision}
            options={[
              ["bat", "Bat first"],
              ["field", "Bowl first"],
            ]}
            empty="Unknown"
            onChange={(decision) => change({ decision })}
          />
          <Button busy={busy} onClick={run}>
            {!busy && <Zap size={18} fill="currentColor" />}
            {busy ? "Calculating…" : label}
          </Button>
        </div>
      </section>
      {editor && <Lineup ctx={ctx} close={() => edit(false)} />}
    </>
  );
}
function Analysis({ ctx, r }: any) {
  const [a, b] = r.teams;
  const players = ctx.players.data;
  const max = Math.max(0.01, ...r.factors.map((x: any) => Math.abs(x.value)));
  return (
    <>
      <div className="grid2 wide">
        <Probability a={a.name} b={b.name} p={r.p} model={r.model} />
        <Score r={r} />
      </div>
      <div className="grid2 wide">
        <section className="panel">
          <Title icon={ChartNoAxesCombined}>Prediction factors</Title>
          <p className="muted">
            Estimated shifts in {a.name}’s chance of winning, in percentage
            points.
          </p>
          {r.factors.slice(0, 5).map((x: any) => (
            <div className="factor" key={x.label}>
              <span>{x.label}</span>
              <div>
                <i
                  style={{
                    width: (Math.abs(x.value) / max) * 100 + "%",
                    background: x.value < 0 ? "var(--blue)" : "var(--lime)",
                  }}
                />
              </div>
              <strong className={x.value < 0 ? "blue" : "lime"}>
                {x.value > 0 ? "+" : ""}
                {x.value}
              </strong>
            </div>
          ))}
        </section>
        <section className="panel">
          <Title icon={Activity}>Tactical analysis</Title>
          <div className="note">
            <b>Head to head</b>
            <p>
              {a.h2h.played
                ? a.name +
                  " have won " +
                  a.h2h.won +
                  " of " +
                  a.h2h.played +
                  " meetings in this format."
                : "No previous meetings in this sample."}
            </p>
          </div>
          <div className="note">
            <b>Death overs</b>
            <p>
              {a.death === b.death
                ? "Both teams score at the same rate."
                : (a.death > b.death ? a.name : b.name) +
                  " score faster in the final phase."}{" "}
              Recent rates are {a.death} and {b.death} runs per over
              respectively.
            </p>
          </div>
          <div className="note">
            <b>Venue conditions</b>
            <p>
              First innings average {r.venue.average} runs here. Teams defended
              their total in {r.venue.defended}% of {r.venue.games} matches.
            </p>
          </div>
        </section>
      </div>
      <section className="panel">
        <Title
          icon={Users}
          action={
            <button
              className="link"
              onClick={() => ctx.nav("Player Analytics")}
            >
              Compare <ArrowRight size={15} />
            </button>
          }
        >
          Key players
        </Title>
        {players ? (
          <div className="players">
            {players.map((pool: any[], i: number) => {
              const ids = i ? ctx.m.xb : ctx.m.xa;
              return [
                ...(ids.length
                  ? pool.filter((p) => ids.includes(p.id))
                  : pool.slice(0, 18)),
              ]
                .sort((a, b) => b.rating - a.rating)
                .slice(0, 2)
                .map((p) => (
                  <div className="person" key={p.id + i}>
                    <Crest name={p.name} face />
                    <div>
                      <b>{p.name}</b>
                      <small>
                        {p.runs.toFixed(1)} runs · {p.wickets.toFixed(1)} wkts
                      </small>
                    </div>
                  </div>
                ));
            })}
          </div>
        ) : (
          <Load error={ctx.players.error} />
        )}
        <p className="muted">
          Projected contributions from the chosen XI or recent squad, assuming
          their team bats first.
        </p>
      </section>
    </>
  );
}
export function Predictor({ ctx }: { ctx: Context }) {
  const { m, notify } = ctx;
  const [result, set] = useState<any>(null),
    [busy, wait] = useState(false),
    [saved, mark] = useState(false),
    [report, toggle] = useState(false),
    [error, fail] = useState(""),
    [tick, bump] = useState(0);
  const key = JSON.stringify(m),
    ref = useRef(0),
    section = useRef<HTMLDivElement>(null);
  async function run(preview = false, save = false) {
    const token = ++ref.current;
    wait(true);
    fail("");
    toggle(false);
    try {
      const d = await api("predict" + (preview ? "?record=false" : ""), m);
      if (token !== ref.current) return;
      set(d);
      mark(false);
      bump((x) => x + 1);
      if (save) {
        await api("history/" + d.id, { favorite: true }, "PATCH");
        mark(true);
        notify("Saved to predictions");
      } else if (!preview) {
        notify("Prediction added to history");
        setTimeout(
          () =>
            section.current?.scrollIntoView({
              block: "nearest",
              behavior: "smooth",
            }),
          150,
        );
      }
    } catch (e: any) {
      if (token === ref.current) fail(e.message);
    } finally {
      if (token === ref.current) wait(false);
    }
  }
  useEffect(() => {
    set(null);
    run(true);
  }, [key]);
  async function star() {
    if (!result.id) return run(false, true);
    try {
      await api("history/" + result.id, { favorite: !saved }, "PATCH");
      mark(!saved);
      notify(saved ? "Removed from saved predictions" : "Saved to predictions");
    } catch (e: any) {
      notify(e.message);
    }
  }
  return (
    <>
      <Stadium ctx={ctx} run={() => run()} busy={busy} />
      <div className="insightbar" ref={section}>
        <h2>Prediction insights</h2>
        <div className="flex gap-2">
          {result?.id && (
            <button
              className="icon btn"
              title="Export report"
              aria-label="Export report"
              onClick={() => toggle(!report)}
            >
              <Download size={17} />
            </button>
          )}
          <button
            className={"save btn " + (saved ? "lime" : "")}
            disabled={!result || busy}
            onClick={star}
          >
            <Bookmark size={16} fill={saved ? "currentColor" : "none"} />
            {saved ? "Saved" : "Save prediction"}
          </button>
        </div>
      </div>
      {report && result?.id && (
        <div className="flex justify-end">{saveFile(result.id)}</div>
      )}
      {error || !result ? (
        <Load error={error} />
      ) : (
        <motion.div
          className="stack"
          key={tick}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <Analysis ctx={ctx} r={result} />
        </motion.div>
      )}
    </>
  );
}
