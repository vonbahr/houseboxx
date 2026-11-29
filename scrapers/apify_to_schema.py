"""Normalisera Apify Booli-scraper CSV till Houseboxx-schema."""
import csv, sys
MAP = {"booliId":"booli_id","streetAddress":"street_address","objectType":"object_type",
 "listPrice":"utrop","soldPrice":"slutpris","soldDate":"sold_date","livingArea":"living_area",
 "plotArea":"plot_area","rooms":"rooms","constructionYear":"built_year",
 "operatingCost":"operating_cost","geo/lat":"lat","geo/lng":"lon",
 "descriptiveAreaName":"descriptive_area","tenureForm":"tenure_form"}
def convert(inpath, outpath):
    with open(inpath, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r.get("soldPrice")]
    out = []
    for r in rows:
        o = {v: r.get(k) for k, v in MAP.items()}
        o["område"] = (r.get("descriptiveAreaName") or r.get("areas/1/name") or r.get("areas/0/name") or "okänt")
        out.append(o)
    with open(outpath, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    print(f"{len(out)} normaliserade rader -> {outpath}")
if __name__ == "__main__": convert(sys.argv[1], sys.argv[2])
