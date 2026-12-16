"""M001 — CALISTIR.py: analiz betiklerini sırayla çalıştırır (A4 kapısı: baştan sona hatasız).
Kullanım: python 03_kod/CALISTIR.py [--atla 01,02,05]  (01, 02, 05 veri indirir; çıktıları depoda hazır)
Betik eklendikçe SIRA listesi büyür; her betik 04_sonuc/sayilar.json'u günceller."""
import subprocess
import sys
import time
from pathlib import Path

KOD = Path(__file__).resolve().parent
SIRA = ["01_pld.py", "02_hydrocron.py", "03_suzgec.py", "04_hipsometri.py", "05_optik_alan.py", "06_hipsometri_h1.py",
        "07_hizalama.py", "08_dis_bolge.py", "09_topluluk.py", "10_yillik.py",
        "11_sekil1_alan.py", "12_sekil3_dis_bolge.py", "13_sekil6_pay.py", "14_sekil5_seriler.py",
        "15_sekil7_ulke.py", "16_sekil4_bagimsiz.py", "17_sekil8_cokevren.py", "18_sekil2_akis.py", "19_atl13_tutarlilik.py", "20_tablolar.py", "26_aylik_pay_dagilim.py"]
atla = sys.argv[sys.argv.index("--atla") + 1].split(",") if "--atla" in sys.argv else []
for b in SIRA:
    if b[:2] in atla:
        print(f"— {b} atlandı")
        continue
    t0 = time.time()
    r = subprocess.run([sys.executable, str(KOD / b)], cwd=KOD.parent)
    print(f"— {b}: çıkış {r.returncode}, {time.time() - t0:.0f} sn")
    if r.returncode:
        sys.exit(f"{b} hata verdi; zincir durdu")
print("CALISTIR tamam")
