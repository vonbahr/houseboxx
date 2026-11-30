# Houseboxx

Värdering av bostadsrätter (ettor och tvåor) i Stockholms innerstad: Östermalm, Vasastan, Norrmalm.

## Pipeline
1. **Skrapa** slutpriser från Booli (MCP `open_url`, Cloudflare blockerar curl):
   `https://www.booli.se/sok/slutpriser?areaIds=115348,115350,115349&objectType=Lägenhet&minRooms=N&maxRooms=N&page=P`
2. **Träna** GBM-modell per rumstyp: `python3 train_ettor.py` / `train_tvaor.py`
   Features: living_area, område, månad, områdets median kr/kvm, trafik (gatans trafikbelastning enligt features/trafik.py: 0 lugn, 1 trafikerad, 2 stor utfartled). Target: slutpris.
   Trafik-featuren fångar bullerrabatten på stora utfartleder (Valhallavägen m.fl.): utan den övervärderade modellen Valhallavägen systematiskt med ca 12–36%. Se trafik_test.py.
3. **Ranka** till-salu-objekt per område efter (modellvärde − utrop) / utrop: `rank_ettor.py` / `rank_tvaor.py`
4. **Dashboard**: React-canvas med rumsval, trend (egen kvartalsmedian, SCB publicerar inte längre bostadsrättsprisindex), jämförelsetransaktioner och till-salu-ranking.

## För att uppdatera datan (full omskolning)
1. Skrapa om slutpriser (sidorna 1–30 per rumstyp) och spara som `data/{ettor,tvaor}_p{1,2,3}.json` med formatet `[adress, område, slutpris, yta, kr/kvm, datum, prisändring]`.
2. Skrapa till-salu (5 sidor) till `data/{ettor,tvaor}_tillsalu.json`: `[adress, område, utropspris, yta]`.
3. Kör `train_tvaor.py` + `rank_tvaor.py` (resp. ettor) och ersätt MODELL/KOMPS/RANK-konstanterna i canvasen (`build_canvas.py` visar mönstret).

## Kalibrering (håll modellen färsk med ett upprop)
Mellan fulla omskolningar: skrapa sid 1 slutpriser per rumstyp, spara som `data/calib_input_{ettor,tvaor}.json` (samma radformat som p-filerna) och kör `python3 calibrate.py`. Skriptet räknar per område median av (verkligt pris / modellpris − 1) på de ~35 senaste försäljningarna och sparar `data/{rum}_calib.json`. Canvasen multiplicerar modell- och rankingpriser med faktorn och visar den i värderingskortet. Fångar nivåfel (marknadsdrift) men inte formfel (mixförskjutningar), så kör full omskolning veckovis. Norrmalm har ofta n=1 i kalibreringsunderlaget: den faktorn är osäker.

## Noteringar
- Booli-ytor utan decimal tolkas fel ibland av parsern; skripten korrigerar via `pris / (kr/kvm)` när avvikelsen > 8 000.
- Modellfel (MAPE test): ettor ca 8,5%, tvåor ca 11%. Enskilda värden kan avvika ca en miljon; edge över 30% bör kollas mot facit (lack, uppehållsrätt, läge) innan bud.
- Amorteringsregler i dashboarden: LTV > 70% → 2%, 50–70% → 1%, < 50% → 0. Driftkostnad är månadsvis.
- Kalibrering 2026-11-30 (modell med trafik-feature): ettor Östermalm +2,5%, Vasastan −2,5%, Norrmalm +5,6% (n=1); tvåor Östermalm −2,3%, Vasastan +1,3%, Norrmalm −3,7% (n=1).

## Adressbaserad värdering (2026-11-30)
- Värderaren tar en exakt gatuadress: gatan slås upp i den hårdkodade gatamappningen (data/gator.json, speglad som GATOR i canvasen) som ger område och trafiknivå automatiskt. Okända gator räknas som lugna (trafik 0) och område väljs manuellt.
- "Lugn gata" är ingen valbar kategori längre, det är hårdkodad standard.
- Topp Chanser och Senaste sålda visar alla områden och både ettor och tvåor.
