"""Bygg modellfeatures ur normaliserad transaktionsdata (stdlib-version)."""
import math
from collections import defaultdict
def _f(x):
    try: return float(x)
    except (TypeError, ValueError): return None
def build(rows):
    area_px = defaultdict(list)
    for r in rows:
        p, a = _f(r.get("slutpris")), _f(r.get("living_area"))
        if p and a and a > 0 and r.get("område"): area_px[r["område"]].append(p / a)
    med = {k: sorted(v)[len(v) // 2] for k, v in area_px.items()}
    feats = []
    for r in rows:
        year = _f((r.get("sold_date") or "")[:4] or None)
        month = _f((r.get("sold_date") or "")[5:7] or None)
        built = _f(r.get("built_year"))
        f = {"living_area": _f(r.get("living_area")), "plot_area": _f(r.get("plot_area")),
             "rooms": _f(r.get("rooms")), "built_year": built,
             "age": (year - built) if (year and built) else None,
             "operating_cost": _f(r.get("operating_cost")), "område": r.get("område"),
             "object_type": r.get("object_type"), "year": year, "month": month,
             "area_median_px_kvm": med.get(r.get("område")), "utrop": _f(r.get("utrop")),
             "sold_date": r.get("sold_date"), "street_address": r.get("street_address")}
        f["target"] = _f(r.get("slutpris"))
        feats.append(f)
    return feats
