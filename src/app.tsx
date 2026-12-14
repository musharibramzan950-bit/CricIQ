import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import { motion, MotionConfig } from "framer-motion";
import {
  LayoutDashboard,
  Crosshair,
  Radio,
  PlayCircle,
  Users,
  ChartNoAxesCombined,
  FlaskConical,
  Settings as Gear,
  Bookmark,
  History,
  Menu,
  X,
  SlidersHorizontal,
  Trophy,
  ArrowLeftRight,
  PanelLeftClose,
  PanelLeftOpen,
  ChevronRight,
  CheckCircle2,
  ShieldCheck,
  Database,
  Activity,
  Cpu,
  UserRoundSearch,
  Swords,
  Target,
  UserRoundCheck,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import "@fontsource/barlow-condensed/800-italic.css";
import "./style.css";
import { api, Match, Context, useData, blank, Load, setMedia } from "./core";
import { Predictor } from "./predict";
import { Live, Simulator, Tournament } from "./matches";
import { Players, Teams, XI } from "./analysis";
import { Lab, Saved, Dashboard, Settings } from "./library";
const pages: any = {
  Dashboard: [LayoutDashboard, Dashboard],
  "Match Predictor": [Crosshair, Predictor],
  "Live Predictor": [Radio, Live],
  "Match Simulator": [PlayCircle, Simulator],
  "Player Analytics": [UserRoundSearch, Players],
  "Team Comparison": [Swords, Teams],
  "Playing XI": [Users, XI],
  "Tournament Simulator": [Trophy, Tournament],
  "Model Lab": [FlaskConical, Lab],
  "Saved Predictions": [Bookmark, Saved],
  Settings: [Gear, Settings],
  "Prediction History": [History, Saved],
};
const groups = [
  ["Workspace", 0, 4],
  ["Analytics", 4, 8],
  ["Library", 8, 10],
] as const;
function defaults(c: string, cat: any): Match {
  const d = cat.competitions[c];
  const [a, b] =
    d.teams.includes("Pakistan") && d.teams.includes("India")
      ? ["Pakistan", "India"]
      : d.teams;
  const v =
    d.venues.find(
      (v: string) => v === "Dubai International Cricket Stadium" && c !== "PSL",
    ) || d.venues[0];
  return { c, a, b, v, ...blank };
}
const readPage = () =>
  Object.keys(pages).find(
    (x) => x.toLowerCase().replaceAll(" ", "-") === location.hash.slice(1),
  ) || "Match Predictor";
function App({ catalog }: any) {
  const [page, select] = useState(readPage),
    [open, toggle] = useState(false),
    [compact, collapse] = useState(false),
    [msg, note] = useState(""),
    [m, update] = useState(() =>
      defaults(localStorage.getItem("comp") || "T20I", catalog),
    );
  const timer = useRef<number>(0);
  function notify(s: string) {
    note(s);
    clearTimeout(timer.current);
    timer.current = window.setTimeout(() => note(""), 3800);
  }
  function nav(s: string) {
    select(s);
    location.hash = s.toLowerCase().replaceAll(" ", "-");
    toggle(false);
    window.scrollTo(0, 0);
  }
  useEffect(() => {
    const listener = () => select(readPage());
    window.addEventListener("hashchange", listener);
    return () => window.removeEventListener("hashchange", listener);
  }, []);
  function change(p: Partial<Match>) {
    update((old: Match) =>
      p.c
        ? defaults(p.c, catalog)
        : { ...old, ...(p.a || p.b ? blank : {}), ...p },
    );
  }
  const players = useData(
    [
      "Match Predictor",
      "Playing XI",
      "Player Analytics",
      "Live Predictor",
      "Match Simulator",
    ].includes(page)
      ? "players"
      : "",
    { c: m.c, a: m.a, b: m.b, v: m.v },
  );
  const ctx: Context = {
    m,
    change,
    nav,
    catalog,
    notify,
    players,
    goMatch: (row) => {
      update(row);
      nav("Match Predictor");
    },
  };
  const [Icon, Body] = pages[page];
  function link(k: string) {
    const Entry = pages[k][0],
      active = k === page;
    return (
      <button
        key={k}
        title={k}
        aria-label={k}
        aria-current={active ? "page" : undefined}
        className={"navitem " + (active ? "active" : "")}
        onClick={() => nav(k)}
      >
        <Entry size={18} strokeWidth={1.8} />
        <span>{k}</span>
        {k === "Live Predictor" && <i className="liveDot" />}
      </button>
    );
  }
  return (
    <MotionConfig
      reducedMotion={
        document.body.classList.contains("reduce") ? "always" : "user"
      }
    >
      <div
        className={
          "shell " + (open ? "opened " : "") + (compact ? "compact" : "")
        }
      >
        {open && <div className="overlay" onClick={() => toggle(false)} />}
        <aside>
          <div className="brand">
            <button onClick={() => nav("Dashboard")}>
              <img src="/logo.svg" alt="" />
              <span>
                Cric<em>IQ</em>
              </span>
            </button>
            <button
              className="mobile"
              aria-label="Close menu"
              onClick={() => toggle(false)}
            >
              <X size={20} />
            </button>
          </div>
          <nav>
            {groups.map(([g, i, j]) => (
              <div key={g} className="group">
                <small>{g}</small>
                {Object.keys(pages).slice(i, j).map(link)}
              </div>
            ))}
          </nav>
          <div className="navend">
            {link("Settings")}
            <div className="health">
              <span className="statusdot" />
              <div>
                <strong>Models online</strong>
                <small>
                  {catalog.matches.toLocaleString()} matches indexed
                </small>
              </div>
            </div>
          </div>
        </aside>
        <main>
          <header>
            <div className="headleft">
              <button
                className="mobile"
                aria-label="Menu"
                onClick={() => toggle(true)}
              >
                <Menu size={22} />
              </button>
              <button
                className="sidebar-toggle"
                title="Toggle sidebar"
                onClick={() => collapse(!compact)}
              >
                {compact ? (
                  <PanelLeftOpen size={19} />
                ) : (
                  <PanelLeftClose size={19} />
                )}
              </button>
              <h1>{page}</h1>
            </div>
            <div className="headright">
              <button
                className="btn history"
                onClick={() => nav("Prediction History")}
                aria-label="Prediction history"
              >
                <History size={16} />
                <span>History</span>
              </button>
              <button
                className="topsetting"
                onClick={() => nav("Settings")}
                title="Workspace preferences"
              >
                <SlidersHorizontal size={18} />
              </button>
            </div>
          </header>
          <motion.div
            className="content stack"
            initial={{ opacity: 0.45 }}
            animate={{ opacity: 1 }}
            key={page}
          >
            <Body ctx={ctx} history={page === "Prediction History"} />
            <footer>
              Historical data by{" "}
              <a href="https://cricsheet.org/" target="_blank">
                Cricsheet
              </a>{" "}
              · Through {catalog.end} · Predictions are estimates
            </footer>
          </motion.div>
        </main>
        {msg && (
          <div role="status" className="toast" onClick={() => note("")}>
            <CheckCircle2 size={18} />
            {msg}
          </div>
        )}
      </div>
    </MotionConfig>
  );
}
function Boot() {
  const [catalog, set] = useState(),
    [error, fail] = useState("");
  useEffect(() => {
    document.body.classList.toggle(
      "reduce",
      localStorage.getItem("motion") === "off",
    );
    Promise.all([api("catalog"), fetch("/media.json").then((x) => x.json())])
      .then(([cat, m]) => {
        setMedia(m);
        set(cat);
      })
      .catch((e) => fail(e.message));
  }, []);
  return catalog ? (
    <App catalog={catalog} />
  ) : (
    <div className="boot">
      <img src="/logo.svg" width={55} alt="CricIQ" />
      <Load error={error} />
      {error && <button onClick={() => location.reload()}>Retry</button>}
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<Boot />);
