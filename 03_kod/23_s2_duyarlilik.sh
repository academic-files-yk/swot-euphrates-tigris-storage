#!/usr/bin/env bash
# Sensitivity: published SQRTL cross-track window (8.1-58.1 km; Lappicy et al., 2026) instead of 10-60 km for S2*.
# The main results are not modified: the repository is copied to a temporary directory and the chain is rerun there.
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; T="$(mktemp -d)"; PY="${PY:-python3}"
cp -R "$R/03_kod" "$R/04_sonuc" "$R/veri_dis" "$T/"; mkdir -p "$T/05_sekiller"; cd "$T"
sed -i.bak 's/^XTRK_S2 = (10_000, 60_000)/XTRK_S2 = (8_100, 58_100)/' 03_kod/03_suzgec.py
for b in 03_suzgec 04_hipsometri 06_hipsometri_h1 07_hizalama 09_topluluk 10_yillik; do "$PY" 03_kod/$b.py >/dev/null; done
cp 04_sonuc/yillik_H3.csv "$R/04_sonuc/s2_yayin_yillik_H3.csv"; cp 04_sonuc/topluluk_pay.csv "$R/04_sonuc/s2_yayin_topluluk_pay.csv"
echo "done: 04_sonuc/s2_yayin_*.csv"
