"""M001 — 02_hydrocron.py: SWOT LakeSP_D (Prior) zaman serileri, Hydrocron API (anahtarsız), 10 hazne / 11 PLD kimliği.

Girdi : 04_sonuc/pld_hazne.csv (01_pld.py)
Çıktı : 04_sonuc/hydrocron_ham.csv — süzülmemiş ham kayıtlar (no_data satırları dahil, süzme 03_süzgeç adımında);
        04_sonuc/sayilar.json içinde "hc_*" anahtarları (kayıt, geçerli gözlem, kalite sınıfı sayıları, PLD_version).
Dönem: 2023-07-01 → 2026-11-30 (00_TASARIM). Ürün: SWOT_L2_HR_LakeSP_D. Alanlar aşağıda; quality_f 0 iyi, 1 şüpheli,
2 bozuk, 3 kötü (LakeSP ürün tanımı). Hydrocron PLD_version alanı ürünün kullandığı PLD sürümünü verir."""
import io
import json
import time
from pathlib import Path

import pandas as pd
import requests

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
URL = "https://soto.podaac.earthdatacloud.nasa.gov/hydrocron/v1/timeseries"
ALAN = ("lake_id,time_str,wse,wse_u,area_total,area_tot_u,quality_f,partial_f,dark_frac,xtrk_dist,"
        "cycle_id,pass_id,PLD_version,crid")
DONEM = [("2023-07-01", "2024-06-30"), ("2024-07-01", "2025-06-30"), ("2025-07-01", "2026-11-30")]

pld = pd.read_csv(SONUC / "pld_hazne.csv", dtype={"lake_id": str})
parca = []
for _, h in pld.iterrows():
    for lid in h["lake_id"].split(";"):
        for t0, t1 in DONEM:
            for deneme in range(4):
                r = requests.get(URL, timeout=300, params={
                    "feature": "PriorLake", "feature_id": lid, "start_time": f"{t0}T00:00:00Z",
                    "end_time": f"{t1}T23:59:59Z", "output": "csv", "fields": ALAN,
                    "collection_name": "SWOT_L2_HR_LakeSP_D"})
                if r.status_code == 200:
                    break
                time.sleep(15 * (deneme + 1))
            if r.status_code != 200:
                print(f"{h['hazne']} {lid} {t0}: HTTP {r.status_code} — atlandı", flush=True)
                continue
            d = pd.read_csv(io.StringIO(r.json()["results"]["csv"]), dtype={"lake_id": str, "cycle_id": str,
                                                                            "pass_id": str})
            d.insert(0, "hazne", h["hazne"])
            parca.append(d)
            print(f"{h['hazne']} {lid} {t0}: {len(d)} kayıt", flush=True)
ham = pd.concat(parca, ignore_index=True)
ham = ham[[c for c in ham.columns if not c.endswith("_units")]]
ham.to_csv(SONUC / "hydrocron_ham.csv", index=False)
gec = ham[(ham["time_str"] != "no_data") & (ham["wse"] > -1e9)]
sj = SONUC / "sayilar.json"
say = json.loads(sj.read_text()) if sj.exists() else {}
say.update({"hc_kayit": int(len(ham)), "hc_gecerli": int(len(gec)),
            "hc_q": {str(k): int(v) for k, v in gec["quality_f"].value_counts().sort_index().items()},
            "hc_pld_version": sorted(map(str, ham["PLD_version"].dropna().unique())),
            "hc_ilk": str(gec["time_str"].min()), "hc_son": str(gec["time_str"].max())})
sj.write_text(json.dumps(say, ensure_ascii=False, indent=1))
print(gec.groupby(["hazne", "quality_f"]).size().unstack(fill_value=0).to_string())
print({k: v for k, v in say.items() if k.startswith("hc_")})
