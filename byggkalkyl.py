"""Byggkalkyl: tomt + nybygge vs färdigt husvärde. Källor nov 2026:
SCB 2024 (byggnadspris 33 118 kr/kvm; Stor-Sthlm 55 778 inkl mark+moms),
Byggstart 2026 (totalentreprenad 28-40k/kvm), byggahus.se via konsultguiden
(kataloghus 17-30k/kvm; arkitektritade trähus 30-50k/kvm),
mittnyahus.se/husklimat.se (VA 150-300k, el 40-200k, avlopp 100-250k,
brunn 60-150k, arkitekt 160-400k). Byggkostnadsindex +3,2%/år (SCB).
"""
import argparse, json

KATALOGHUS_MIN, KATALOGHUS_MAX = 17_000, 30_000
ENTREPRENAD_MIN, ENTREPRENAD_MAX = 28_000, 40_000
TRÄHUS_MIN, TRÄHUS_MAX = 30_000, 50_000

POSTER = {
    "VA-anslutning": (150_000, 300_000),
    "Elanslutning": (40_000, 200_000),
    "Enskilt avlopp (om inget VA)": (100_000, 250_000),
    "Borrad brunn (om inget VA)": (60_000, 150_000),
    "Arkitekt/projektering": (160_000, 400_000),
    "Bygglovsavgift": (30_000, 60_000),
    "Lagfart + pantbrev tomt": (15_000, 40_000),
}
BUFFERT_PCT = 0.10


def kalkyl(tomtpris, yta, kvmpris_min, kvmpris_max, va=True):
    b_min, b_max = yta * kvmpris_min, yta * kvmpris_max
    ö_min = ö_max = 0
    for namn, (lo, hi) in POSTER.items():
        if not va and "VA" in namn:
            continue
        ö_min += lo; ö_max += hi
    tot_min = (tomtpris + b_min + ö_min) * (1 + BUFFERT_PCT)
    tot_max = (tomtpris + b_max + ö_max) * (1 + BUFFERT_PCT)
    return {"tomtpris_kr": tomtpris,
            "byggkostnad_kr": [round(b_min), round(b_max)],
            "totalt_kr": [round(tot_min), round(tot_max)],
            "kvmpris_totalt_kr": [round(tot_min / yta), round(tot_max / yta)]}


def spread(kalkyl_res, modellvärde):
    lo = modellvärde - kalkyl_res["totalt_kr"][1]
    hi = modellvärde - kalkyl_res["totalt_kr"][0]
    return {"spread_kr": [round(lo), round(hi)],
            "spread_pct": [round(100 * lo / modellvärde, 1), round(100 * hi / modellvärde, 1)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tomtpris", type=float, required=True)
    ap.add_argument("--yta", type=float, default=145)
    ap.add_argument("--modellvarde", type=float, default=None)
    args = ap.parse_args()
    print(json.dumps(
        {"kataloghus_modulhus": kalkyl(args.tomtpris, args.yta, KATALOGHUS_MIN, KATALOGHUS_MAX),
         "totalentreprenad": kalkyl(args.tomtpris, args.yta, ENTREPRENAD_MIN, ENTREPRENAD_MAX),
         "arkitektritat_trahus": kalkyl(args.tomtpris, args.yta, TRÄHUS_MIN, TRÄHUS_MAX)},
        indent=2, ensure_ascii=False))
    if args.modellvarde:
        print(json.dumps(
            {"spread_kataloghus": spread(kalkyl(args.tomtpris, args.yta, KATALOGHUS_MIN, KATALOGHUS_MAX), args.modellvarde),
             "spread_entreprenad": spread(kalkyl(args.tomtpris, args.yta, ENTREPRENAD_MIN, ENTREPRENAD_MAX), args.modellvarde),
             "spread_trahus": spread(kalkyl(args.tomtpris, args.yta, TRÄHUS_MIN, TRÄHUS_MAX), args.modellvarde)},
            indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
