"""Ranka till-salu-ettor per område efter modellvärde vs utrop."""
import json, sys
from features.trafik import trafik
sys.path.insert(0, ".")
def norm_area(a):
    a = (a or "").lower()
    if "vasasatan" in a: return "Vasastan"
    if "östermalm" in a or "karlaplan" in a or "strandvägen" in a or "lärkstad" in a or "östermalmstorg" in a or "östermalmsgatan" in a: return "Östermalm"
    if "vasastan" in a or "birkastan" in a or "hagastaden" in a or "atlas" in a or "sibirien" in a or "odenplan" in a or "sankt erik" in a: return "Vasastan"
    if "norrmalm" in a or "city" in a or "centrum" in a: return "Norrmalm"
    return "Vasastan"

model = json.load(open("data/ettor_model.json"))
feat = [(f["name"], f["cat"]) for f in model["features"]]
cats = model["cats"]

def predict(row):
    x = []
    for name, is_cat in feat:
        v = row.get(name)
        if is_cat:
            x.append(float(cats[name].index(str(v))) if str(v) in cats[name] else -1.0)
        else:
            x.append(float(v))
    p = model["base"]
    def walk(t, x):
        if len(t) == 1: return t[0]
        f, thr, l, r = t
        v = x[f]
        return walk(l if (v == v and v <= thr) else r, x)
    for t in model["trees"]: p += model["lr"] * walk(t, x)
    return p

MONTH_NOW = (2026 - 2025) * 12 + 11  # 2026-11
rows = json.load(open("data/ettor_tillsalu.json"))
out = []
for addr, area, utrop, yta in rows:
    o = norm_area(area)
    r = {"living_area": yta, "område": o, "month": MONTH_NOW,
         "area_median_px_kvm": model["area_medians"][o], "trafik": trafik(addr)}
    pred = predict(r)
    out.append({"addr": addr, "omrade": o, "utrop": utrop, "yta": yta,
                "pred": round(pred), "edge": round(100 * (pred - utrop) / utrop, 1),
                "utrop_kvm": round(utrop / yta / 1000), "pred_kvm": round(pred / yta / 1000)})

for o in ("Östermalm", "Vasastan", "Norrmalm"):
    sub = sorted([r for r in out if r["omrade"] == o], key=lambda r: -r["edge"])
    if not sub: continue
    print(f"\n== {o} ==")
    for r in sub:
        print(f"{r['edge']:+5.1f}%  {r['addr']}: {r['utrop']:,} utrop vs {r['pred']:,} modell ({r['yta']} kvm, {r['utrop_kvm']}k vs {r['pred_kvm']}k kr/kvm)")
json.dump(out, open("data/ettor_ranking.json", "w"), ensure_ascii=False)
