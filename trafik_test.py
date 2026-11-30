"""Test av trafik-proxyn: tränar tvåor-modellen med och utan trafik-feature
och jämför felet på Valhallavägen resp. alla nivå-2-gator samt test-MAPE."""
import json, statistics, random
from collections import defaultdict
import sys
sys.path.insert(0, ".")
from models.minigbm import GBM
from features.trafik import trafik
from train_tvaor import norm_area

rows, seen = [], set()
for i in (1, 2, 3):
    for addr, area, price, yta, kvm, date, chg in json.load(open(f"data/tvaor_p{i}.json")):
        yta = float(yta)
        kvm = float(kvm or 0)
        if kvm and abs(price / yta - kvm) > 8000:
            yta = round(price / kvm, 1)
        if not (20 <= yta <= 100):
            continue
        key = (addr, date, price)
        if key in seen:
            continue
        seen.add(key)
        rows.append({"addr": addr, "omrade": norm_area(area), "price": price, "yta": yta, "date": date})

med = {o: statistics.median([r["price"] / r["yta"] for r in rows if r["omrade"] == o])
       for o in ("Östermalm", "Vasastan", "Norrmalm")}

def mkrow(r, use_trafik):
    y, m = int(r["date"][:4]), int(r["date"][5:7])
    row = {"addr": r["addr"], "living_area": r["yta"], "område": r["omrade"], "month": (y - 2025) * 12 + m,
           "area_median_px_kvm": med[r["omrade"]], "target": r["price"]}
    if use_trafik:
        row["trafik"] = trafik(r["addr"])
    return row

def run(use_trafik):
    spec = [("living_area", False), ("område", True), ("month", False),
            ("area_median_px_kvm", False)] + ([("trafik", False)] if use_trafik else [])
    feat = [mkrow(r, use_trafik) for r in rows]
    random.Random(7).shuffle(feat)
    n = len(feat) // 5
    test, train = feat[:n], feat[n:]
    g = GBM(n_estimators=200, learning_rate=0.05, max_depth=4, min_samples=6, seed=42)
    g.fit(train, spec)
    errs = [(r, g.predict(r) / r["target"] - 1) for r in test]
    def grp(f):
        e = [x for r, x in errs if f(r)]
        return (statistics.mean(e) * 100, statistics.median(e) * 100, len(e))
    mape = 100 * sum(abs(x) for _, x in errs) / len(errs)
    return mape, grp(lambda r: "Valhallavägen" in r.get("addr", "") or "Valhallavägen" in str(r)), grp(lambda r: trafik(str(r.get("addr", ""))) == 2)

for name, use in [("UTAN trafik-feature", False), ("MED trafik-feature", True)]:
    mape, (vm, vd, vn), (tm, td, tn) = run(use)
    print(f"\n{name}: test-MAPE {mape:.1f}%")
    print(f"  Valhallavägen: fel medel {vm:+.1f}%, median {vd:+.1f}% (n={vn})")
    print(f"  Alla nivå-2-gator: fel medel {tm:+.1f}%, median {td:+.1f}% (n={tn})")
