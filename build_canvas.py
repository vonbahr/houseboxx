"""Generera ny houseboxx-valuator canvas (innerstads-ettor)."""
import json, datetime

model = json.load(open("data/ettor_model.json"))
ranking = json.load(open("data/ettor_ranking.json"))

# comps: senaste sålda per område ur raw-datan
rows = []
for i in (1, 2, 3):
    for addr, area, price, yta, kvm, date, chg in json.load(open(f"data/ettor_p{i}.json")):
        if yta > 90: yta = round(price / (kvm or 1), 1)
        if not (10 <= yta <= 90): continue
        rows.append((addr, area, price, yta, date))
rows.sort(key=lambda r: r[4], reverse=True)
comps = []
for addr, area, price, yta, date in rows:
    o = "Östermalm" if "östermalm" in (area or "").lower() or "karlaplan" in (area or "").lower() else ("Norrmalm" if "norrmalm" in (area or "").lower() or "city" in (area or "").lower() else "Vasastan")
    comps.append({"a": addr, "o": o, "p": price, "y": yta, "d": date, "k": round(price / yta / 1000)})
comps = comps[:24]

trend = model["trend"]
medians = model["area_medians"]

app = '''---
name: "houseboxx-valuator"
title: "Houseboxx Värderare — Etor i innerstaden"
type: "react"
---

import React, { useMemo, useState } from "react";

const MODEL = __MODEL__;
const COMPS = __COMPS__;
const RANK = __RANK__;

const OMRADEN = ["Östermalm", "Vasastan", "Norrmalm"];
const MONTH_NOW = 23; // 2026-11

const fmt = (n) => new Intl.NumberFormat("sv-SE", { maximumFractionDigits: 0 }).format(Math.round(n));
const kr = (n) => fmt(n) + " kr";

function predictValue(d) {
  const f = {
    living_area: d.yta || NaN,
    "område": d.omrade || "Vasastan",
    month: MONTH_NOW,
    area_median_px_kvm: MODEL.area_medians[d.omrade] || NaN,
  };
  const x = MODEL.features.map(({ name, cat }) => {
    const v = f[name];
    if (cat) {
      const list = MODEL.cats[name] || [];
      const i = list.indexOf(String(v));
      return i >= 0 ? i : -1;
    }
    const n = Number(v);
    return Number.isFinite(n) ? n : NaN;
  });
  const walk = (t) => {
    if (t.length === 1) return t[0];
    const [fi, thr, l, r] = t;
    const v = x[fi];
    return walk(v === v && v <= thr ? l : r);
  };
  let p = MODEL.base;
  for (const t of MODEL.trees) p += MODEL.lr * walk(t);
  return p;
}

function Card({ title, children }) {
  return (
    <div style={{ background: "#fff", borderRadius: 12, padding: 16, boxShadow: "0 1px 4px rgba(0,0,0,0.08)" }}>
      <div style={{ fontWeight: 600, marginBottom: 8, fontSize: 15 }}>{title}</div>
      {children}
    </div>
  );
}

const inp = { width: "100%", padding: 8, borderRadius: 8, border: "1px solid #ccc", fontSize: 14, boxSizing: "border-box" };

export default function App() {
  const [omrade, setOmrade] = useState("Vasastan");
  const [yta, setYta] = useState(28);
  const [utrop, setUtrop] = useState(3500000);

  const pred = useMemo(() => predictValue({ omrade, yta, utrop }), [omrade, yta, utrop]);
  const edge = 100 * (pred - utrop) / utrop;
  const predKvm = pred / yta;
  const utropKvm = utrop / yta;

  const trendRows = useMemo(() => {
    const t = MODEL.trend[omrade] || {};
    const qs = Object.keys(t).sort();
    const first = t[qs[0]], last = t[qs[qs.length - 1]];
    return { qs, t, dev: 100 * (last - first) / first };
  }, [omrade]);

  const compsArea = COMPS.filter(c => c.o === omrade).slice(0, 8);
  const rankArea = RANK.filter(r => r.omrade === omrade).sort((a, b) => b.edge - a.edge);

  const ltv = (price) => {
    const loan = price * 0.85;
    const r = 0.035, amort = loan / (price * 0.85) > 0.7 ? 0.02 : 0.01;
    const months = 30 * 12;
    const m = loan * r / 12;
    const tot = loan * (1 + r) ** months;
    const pay = tot * r / 12 / ((1 + r) ** months - 1);
    return { loan, pay: pay + loan * amort / 12, amort: loan * amort / 12 };
  };
  const fin = ltv(pred);

  return (
    <div style={{ fontFamily: "system-ui, sans-serif", background: "#f4f5f7", minHeight: "100vh", padding: 20, color: "#1a1a1a" }}>
      <h2 style={{ margin: "0 0 4px" }}>Houseboxx Värderare</h2>
      <div style={{ color: "#666", marginBottom: 16, fontSize: 14 }}>
        Ettor i Östermalm, Vasastan och Norrmalm. Modell tränad på {MODEL.n} sålda ettor ({MODEL.range[0]} till {MODEL.range[1]}), testfel ca 9%. SCB publicerar inte längre bostadsrättsprisindex, därför används den egna transaktionsdatans kvartalsmedian.
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, maxWidth: 1000 }}>
        <Card title="Indata">
          <label style={{ fontSize: 13, color: "#555" }}>Område</label>
          <select value={omrade} onChange={e => setOmrade(e.target.value)} style={inp}>
            {OMRADEN.map(o => <option key={o}>{o}</option>)}
          </select>
          <div style={{ height: 8 }} />
          <label style={{ fontSize: 13, color: "#555" }}>Boarea (m²)</label>
          <input type="number" value={yta} onChange={e => setYta(Math.max(10, +e.target.value || 0))} style={inp} />
          <div style={{ height: 8 }} />
          <label style={{ fontSize: 13, color: "#555" }}>Utropspris (kr)</label>
          <input type="number" value={utrop} onChange={e => setUtrop(Math.max(0, +e.target.value || 0))} style={inp} />
        </Card>

        <Card title="Värdering">
          <div style={{ fontSize: 28, fontWeight: 700 }}>{kr(pred)}</div>
          <div style={{ color: "#666", fontSize: 14 }}>{fmt(predKvm)} kr/m² (modell) mot {fmt(utropKvm)} kr/m² (utrop)</div>
          <div style={{ marginTop: 8, fontSize: 20, fontWeight: 600, color: edge > 3 ? "#0a7d33" : edge < -3 ? "#c0261f" : "#666" }}>
            {edge > 0 ? "+" : ""}{edge.toFixed(1)}% vs utrop
          </div>
          <div style={{ marginTop: 8, fontSize: 13, color: "#555" }}>
            Områdets trend sedan 2025K2: {trendRows.dev > 0 ? "+" : ""}{trendRows.dev.toFixed(1)}% (median kr/m² per kvartal: {trendRows.qs.map(q => `${q} ${fmt(trendRows.t[q])}`).join(" | ")})
          </div>
          <div style={{ marginTop: 8, fontSize: 13, color: "#555" }}>
            Vid 85% belåning: månadskostnad ca {kr(fin.pay)} (ränta 3,5%, amortering 2%)
          </div>
        </Card>

        <Card title={`Topp Chanser — till salu i ${omrade}`}>
          <table style={{ width: "100%", fontSize: 13, borderCollapse: "collapse" }}>
            <thead><tr style={{ textAlign: "left", color: "#666" }}><th>Adress</th><th>Utrop</th><th>Modell</th><th>Edge</th></tr></thead>
            <tbody>
              {rankArea.slice(0, 10).map((r, i) => (
                <tr key={i} style={{ borderTop: "1px solid #eee" }}>
                  <td style={{ padding: "4px 0" }}>{r.addr} <span style={{ color: "#888" }}>({r.yta} m²)</span></td>
                  <td>{fmt(r.utrop)}</td>
                  <td>{fmt(r.pred)}</td>
                  <td style={{ color: r.edge > 3 ? "#0a7d33" : "#666", fontWeight: 600 }}>{r.edge > 0 ? "+" : ""}{r.edge}%</td>
                </tr>
              ))}
              {rankArea.length === 0 && <tr><td colSpan={4}>Inga ettor till salu i området just nu.</td></tr>}
            </tbody>
          </table>
        </Card>

        <Card title={`Senaste sålda — ${omrade}`}>
          <table style={{ width: "100%", fontSize: 13, borderCollapse: "collapse" }}>
            <thead><tr style={{ textAlign: "left", color: "#666" }}><th>Adress</th><th>Pris</th><th>kr/m²</th><th>Datum</th></tr></thead>
            <tbody>
              {compsArea.map((c, i) => (
                <tr key={i} style={{ borderTop: "1px solid #eee" }}>
                  <td style={{ padding: "4px 0" }}>{c.a} <span style={{ color: "#888" }}>({c.y} m²)</span></td>
                  <td>{fmt(c.p)}</td>
                  <td>{fmt(c.k * 1000)}</td>
                  <td>{c.d}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>
    </div>
  );
}
'''

model_js = json.dumps(model, ensure_ascii=False, separators=(",", ":")).replace("område", "område")
rank_js = json.dumps([{ "addr": r["addr"], "omrade": r["omrade"], "utrop": r["utrop"], "pred": r["pred"], "edge": r["edge"], "yta": r["yta"] } for r in ranking], ensure_ascii=False, separators=(",", ":"))
comps_js = json.dumps(comps, ensure_ascii=False, separators=(",", ":"))
app = app.replace("__MODEL__", model_js).replace("__RANK__", rank_js).replace("__COMPS__", comps_js)
open("/home/user/canvases/houseboxx-valuator/CANVAS.md", "w").write(app)
print("canvas skriven:", len(app), "bytes")
