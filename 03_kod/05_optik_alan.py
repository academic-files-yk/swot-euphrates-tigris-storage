"""M001 — 05_optik_alan.py: ön kayıt §4.1 H1 için günlük optik su alanı (GEE sunucu tarafı özet; raster indirilmez).

Girdi : 04_sonuc/pld_hazne.geojson (PLD v203 poligonları).
Çıktı : 04_sonuc/optik/<hazne>_<parça>.csv (önbellek; varsa GEE'ye yeniden gidilmez),
        04_sonuc/optik_alan_gunluk.csv (hazne × UTC günü: aoi_km2, gecerli_km2, mndwi_km2, dw_gecerli_km2, dw_su_km2).
H1 (ana): Sentinel-2 L2A MNDWI = (B3 − B11)/(B3 + B11) > 0, SCL ∉ {0,1,3,8,9,10}, 20 m.
H1-DW (duyarlılık): Dynamic World V1 label == 0, aynı gün modu, 20 m örnekleme.
Alan = PLD poligonu (≈ 50 m sadeleştirilmiş) ∪ 250 m tampon. Zaman: UTC."""
import json
import os
import sys
import time
from pathlib import Path

import ee
import pandas as pd
from shapely.geometry import mapping, shape

KOK = Path(__file__).resolve().parents[1]
SONUC = KOK / "04_sonuc"
ONBELLEK = SONUC / "optik"
ONBELLEK.mkdir(exist_ok=True)
PARCALAR = [("2023-07-01", "2024-01-01"), ("2024-01-01", "2024-07-01"), ("2024-07-01", "2025-01-01"),
            ("2025-01-01", "2025-07-01"), ("2025-07-01", "2026-01-01"), ("2026-01-01", "2026-12-01")]
TAMPON_M, OLCEK = 250, 20
PARTI = 5  # tek istekte en fazla 5 gün (25'te GEE 429 verdi, 2026-12-05)
GECERSIZ_SCL = [0, 1, 3, 8, 9, 10]


def ee_baslat():
    proje = os.environ.get("GEE_PROJECT") or next(
        s.split("=", 1)[1].strip().strip("\"'") for s in open(os.path.expanduser("~/.config/gozlemevi/anahtarlar.env"))
        if s.startswith("GEE_PROJECT="))
    ee.Initialize(project=proje)


def gun_ozeti(aoi, gun):
    t0 = ee.Date(gun)
    t1 = t0.advance(1, "day")
    s2 = ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(aoi).filterDate(t0, t1).mosaic()
    gecerli = s2.select("SCL").remap(GECERSIZ_SCL, [0] * len(GECERSIZ_SCL), 1).unmask(0).rename("gecerli")
    mndwi = s2.normalizedDifference(["B3", "B11"]).gt(0).And(gecerli).unmask(0).rename("mndwi")
    dw_bos = ee.Image.constant(0).toInt().rename("label").updateMask(0)
    dw = (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(aoi).filterDate(t0, t1).select("label")
          .map(lambda i: i.toInt()).merge(ee.ImageCollection([dw_bos])).mode())
    dw_gecerli = dw.mask().unmask(0).rename("dw_gecerli")
    dw_su = dw.eq(0).unmask(0).rename("dw_su")
    pa = ee.Image.pixelArea().divide(1e6)
    img = ee.Image.cat([gecerli, mndwi, dw_gecerli, dw_su]).multiply(pa)
    r = img.reduceRegion(ee.Reducer.sum(), aoi, OLCEK, maxPixels=1e10, tileScale=4)
    return ee.Feature(None, r.set("gun", gun))


def main():
    ee_baslat()
    g = json.loads((SONUC / "pld_hazne.geojson").read_text())
    s = pd.read_csv(SONUC / "suzgec_gozlem.csv", usecols=["hazne", "time", "S1"])
    s = s[s["S1"].astype(bool)]
    s["gun"] = pd.to_datetime(s["time"], unit="s", origin=pd.Timestamp("2000-01-01")).dt.normalize()
    s1_gun = {hz: pd.Series(sorted(x.unique())) for hz, x in s.groupby("hazne")["gun"]}
    secili = set(sys.argv[1:])  # isteğe bağlı hazne listesi: paralel işçiler için (2026-12-06; önbellek ortak)
    for f in g["features"]:
        hz = f["properties"]["hazne"]
        if secili and hz not in secili:
            continue
        geo = shape(f["geometry"]).simplify(0.0005, preserve_topology=True)
        aoi = ee.Geometry(mapping(geo)).buffer(TAMPON_M, 50)
        aoi_km2 = aoi.area(50).divide(1e6).getInfo()
        for p0, p1 in PARCALAR:
            yol = ONBELLEK / f"{hz}_{p0[:7]}.csv"
            if yol.exists():
                continue
            zaman = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(aoi).filterDate(p0, p1)
                     .aggregate_array("system:time_start").getInfo())
            gunler = sorted({pd.Timestamp(t, unit="ms", tz="UTC").strftime("%Y-%m-%d") for t in zaman})
            # yalnız bir S1 gözlemine ± 5 gün içindeki günler (06'daki eşleşme bunların dışını kullanmaz; hız için, 2026-12-05)
            gunler = [d for d in gunler if (abs(s1_gun[hz] - pd.Timestamp(d)) <= pd.Timedelta(days=5)).any()]
            satir = []
            for i in range(0, len(gunler), PARTI):
                fc = ee.FeatureCollection([gun_ozeti(aoi, d) for d in gunler[i:i + PARTI]])
                for deneme in range(6):  # GEE 429 "Too many concurrent aggregations" → artan bekleme
                    try:
                        satir += [x["properties"] for x in fc.getInfo()["features"]]
                        break
                    except ee.EEException as e:
                        if "concurrent" not in str(e) and "429" not in str(e) or deneme == 5:
                            raise
                        time.sleep(30 * (deneme + 1))
            df = pd.DataFrame(satir).rename(columns={"gecerli": "gecerli_km2", "mndwi": "mndwi_km2",
                                                     "dw_gecerli": "dw_gecerli_km2", "dw_su": "dw_su_km2"})
            df.insert(0, "hazne", hz)
            df["aoi_km2"] = aoi_km2
            df.to_csv(yol, index=False)
            print(hz, p0, len(gunler), "gün", flush=True)
    tum = pd.concat([pd.read_csv(p) for p in sorted(ONBELLEK.glob("*.csv"))], ignore_index=True)
    tum = tum.sort_values(["hazne", "gun"])
    tum.to_csv(SONUC / "optik_alan_gunluk.csv", index=False)
    print("05_optik_alan tamam:", len(tum), "hazne-gün")


if __name__ == "__main__":
    sys.exit(main())
