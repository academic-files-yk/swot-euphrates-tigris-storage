"""M001 — 01_pld.py: resmî SWOT Prior Lake Database (PLD v203) ile çalışma haznelerinin kimlik ve poligonları.

Girdi : SWOT_LakeDatabaseSci_EU_29_*_v203.sqlite (Hydroweb.next, SWOT_PRIOR_LAKE_DATABASE); yol M001_PLD ortam değişkeniyle
        (varsayılan veri_dis/pld/). Çıktısı (04_sonuc/pld_hazne.*) depoda hazır.
Çıktı : 04_sonuc/pld_hazne.csv (hazne, lake_id, ad, GRanD, ref_area, poligon alanı), 04_sonuc/pld_hazne.geojson,
        04_sonuc/sayilar.json içinde "pld_*" anahtarları.
Alan EPSG:6933 (eşit alan) ile hesaplanır. Tişrin iki PLD parçasıdır, tek hazne olarak birleştirilir (VERI_KAYDI A3)."""
import glob
import os
import json
from pathlib import Path

import pandas as pd
import pyogrio
import shapely

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
SONUC.mkdir(exist_ok=True)
PLD = sorted(glob.glob(str(Path(os.environ.get("M001_PLD", KOK / "veri_dis" / "pld")) / "SWOT_LakeDatabaseSci_EU_29_*_v203.sqlite")))[0]
HAZNE = {"Keban": [2940021143], "Karakaya": [2940021393], "Ataturk": [2940021203], "Birecik": [2940009473],
         "Ilisu": [2940021893], "Tisrin": [2940021293, 2940021223], "Tabka_Esad": [2940021383],
         "Musul": [2940020983], "Haditha": [2940021003], "Tharthar": [2940004193]}
ULKE = {"Keban": "TR", "Karakaya": "TR", "Ataturk": "TR", "Birecik": "TR", "Ilisu": "TR",
        "Tisrin": "SY", "Tabka_Esad": "SY", "Musul": "IQ", "Haditha": "IQ", "Tharthar": "IQ"}

ids = [i for v in HAZNE.values() for i in v]
g = pyogrio.read_dataframe(PLD, layer="lake", where=f"lake_id in ({','.join(map(str, ids))})", fid_as_index=True,
                           columns=["names", "res_id", "ref_area"])
assert len(g) == len(ids), f"PLD'de eksik kimlik: {set(ids) - set(g.index)}"
g6933 = g.to_crs(6933)
satir, geo = [], []
for hz, kim in HAZNE.items():
    alt = g.loc[kim]
    poly = shapely.union_all(list(alt.geometry))
    satir.append({"hazne": hz, "ulke": ULKE[hz], "lake_id": ";".join(map(str, kim)),
                  "pld_ad": ";".join(str(x) for x in alt["names"] if x and str(x) != "nan") or None,
                  "grand_id": next((int(x) for x in alt["res_id"] if pd.notna(x)), None),
                  "ref_area_km2": round(float(alt["ref_area"].sum()), 2),
                  "poligon_km2": round(float(g6933.loc[kim].area.sum() / 1e6), 2)})
    geo.append({"type": "Feature", "properties": {"hazne": hz, "lake_id": satir[-1]["lake_id"]},
                "geometry": shapely.geometry.mapping(poly)})
df = pd.DataFrame(satir)
df.to_csv(SONUC / "pld_hazne.csv", index=False)
(SONUC / "pld_hazne.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": geo}))
sj = SONUC / "sayilar.json"
say = json.loads(sj.read_text()) if sj.exists() else {}
say.update({"pld_surum": "v203", "pld_hazne_sayisi": int(len(df)), "pld_kimlik_sayisi": len(ids),
            "pld_grand_bagli": int(df["grand_id"].notna().sum()),
            "pld_toplam_alan_km2": round(float(df["poligon_km2"].sum()), 1)})
sj.write_text(json.dumps(say, ensure_ascii=False, indent=1))
print(df.to_string(index=False))
print({k: v for k, v in say.items() if k.startswith("pld_")})
