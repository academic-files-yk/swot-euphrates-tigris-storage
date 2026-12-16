#!/usr/bin/env bash
# Exploratory: remove the single q0 Tabqa record of 2025-12-31T19:31:46Z (WSE 318.47 m) from S0.
# The main results are not modified: the repository is copied to a temporary directory and the chain is rerun there.
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; PY="${PY:-python3}"
cp -R "$R/03_kod" "$R/04_sonuc" "$R/veri_dis" "$T/"; mkdir -p "$T/05_sekiller"; cd "$T"
"$PY" -c "import pandas as pd;p='04_sonuc/suzgec_gozlem.csv';g=pd.read_csv(p);m=(g.hazne=='Tabka_Esad')&(g.time_str=='2025-12-31T19:31:46Z');g.loc[m,'S0']=False;g.to_csv(p,index=False)"
for b in 04_hipsometri 06_hipsometri_h1 07_hizalama 09_topluluk 10_yillik; do "$PY" 03_kod/$b.py >/dev/null; done
cp 04_sonuc/yillik_H3.csv "$R/04_sonuc/kesif_tabqa_aykirisiz_yillik_H3.csv"; cp 04_sonuc/topluluk_pay.csv "$R/04_sonuc/kesif_tabqa_aykirisiz_topluluk_pay.csv"
echo "done: 04_sonuc/kesif_tabqa_aykirisiz_*.csv"
