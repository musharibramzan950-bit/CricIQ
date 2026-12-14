import React, { useEffect, useState } from "react";
import {
  Activity,
  Bookmark,
  Trash2,
  ArrowRight,
  RefreshCw,
  Check,
  Database,
  FlaskConical,
  Target,
  History,
  ChartColumn,
  Calendar,
  Info,
  Download,
} from "lucide-react";
import {
  Context,
  Match,
  api,
  useData,
  Load,
  Title,
  Choice,
  Tabs,
  Stats,
  Trend,
  saveFile,
  Button,
  Crest,
} from "./core";
import { Probability, Score } from "./predict";
export function Lab({ ctx }: { ctx: Context }) {
  const [model, set] = useState<any>(),
    [issue, fail] = useState(""),
    [format, form] = useState("T20"),
    [stage, select] = useState("Pre-match"),
    [index, focus] = useState(0),
    [pending, wait] = useState(false);
  async function refresh() {
    try {
      set(await api("models"));
    } catch (e: any) {
      fail(e.message);
    }
  }
  useEffect(() => {
    refresh();
  }, []);
  useEffect(() => {
    if (!model?.job.running) return;
    const id = setInterval(refresh, 3500);
    return () => clearInterval(id);
  }, [model?.job.running]);
  async function train() {
    wait(true);
    try {
      await api("retrain", {});
      await refresh();
    } catch (e: any) {
      ctx.notify(e.message);
    } finally {
      wait(false);
    }
  }
  if (!model) return <Load error={issue} />;
  const data = model.results[format + " / " + stage],
    winner = data.reports?.[index] || data.reports?.[0],
    shap = Object.entries<number>(data.shap || {})
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8);
  return (
    <>
      <section className="panel stack">
        <Title
          icon={FlaskConical}
          action={
            <Button busy={pending || model.job.running} onClick={train}>
              <RefreshCw size={15} />
              Retrain models
            </Button>
          }
        >
          Training history
        </Title>
        <p>
          {model.job.message} · {model.history.length} model version
          {model.history.length !== 1 ? "s" : ""} ·{" "}
          {model.history.join("  /  ")}
        </p>
        <p>
          Retraining uses the local cleaned dataset. The active version stays
          available while models fit. Keep the server running until training
          completes.
        </p>
        <div className="fields">
          <Choice
            label="Format"
            value={format}
            options={["T20", "ODI"]}
            onChange={(v) => {
              form(v);
              focus(0);
            }}
          />
          <Choice
            label="Prediction stage"
            value={stage}
            options={["Pre-match", "First innings", "Chase", "Player"]}
            onChange={(v) => {
              select(v);
              focus(0);
            }}
          />
        </div>
        <Stats
          items={["Train", "Calibration", "Validation", "Test"].map((k, i) => [
            k,
            data.sizes[i].toLocaleString(),
          ])}
        />
        <p>
          Chronological boundaries · {data.dates.join("  /  ")}.{" "}
          {stage === "Pre-match"
            ? "Each row is one match."
            : stage === "Player"
              ? "Each row represents one player appearance."
              : "Counts are innings snapshots. Matches on the same date stay together."}
        </p>
      </section>
      {winner && (
        <>
          <section className="panel stack">
            <Title icon={ChartColumn}>Model comparison</Title>
            <p>
              Selected by lowest validation log loss ·{" "}
              <strong className="lime">{data.winner}</strong>. Additional
              columns show held-out test results. Select a row for diagnostics.
            </p>
            <div className="tablewrap">
              <table>
                <thead>
                  <tr>
                    {[
                      "Algorithm",
                      "Val. loss",
                      "Accuracy",
                      "Precision",
                      "Recall",
                      "F1",
                      "ROC-AUC",
                      "Log loss",
                      "Brier",
                    ].map((x) => (
                      <th key={x}>{x}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.reports.map((r: any, i: number) => (
                    <tr
                      key={r.name}
                      className={index === i ? "chosen" : ""}
                      onClick={() => focus(i)}
                    >
                      <td>
                        <button onClick={() => focus(i)}>{r.name}</button>
                      </td>
                      {[
                        "validation",
                        "accuracy",
                        "precision",
                        "recall",
                        "f1",
                        "auc",
                        "loss",
                        "brier",
                      ].map((k) => (
                        <td key={k}>{r[k].toFixed(4)}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <div className="grid2">
            <section className="panel">
              <Title icon={Target}>Confusion matrix</Title>
              <p className="muted">
                {winner.name} · positive class is the batting team winning{" "}
                {stage === "Pre-match" ? "when batting first" : ""}.
              </p>
              <div className="matrix">
                {winner.matrix.flat().map((n: number, i: number) => (
                  <div key={i}>
                    <small>
                      {
                        [
                          "True negatives",
                          "False positives",
                          "False negatives",
                          "True positives",
                        ][i]
                      }
                    </small>
                    <b>{n}</b>
                  </div>
                ))}
              </div>
            </section>
            <section className="panel">
              <Title icon={Activity}>Calibration</Title>
              <p className="muted">
                Predicted vs observed win frequency · {winner.name}
              </p>
              <Trend
                data={winner.calibration.map((p: any) => ({
                  ...p,
                  x: p.predicted.toFixed(2),
                }))}
                fields={[
                  ["observed", "Observed"],
                  ["predicted", "Predicted"],
                ]}
                x="x"
                height={210}
                domain={[0, 1]}
              />
            </section>
          </div>
          <section className="panel">
            <Title icon={Activity}>Feature importance · TreeSHAP</Title>
            <p className="muted">
              Mean absolute contribution to the XGBoost log odds on up to 512
              validation rows. Larger values mean more influence in that model.
            </p>
            {shap.map(([k, v]) => (
              <div className="factor" key={k}>
                <span>{k}</span>
                <div>
                  <i style={{ width: (v / shap[0][1]) * 100 + "%" }} />
                </div>
                <b>{v.toFixed(3)}</b>
              </div>
            ))}
          </section>
        </>
      )}
      <section className="panel stack">
        <Title icon={ChartColumn}>Regression · XGBoost</Title>
        <p>
          {stage === "Pre-match"
            ? "First innings runs"
            : stage === "Player"
              ? "Per appearance, strike rate when batting"
              : "Remaining runs"}{" "}
          · residual bounds use the central 80% of pre-test errors.
        </p>
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                {[
                  "Target",
                  "Rows",
                  "MAE",
                  "RMSE",
                  "R²",
                  "Interval coverage",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.regression).map(([k, r]: any) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{r.n}</td>
                  <td>{r.mae.toFixed(2)}</td>
                  <td>{r.rmse.toFixed(2)}</td>
                  <td>{r.r2.toFixed(3)}</td>
                  <td>{(r.coverage * 100).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section className="panel stack">
        <Title icon={Database}>Cricsheet sample</Title>
        <p>
          {ctx.catalog.start} through {ctx.catalog.end} · men’s cricket. World
          Cup subsets are included in their respective international formats.
        </p>
        {Object.entries(ctx.catalog.manifest).map(([k, x]: any) => (
          <div className="between" key={k}>
            <b>{k}</b>
            <p>
              {x.retained} retained of {x.archive} · {x.archive - x.retained}{" "}
              excluded
            </p>
          </div>
        ))}
      </section>
    </>
  );
}
export function Saved({
  ctx,
  history = false,
}: {
  ctx: Context;
  history?: boolean;
}) {
  const [tab, view] = useState(history ? 1 : 0),
    [list, set] = useState<any>(),
    [id, open] = useState(0),
    [error, fail] = useState("");
  async function load() {
    try {
      set(await api("history"));
    } catch (e: any) {
      fail(e.message);
    }
  }
  useEffect(() => {
    load();
  }, []);
  async function edit(r: any, del = false) {
    if (del && !confirm("Delete this prediction from local history?")) return;
    try {
      await api(
        "history/" + r.id,
        del ? undefined : { favorite: !r.favorite },
        del ? "DELETE" : "PATCH",
      );
      await load();
    } catch (e: any) {
      ctx.notify(e.message);
    }
  }
  const rows = list?.filter((r: any) => tab || r.favorite);
  return (
    <>
      <div className="between">
        <Tabs current={tab} set={view} names={["Saved", "All history"]} />
        <button className="btn" onClick={() => ctx.nav("Match Predictor")}>
          New prediction <ArrowRight size={16} />
        </button>
      </div>
      {!rows ? (
        <Load error={error} />
      ) : !rows.length ? (
        <section className="panel empty">
          <Bookmark />
          <h3>{tab ? "No forecasts yet" : "No saved predictions yet"}</h3>
          <p>
            {tab
              ? "Run a prediction to add it to this history."
              : "Use Save prediction to keep a match here."}
          </p>
        </section>
      ) : (
        rows.map((r: any) => (
          <section className="panel stack" key={r.id}>
            <div className="between savedrow">
              <div>
                <h3>
                  {r.match.a} vs {r.match.b}
                </h3>
                <p>
                  {r.match.c} · {r.match.v} ·{" "}
                  {new Date(r.created).toLocaleString()}
                </p>
              </div>
              <div className="flex gap-2">
                <button
                  className="btn"
                  onClick={() => open(id === r.id ? 0 : r.id)}
                >
                  {id === r.id ? "Close" : "View"}
                </button>
                <button
                  title="Toggle saved"
                  className="btn"
                  onClick={() => edit(r)}
                >
                  <Bookmark
                    size={16}
                    fill={r.favorite ? "var(--lime)" : "none"}
                  />
                </button>
                <button
                  title="Delete"
                  className="btn"
                  onClick={() => edit(r, true)}
                >
                  <Trash2 size={16} />
                </button>
              </div>
            </div>
            {id === r.id && (
              <>
                <div className="grid2">
                  <Probability
                    a={r.match.a}
                    b={r.match.b}
                    p={r.result.p}
                    model={r.result.model}
                  />
                  <Score r={r.result} />
                </div>
                <p>
                  Toss · {r.match.toss || "Unknown"} /{" "}
                  {r.match.decision || "Unknown"} · Version {r.result.version}
                </p>
                <div className="between">
                  {saveFile(id)}
                  <button className="btn" onClick={() => ctx.goMatch(r.match)}>
                    Reopen match
                  </button>
                </div>
              </>
            )}
          </section>
        ))
      )}
    </>
  );
}
export function Dashboard({ ctx }: { ctx: Context }) {
  const c = ctx.catalog;
  return (
    <>
      <section className="panel stack">
        <Title icon={Database}>Historical coverage</Title>
        <Stats
          items={[
            ["Matches", c.matches.toLocaleString()],
            ["Competitions", 7],
            ["Start", c.start],
            ["Latest", c.end],
          ]}
        />
        <p>
          Cleaned Cricsheet archive · men’s limited-overs matches. The two World
          Cups are subsets of international cricket.
        </p>
      </section>
      <div className="grid2">
        <section className="panel">
          <Title icon={ChartColumn}>Competitions</Title>
          {Object.entries(c.competitions).map(([key, d]: any) => (
            <button
              className="dashitem"
              key={key}
              onClick={() => {
                ctx.change({ c: key });
                ctx.nav("Match Predictor");
              }}
            >
              <span>{d.label}</span>
              <b>{d.count}</b>
              <ArrowRight size={15} />
            </button>
          ))}
        </section>
        <section className="panel">
          <Title icon={Calendar}>Recent results</Title>
          {c.recent.slice(0, 6).map((r: any, i: number) => (
            <div key={i} className="note">
              <b>
                {r.teams[0]} {r.scores[0]} · {r.teams[1]} {r.scores[1]}
              </b>
              <p>
                {r.date} · {r.winner} won
              </p>
            </div>
          ))}
        </section>
      </div>
    </>
  );
}
export function Settings({ ctx }: { ctx: Context }) {
  const [comp, set] = useState(localStorage.getItem("comp") || "T20I"),
    [motion, toggle] = useState(localStorage.getItem("motion") === "off");
  return (
    <>
      <section className="panel stack">
        <Title icon={Activity}>Workspace preferences</Title>
        <Choice
          label="Default competition"
          value={comp}
          options={Object.entries(ctx.catalog.competitions).map(
            ([k, d]: any) => [k, d.label],
          )}
          onChange={set}
        />
        <label className="flex gap-3">
          <input
            type="checkbox"
            checked={motion}
            onChange={(e) => toggle(e.target.checked)}
          />
          Reduce animations
        </label>
        <Button
          onClick={() => {
            localStorage.setItem("comp", comp);
            localStorage.setItem("motion", motion ? "off" : "on");
            document.body.classList.toggle("reduce", motion);
            ctx.notify(
              "Preferences saved. Default competition applies on launch.",
            );
          }}
        >
          <Check size={15} />
          Save preferences
        </Button>
      </section>
      <section className="panel stack">
        <Title icon={Info}>About CricIQ</Title>
        <p>
          Local edition 1.0 · Model {ctx.catalog.version}. Match history is
          stored in SQLite on this computer. Live scores use manual input or an
          optional JSON endpoint.
        </p>
        <p>
          Contains information from Cricsheet, available under the Open Data
          Commons Attribution License. Team identities belong to their
          respective owners. See the bundled documentation for coverage, methods
          and image credits.
        </p>
        <div className="flex gap-2 flex-wrap">
          <a className="btn" href="/docs" target="_blank">
            API documentation
          </a>
          <a className="btn" href="https://cricsheet.org/" target="_blank">
            Cricsheet
          </a>
          <button className="btn" onClick={() => ctx.nav("Model Lab")}>
            Model Lab
          </button>
        </div>
      </section>
    </>
  );
}
