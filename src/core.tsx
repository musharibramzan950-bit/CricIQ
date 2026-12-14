import React, { useState, useEffect } from "react";
import {
  ChevronDown,
  LoaderCircle,
  MapPin,
  Trophy,
  Users,
  Check,
  AlertCircle,
  ChevronRight,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
} from "recharts";
export type Match = {
  c: string;
  a: string;
  b: string;
  v: string;
  toss: string;
  decision: string;
  xa: string[];
  xb: string[];
};
export type Context = {
  m: Match;
  change: (data: Partial<Match>) => void;
  nav: (page: string) => void;
  catalog: any;
  notify: (msg: string) => void;
  players: any;
  goMatch: (match: Match) => void;
};
export const green = "#b2f957",
  blue = "#39d3fa";
export const tip = {
  backgroundColor: "#182432",
  border: "1px solid #324150",
  borderRadius: 10,
  fontSize: 12,
  color: "white",
};
export const axis = {
  stroke: "#91a0b2",
  tickLine: false,
  axisLine: false,
  fontSize: 11,
};
export const blank = { toss: "", decision: "", xa: [], xb: [] };
export let media: Record<string, string> = {};
const flags: Record<string, string> = {
  Pakistan: "pk",
  India: "in",
  Australia: "au",
  England: "gb-eng",
  "New Zealand": "nz",
  "South Africa": "za",
  Bangladesh: "bd",
  "Sri Lanka": "lk",
  Ireland: "ie",
  Zimbabwe: "zw",
  Netherlands: "nl",
  "United States of America": "us",
  Scotland: "gb-sct",
  "United Arab Emirates": "ae",
  Oman: "om",
  Nepal: "np",
  Namibia: "na",
  Canada: "ca",
  "Hong Kong": "hk",
  Afghanistan: "af",
  Malaysia: "my",
  Kenya: "ke",
  Rwanda: "rw",
  Uganda: "ug",
  Bahrain: "bh",
  Singapore: "sg",
  Indonesia: "id",
  "Papua New Guinea": "pg",
  Jersey: "je",
  Bermuda: "bm",
};
export function setMedia(x: any) {
  media = x;
  media["United States of America"] = media["United States"];
}
export function Crest({
  name,
  flag = false,
  face = false,
}: {
  name: string;
  flag?: boolean;
  face?: boolean;
}) {
  const src =
    flags[name] && (flag || !media[name])
      ? "flags/" + flags[name] + ".svg"
      : media[name];
  return src ? (
    <img
      src={"/" + src}
      alt={name}
      className={face ? "face" : flag ? "flag" : "crest"}
    />
  ) : (
    <span className={face ? "face initials" : "badge initials"}>
      {name
        .split(" ")
        .map((x) => x[0])
        .join("")
        .substring(0, 3)}
    </span>
  );
}
export async function api(path: string, body?: any, method?: string) {
  const res = await fetch("/api/" + path, {
    method: method || (body ? "POST" : "GET"),
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json();
  if (!res.ok)
    throw Error(
      Array.isArray(data.detail)
        ? data.detail.map((x: any) => x.loc.at(-1) + " " + x.msg).join(". ")
        : data.detail || "Unable to load the data.",
    );
  return data;
}
export function useData(path: string, body?: any, debounce = 0) {
  const [state, set] = useState<any>({});
  const key = JSON.stringify([path, body]);
  useEffect(() => {
    if (!path) return;
    let live = true;
    const id = setTimeout(
      () =>
        api(path, body)
          .then((data) => live && set({ data, key }))
          .catch((e) => live && set({ error: e.message, key })),
      debounce,
    );
    return () => {
      live = false;
      clearTimeout(id);
    };
  }, [key]);
  return path && key === state.key ? state : {};
}
export function Load({ error }: { error?: string }) {
  return error ? (
    <div role="alert" className="error">
      <AlertCircle size={17} />
      {error}
    </div>
  ) : (
    <div className="skeleton">
      <LoaderCircle size={22} className="animate-spin" /> Loading analysis
    </div>
  );
}
export function Choice({
  label,
  value,
  options,
  onChange,
  icon: Icon,
  classes = "",
  empty,
  display,
}: {
  label: string;
  value: string;
  options: any[];
  onChange: (v: string) => void;
  icon?: any;
  classes?: string;
  empty?: string;
  display?: string;
}) {
  const list = options.map((o) => (typeof o === "string" ? [o, o] : o));
  return (
    <label className={"choice " + classes}>
      {Icon && <Icon size={18} />}
      <div className="min-w-0">
        <small>{label}</small>
        <strong>
          {display || list.find((o) => o[0] === value)?.[1] || empty || value}
        </strong>
      </div>
      <ChevronDown size={15} />
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {empty && <option value="">{empty}</option>}
        {list.map((o) => (
          <option key={o[0]} value={o[0]}>
            {o[1]}
          </option>
        ))}
      </select>
    </label>
  );
}
export function Comp({
  ctx,
  classes = "",
}: {
  ctx: Context;
  classes?: string;
}) {
  const { m, change, catalog } = ctx;
  return (
    <Choice
      classes={classes}
      label="Competition"
      icon={Trophy}
      value={m.c}
      options={Object.entries(catalog.competitions).map(([id, c]: any) => [
        id,
        c.label,
      ])}
      onChange={(c) => change({ c })}
    />
  );
}
export function Ground({ ctx }: { ctx: Context }) {
  return (
    <Choice
      label="Venue"
      icon={MapPin}
      value={ctx.m.v}
      options={ctx.catalog.competitions[ctx.m.c].venues}
      onChange={(v) => ctx.change({ v })}
    />
  );
}
export function Filters({
  ctx,
  mode = "teams",
}: {
  ctx: Context;
  mode?: string;
}) {
  const { m, catalog, change } = ctx,
    d = catalog.competitions[m.c];
  return (
    <div className="panel filters">
      <Comp ctx={ctx} />
      {mode !== "cup" && (
        <>
          <Choice
            label={mode === "live" ? "Batting team" : "Team A"}
            value={m.a}
            options={d.teams.filter((t: string) => t !== m.b)}
            onChange={(a) => change({ a })}
          />
          <Choice
            label={mode === "live" ? "Bowling team" : "Team B"}
            value={m.b}
            options={d.teams.filter((t: string) => t !== m.a)}
            onChange={(b) => change({ b })}
          />
        </>
      )}
      <Ground ctx={ctx} />
    </div>
  );
}
export function Form({ form }: { form: number[] }) {
  return (
    <div
      className="form"
      title="Last five completed matches, most recent on the right"
    >
      {form.map((w, i) => (
        <span key={i} className={w ? "win" : "loss"}>
          {w ? "W" : "L"}
        </span>
      ))}
    </div>
  );
}
export function Title({ icon: Icon, children, action }: any) {
  return (
    <div className="title">
      {Icon && <Icon size={19} />}
      <h3>{children}</h3>
      {action}
    </div>
  );
}
export function Stats({ items }: { items: any[] }) {
  return (
    <div className="stats">
      {items.map(([k, v]) => (
        <div key={k}>
          <small>{k}</small>
          <b>{v ?? "—"}</b>
        </div>
      ))}
    </div>
  );
}
export function Trend({ data, fields, x = "date", height = 240, domain }: any) {
  return (
    <div className="chart" style={{ height }}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ left: -12, right: 16, top: 12 }}>
          <CartesianGrid vertical={false} stroke="#253340" />
          <XAxis dataKey={x} minTickGap={30} {...axis} />
          <YAxis {...axis} domain={domain} />
          <Tooltip contentStyle={tip} />
          {fields.length > 1 && <Legend />}
          {fields.map(([k, label, color]: any, i: number) => (
            <Line
              key={k}
              name={label}
              dataKey={k}
              strokeWidth={2.5}
              stroke={color || [green, blue][i]}
              type="monotone"
              dot={{ r: 3 }}
              isAnimationActive={false}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
export function Tabs({ names, current, set }: any) {
  return (
    <div className="tabs">
      {names.map((n: string, i: number) => (
        <button
          key={n}
          className={current === i ? "active" : ""}
          onClick={() => set(i)}
        >
          {n}
        </button>
      ))}
    </div>
  );
}
export function names(list: any[]) {
  return list.map((p) => [p.id, p.name]);
}
export function Button({ busy, children, ...props }: any) {
  return (
    <button className="primary" disabled={busy} {...props}>
      {busy ? <LoaderCircle className="animate-spin" size={18} /> : null}
      {children}
    </button>
  );
}
export function saveFile(id: number) {
  return (
    <div className="flex gap-2">
      {["pdf", "csv"].map((ext) => (
        <a
          className="btn"
          key={ext}
          href={"/api/history/" + id + "/report." + ext}
          download
        >
          {ext.toUpperCase()}
        </a>
      ))}
    </div>
  );
}
