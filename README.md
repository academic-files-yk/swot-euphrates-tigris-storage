# SWOT reservoir storage change in the Euphrates–Tigris basin: a factorial processing ensemble

Code and derived data for the manuscript

> Kaya, Y. *Where does the uncertainty come from? Decomposing SWOT-based reservoir storage change in the transboundary Euphrates–Tigris basin.* Submitted to *Water Resources Research*.

Tishrin is delivered as two PLD objects; `03_suzgec.py` merges them per overpass (summed area, the quality flag of the larger object, and the area-weighted level of the parts flagged at least as well as that object). The alternative rule that takes the worse flag is available through `M001_TISRIN_KURAL=kotu`.

The analysis builds a 16-member factorial ensemble (observation filter S × hypsometry H × vertical alignment V) of monthly storage change for ten reservoirs of the Euphrates–Tigris basin from SWOT LakeSP (version D) observations, decomposes the ensemble spread into its sources, and validates the filters against USGS lake gauges and ICESat-2 ATL13.

## Repository structure

| Folder | Content |
|---|---|
| `03_kod/` | Analysis scripts, run in numerical order by `CALISTIR.py`; figure style module `sekil_kalite.py`; HALF filter code in `_dis/` (MIT license, see `_dis/HALF_LICENSE`) |
| `04_sonuc/` | All derived tables (CSV/JSON); `sayilar.json` holds every number quoted in the paper; `Tablo1–3.csv` are the paper tables |
| `05_sekiller/` | Figures (PDF, PNG, TIFF); see the mapping below |
| `veri_dis/` | External inputs that are not re-downloaded: ICESat-2 ATL13 ↔ SWOT matchups within PLD v203 polygons (`atl13_swot_matchups_pld203.json`) and daily USGS lake levels (`usgs/`) |

Script and column names, and code comments, are in Turkish (e.g. *hazne* = reservoir, *süzgeç* = filter, *topluluk* = ensemble, *yıllık* = annual, *sonuç* = result, *şekil* = figure).

## Figure files

The scripts write figures under fixed file names; their numbers in the paper are:

| File | Paper | Script |
|---|---|---|
| `Fig1` | Figure 1 | `11_sekil1_alan.py` |
| `Fig3` | Figure 2 | `12_sekil3_dis_bolge.py` |
| `Fig4` | Figure 3 | `16_sekil4_bagimsiz.py` |
| `Fig5` | Figure 4 | `14_sekil5_seriler.py` |
| `Fig6` | Figure 5 | `13_sekil6_pay.py` |
| `Fig7` | Figure 6 | `15_sekil7_ulke.py` |
| `Fig8` | Figure 7 | `17_sekil8_cokevren.py` |
| `Fig2` | Figure S1 (Supporting Information) | `18_sekil2_akis.py` |

Paper Table 1 is `04_sonuc/Tablo2.csv`, Table 2 is `04_sonuc/Tablo3.csv`, and Supporting Information Table S2 is `04_sonuc/Tablo1.csv`.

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
bash 03_kod/29_h1kis_duyarlilik.sh     # H1 curves fitted without the December–March optical scenes
python 03_kod/28_s_uyesiz_kesif.py     # annual totals of the ensemble members other than S0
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
