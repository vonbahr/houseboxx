"""Träna innerstadsmodell för tvaor (Östermalm/Vasastan/Norrmalm)."""
import json, re, statistics, random
from collections import defaultdict
import sys
sys.path.insert(0, ".")
from models.minigbm import GBM
from features.trafik import trafik

def norm_area(a):
    a = (a or "").lower()
    if "vasasatan" in a: return "Vasastan"
    if "östermalm" in a or "karlaplan" in a or "strandvägen" in a or "lärkstad" in a or "östermalmstorg" in a or "östermalmsgatan" in a: return "Östermalm"
    if "vasastan" in a or "birkastan" in a or "hagastaden" in a or "atlas" in a or "sibirien" in a or "odenplan" in a or "sankt erik" in a: return "Vasastan"
    if "norrmalm" in a or "city" in a or "centrum" in a: return "Norrmalm"
    return "Vasastan"  # default-bucket

rows, seen = [], set()
for i in (1, 2, 3):
    for addr, area, price, yta, kvm, date, chg in json.load(open(f"data/tvaor_p{i}.json")):
        yta = float(yta)
        kvm = float(kvm or 0)
        if kvm and abs(price / yta - kvm) > 8000:  # decimalyta-fel: härled ur price/kvm
            yta = round(price / kvm, 1)
        if not (20 <= yta <= 100): continue
        key = (addr, date, price)
        if key in seen: continue
        seen.add(key)
        rows.append({"addr": addr, "omrade": norm_area(area), "price": price, "yta": yta, "kvm": kvm, "date": date, "chg": chg})

print(f"rader efter rensning: {len(rows)}")
for o in ("Östermalm", "Vasastan", "Norrmalm"):
    sub = [r for r in rows if r["omrade"] == o]
    px = sorted(r["price"] / r["yta"] for r in sub)
    print(f"  {o}: n={len(sub)} median={px[len(px)//2]:,.0f} kr/kvm")

# kvartalsvis trend per område
trend = defaultdict(lambda: defaultdict(list))
for r in rows:
    y, m = int(r["date"][:4]), int(r["date"][5:7])
    q = f"{y}K{(m - 1) // 3 + 1}"
    trend[r["omrade"]][q].append(r["price"] / r["yta"])
trend_out = {o: {q: round(statistics.median(v)) for q, v in sorted(qs.items())} for o, qs in trend.items()}
print("\ntrend (median kr/kvm per kvartal):")
for o, qs in trend_out.items(): print(f"  {o}: {qs}")

# features
med = {o: statistics.median([r["price"] / r["yta"] for r in rows if r["omrade"] == o]) for o in trend_out}
def mkrow(r):
    y, m = int(r["date"][:4]), int(r["date"][5:7])
    return {"living_area": r["yta"], "område": r["omrade"], "month": (y - 2025) * 12 + m,
            "area_median_px_kvm": med[r["omrade"]], "trafik": trafik(r["addr"]), "target": r["price"]}
feat_rows = [mkrow(r) for r in rows]
random.Random(7).shuffle(feat_rows)
n_test = len(feat_rows) // 5
test, train = feat_rows[:n_test], feat_rows[n_test:]

spec = [("living_area", False), ("område", True), ("month", False), ("area_median_px_kvm", False), ("trafik", False)]
g = GBM(n_estimators=200, learning_rate=0.05, max_depth=4, min_samples=6, seed=42)
g.fit(train, spec)

def ser(n):
    if n.val is not None and n.f is None: return [n.val]
    return [n.f, n.thr, ser(n.left), ser(n.right)]

def mape(rows_):
    e = 0
    for r in rows_:
        x = g._vecspec(r, spec, g._cats)
        p = g.base
        p = g.predict(r)
        e += abs(p - r["target"]) / r["target"]
    return 100 * e / len(rows_)

print(f"\nMAPE train: {mape(train):.1f}%  test: {mape(test):.1f}%")

model = {"features": [{"name": n, "cat": c} for n, c in spec], "cats": g._cats,
         "base": g.base, "trees": [ser(t) for t in g.trees], "lr": g.lr,
         "area_medians": med, "trend": trend_out, "n": len(rows),
         "range": [min(r["date"] for r in rows), max(r["date"] for r in rows)]}
json.dump(model, open("data/tvaor_model.json", "w"), ensure_ascii=False)
print("modell sparad: data/tvaor_model.json")
