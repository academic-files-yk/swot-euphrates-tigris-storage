# SWOT reservoir storage change in the Euphrates–Tigris basin: a factorial processing ensemble

Code and derived data for the manuscript

> Kaya, Y. *Where does the uncertainty come from? Decomposing SWOT-based reservoir storage change in the transboundary Euphrates–Tigris basin.* Submitted to *Water Resources Research*.

The analysis builds a 16-member factorial ensemble (observation filter S × hypsometry H × vertical alignment V) of monthly storage change for ten reservoirs of the Euphrates–Tigris basin from SWOT LakeSP (version D) observations, decomposes the ensemble spread into its sources, and validates the filters against USGS lake gauges and ICESat-2 ATL13.

## Repository structure

| Folder | Content |
|---|---|
| `03_kod/` | Analysis scripts, run in numerical order by `CALISTIR.py`; figure style module `sekil_kalite.py`; HALF filter code in `_dis/` (MIT license, see `_dis/HALF_LICENSE`) |
| `04_sonuc/` | All derived tables (CSV/JSON); `sayilar.json` holds every number quoted in the paper; `Tablo1–3.csv` are the paper tables |
| `05_sekiller/` | Figures 1–8 (PDF, PNG, TIFF) |
| `veri_dis/` | External inputs that are not re-downloaded: ICESat-2 ATL13 ↔ SWOT matchups within PLD v203 polygons (`atl13_swot_matchups_pld203.json`) and daily USGS lake levels (`usgs/`) |

Script and column names, and code comments, are in Turkish (e.g. *hazne* = reservoir, *süzgeç* = filter, *topluluk* = ensemble, *yıllık* = annual, *sonuç* = result, *şekil* = figure).

## Reproducing the results

Python 3.11 or later with the packages in `requirements.txt`:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python 03_kod/CALISTIR.py --atla 01,02,05
```

Steps 01 (PLD extraction), 02 (Hydrocron download) and 05 (Sentinel-2 / Dynamic World areas in Google Earth Engine) access external services. Their outputs are included in `04_sonuc/` (`pld_hazne.*`, `hydrocron_tam.csv`, `optik_alan_gunluk.csv`), so the rest of the chain (filters, hypsometry, alignment, validation, ensemble, decomposition, annual test, figures and tables) runs offline from these files and reproduces `04_sonuc/` and `05_sekiller/`. All random procedures use the seed 42.

Sensitivity and exploratory runs (each works on a temporary copy and writes only its own result files):

```bash
bash 03_kod/23_s2_duyarlilik.sh        # published SQRTL cross-track window (8.1–58.1 km) for S2*
bash 03_kod/27_h1dw_duyarlilik.sh      # Dynamic World instead of MNDWI water area in H1
bash 03_kod/24_tabqa_aykiri_kesif.sh   # without the single q0 Tabqa record of 31 Dec 2025
python 03_kod/26_aylik_pay_dagilim.py  # month-by-month distribution of the filter share
```

## Data sources

- SWOT Level-2 LakeSP_D (Prior) through the PO.DAAC Hydrocron API; snapshot retrieved on 4 December 2026 (`04_sonuc/hydrocron_tam.csv`).
- SWOT Prior Lake Database v203 (Hydroweb.next).
- ICESat-2 ATL13 version 7 (NSIDC DAAC).
- USGS National Water Information System daily lake levels.
- Sentinel-2 Level-2A surface reflectance and Dynamic World V1 through Google Earth Engine.
- HALF filter code: LARIC-jw/HALF, commit cb0047e (Wang & Trudel, 2026; MIT license).

## License

Code in this repository is released under the MIT License (`LICENSE`); `03_kod/_dis/` keeps its original MIT license. Derived data are provided under CC BY 4.0. The repository will be archived with a persistent identifier upon acceptance of the paper.
