"""Kalibrera modell per område: median av (verkligt/modell - 1) på senaste försäljningarna.

Input: data/calib_input_{ettor,tvaor}.json (sid 1-slutpriser från Booli, samma format som p-filerna).
Output: data/{rum}_calib.json = {"Östermalm": f, "Vasastan": f, "Norrmalm": f, "_n": {...}, "_date": "..."} där f = 1 + medianfel.

Körning: efter varje ny sid-1-skrap. Canvasen multiplicerar modellpriserna med faktorn.
"""
import json, statistics, datetime
from features.trafik import trafik

MONTH_NOW = (datetime.date.today().year - 2025) * 12 + datetime.date.today().month

def norm_area(a):
    a = (a or "").lower()
    if "vasasatan" in a: return "Vasastan"
    if "östermalm" in a or "karlaplan" in a or "strandvägen" in a or "lärkstad" in a or "östermalmstorg" in a or "östermalmsgatan" in a: return "Östermalm"
    if "vasastan" in a or "birkastan" in a or "hagastaden" in a or "atlas" in a or "sibirien" in a or "odenplan" in a or "sankt erik" in a: return "Vasastan"
    if "norrmalm" in a or "city" in a or "centrum" in a: return "Norrmalm"
    return "Vasastan"

def predict(model, omrade, yta, trafik_nivå=0):
    feat = [(f["name"], f["cat"]) for f in model["features"]]
    cats = model["cats"]
    row = {"living_area": yta, "område": omrade, "month": MONTH_NOW,
           "area_median_px_kvm": model["area_medians"][omrade], "trafik": trafik_nivå}
    x = []
    for name, is_cat in feat:
        v = row.get(name)
        if is_cat:
            x.append(float(cats[name].index(str(v))) if str(v) in cats[name] else -1.0)
        else:
            x.append(float(v))
    def walk(t):
        if len(t) == 1: return t[0]
        f, thr, l, r = t
        v = x[f]
        return walk(l if (v == v and v <= thr) else r)
    p = model["base"]
    for t in model["trees"]: p += model["lr"] * walk(t)
    return p

for rum, lo, hi in (("ettor", 10, 90), ("tvaor", 20, 100)):
    model = json.load(open(f"data/{rum}_model.json"))
    rows = json.load(open(f"data/calib_input_{rum}.json"))
    errs, ns, dates = {}, {}, []
    for addr, area, price, yta, kvm, date, chg in rows:
        yta = float(yta); kvm = float(kvm or 0)
        if kvm and abs(price / yta - kvm) > 8000:
            yta = round(price / kvm, 1)
        if not (lo <= yta <= hi): continue
        o = norm_area(area)
        pred = predict(model, o, yta, trafik(addr))
        if pred <= 0: continue
        errs.setdefault(o, []).append(price / pred - 1)
        ns[o] = ns.get(o, 0) + 1
        dates.append(date)
    out = {"_date": max(dates), "_month": MONTH_NOW}
    for o, es in errs.items():
        f = round(1 + statistics.median(es), 5)
        out[o] = f
        print(f"{rum} {o}: n={len(es)} kalibrering x{f} ({(f-1)*100:+.2f}%)")
    json.dump(out, open(f"data/{rum}_calib.json", "w"), ensure_ascii=False)
    print(f"sparad: data/{rum}_calib.json")
