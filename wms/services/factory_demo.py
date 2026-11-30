# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Large factory sample data — an automotive supplier plant: press, welding robots, paint shop, assembly, machining,
plastic injection, packaging, utilities. ~500 items, ~70 machines, 14 users, 12 months of movements.

Used in a separate database so real data is not polluted:
    python run.py --db sqlite:///C:/Users/<name>/.wms/sample_factory.db --fabrika
All movements go through the real services (stock.receive / putaway / issue / relocate / to_area / adjust_to,
counting.submit, maintenance.create_order): guards, assigned-location and ledger = balance rules apply as usual.

Flow: opening stock → issues per machine on every working day (work order, technician, failure reason), two top-ups a
week for the line-side (KUCUK) store, an order per supplier on Mondays (below critical), receipt + putaway after the
lead time (sometimes late / partial delivery), a shelf count every four weeks. At the end: today's delivery waiting
for putaway, open maintenance in the area, a count awaiting approval, reservations, oil / adhesive lots past their
shelf life."""
import math
import random
from datetime import datetime, timedelta

from sqlalchemy import select

from . import auth, belts, catalog, counting, maintenance, reservations, stock
from .demo import sample_count

USERS = [("admin", "Sistem Yöneticisi", "ADMIN", "admin1234"),
         ("muhendis", "Elif Yılmaz", "ENGINEER", "muhendis123"),
         ("kemal.arslan", "Kemal Arslan", "ENGINEER", "muhendis123"),
         ("zeynep.kurt", "Zeynep Kurt", "ENGINEER", "muhendis123"),
         ("operator", "Murat Kaya", "OPERATOR", "operator123"),
         ("ali.yildiz", "Ali Yıldız", "OPERATOR", "operator123"),
         ("veli.cetin", "Veli Çetin", "OPERATOR", "operator123"),
         ("fatma.sen", "Fatma Şen", "OPERATOR", "operator123"),
         ("hasan.koc", "Hasan Koç", "OPERATOR", "operator123"),
         ("ibrahim.ay", "İbrahim Ay", "OPERATOR", "operator123"),
         ("mehmet.tas", "Mehmet Taş", "OPERATOR", "operator123"),
         ("selin.oz", "Selin Öz", "OPERATOR", "operator123"),
         ("izleyici", "Ayşe Demir", "VIEWER", "izleyici123"),
         ("planlama", "Deniz Aksoy", "VIEWER", "izleyici123")]
ENGINEERS = ["muhendis", "kemal.arslan", "zeynep.kurt"]
OPERATORS = ["operator", "ali.yildiz", "veli.cetin", "fatma.sen", "hasan.koc", "ibrahim.ay", "mehmet.tas", "selin.oz"]
TECHS = ["Hakan Öz", "Serkan Ateş", "Emre Çınar", "Burak Şahin", "Oğuz Er", "Cem Yalçın", "Tolga Kılıç", "Yusuf Bal",
         "Erkan Tekin", "Gökhan Sarı", "Levent Uçar", "Kadir Polat", "Sinan Güler", "Uğur Acar", "Volkan Demirci"]

LINES = {
    "Pres": ["Pres P1 800t", "Pres P2 630t", "Pres P3 400t", "Pres P4 250t", "Transfer pres TP1", "Rulo besleme RB1"],
    "Kaynak": [f"Kaynak robotu KR-{i:02d}" for i in range(1, 13)] + [f"Punta kaynak PK-{i:02d}" for i in range(1, 5)],
    "Boyahane": ["Ön işlem tüneli", "Kataforez havuzu", "Boya kabini BK-1", "Boya kabini BK-2", "Kurutma fırını F-1",
                 "Boyahane konveyörü"],
    "Montaj": ["Montaj hattı M1", "Montaj hattı M2", "Montaj hattı M3", "Vidalama istasyonu V1", "Test standı T1",
               "Montaj konveyörü MK-1"],
    "Talaşlı imalat": [f"CNC torna CT-{i:02d}" for i in range(1, 5)] + [f"İşleme merkezi İM-{i:02d}" for i in range(1, 5)],
    "Plastik enjeksiyon": [f"Enjeksiyon ENJ-{i:02d}" for i in range(1, 7)],
    "Paketleme": ["Paketleme hattı PK-A", "Paketleme hattı PK-B", "Streç makinesi", "Etiketleme makinesi"],
    "Yardımcı tesis": ["Kompresör K-1", "Kompresör K-2", "Kompresör K-3", "Hava kurutucu", "Chiller CH-1",
                       "Soğutma kulesi", "Kazan dairesi", "Trafo merkezi", "Aspiratör AS-1", "Gezer vinç 10t",
                       "Forklift şarj istasyonu"],
}
ALL_LINES = list(LINES)

# category: (prefix, technical fields, lines where used, supplier)
CATS = {
    "Rulman": ("RLM", "İç çap|sayı|mm\nDış çap|sayı|mm\nGenişlik|sayı|mm\nSızdırmazlık|metin|",
               ["Pres", "Talaşlı imalat", "Montaj", "Paketleme", "Yardımcı tesis", "Boyahane"], "Rulman Dünyası A.Ş."),
    "Sensör": ("SNS", "Tip|metin|\nAlgılama mesafesi|sayı|mm\nÇıkış|metin|\nGövde|metin|",
               ["Montaj", "Kaynak", "Pres", "Paketleme", "Plastik enjeksiyon"], "Otomasyon Merkezi Ltd."),
    "Pnömatik": ("PNM", "Ölçü|metin|\nMaks. basınç|sayı|bar",
                 ["Pres", "Kaynak", "Montaj", "Paketleme", "Plastik enjeksiyon"], "Pnömatik Market San."),
    "Şalt malzemesi": ("SLT", "Akım|sayı|A\nBobin / kutup|metin|", ALL_LINES, "Elektrik Malzeme A.Ş."),
    "Frekans invertörü": ("INV", "Güç|sayı|kW\nVoltaj|sayı|V",
                          ["Boyahane", "Yardımcı tesis", "Montaj", "Paketleme"], "Otomasyon Merkezi Ltd."),
    "Elektrik motoru": ("MTR", "Güç|sayı|kW\nVoltaj|sayı|V\nDevir|sayı|rpm",
                        ["Boyahane", "Yardımcı tesis", "Montaj", "Paketleme", "Pres"], "Güç Aktarım Ltd."),
    "Servo sistem": ("SRV", "Güç|sayı|kW\nTip|metin|",
                     ["Kaynak", "Talaşlı imalat", "Plastik enjeksiyon", "Montaj"], "Otomasyon Merkezi Ltd."),
    "PLC / HMI": ("PLC", "Tip|metin|", ALL_LINES, "Otomasyon Merkezi Ltd."),
    "Hidrolik": ("HDR", "Ölçü|metin|\nMaks. basınç|sayı|bar",
                 ["Pres", "Plastik enjeksiyon", "Talaşlı imalat"], "Hidrolik Sistem San."),
    "O-ring / conta": ("ORG", "İç çap|sayı|mm\nKesit|sayı|mm\nMalzeme|metin|",
                       ["Pres", "Plastik enjeksiyon", "Talaşlı imalat", "Yardımcı tesis"], "Hidrolik Sistem San."),
    "Filtre": ("FLT", "Tip|metin|", ["Yardımcı tesis", "Pres", "Plastik enjeksiyon", "Talaşlı imalat", "Boyahane"],
               "Filtre Sanayi Ltd."),
    "Yağ / gres / kimyasal": ("YAG", "Ambalaj|metin|", ["Pres", "Talaşlı imalat", "Plastik enjeksiyon",
                                                         "Yardımcı tesis", "Montaj"], "Madeni Yağ Dağıtım A.Ş."),
    "V-kayış": ("VKY", "Profil|metin|\nUzunluk|sayı|mm", ["Yardımcı tesis", "Boyahane", "Pres"], "Güç Aktarım Ltd."),
    "Zincir / kaplin": ("ZNC", "Ölçü|metin|", ["Boyahane", "Montaj", "Paketleme", "Yardımcı tesis", "Pres"],
                        "Güç Aktarım Ltd."),
    "Redüktör": ("RDK", "Tip|metin|\nOran|sayı|", ["Boyahane", "Montaj", "Paketleme"], "Güç Aktarım Ltd."),
    "Kaynak sarfı": ("KYN", "Ölçü|metin|", ["Kaynak"], "Kaynak Teknik San."),
}
LEAD = {"Rulman Dünyası A.Ş.": 4, "Otomasyon Merkezi Ltd.": 10, "Pnömatik Market San.": 3,
        "Elektrik Malzeme A.Ş.": 3, "Güç Aktarım Ltd.": 8, "Hidrolik Sistem San.": 6, "Filtre Sanayi Ltd.": 7,
        "Madeni Yağ Dağıtım A.Ş.": 4, "Kaynak Teknik San.": 2, "Kayış Tedarik A.Ş.": 5}
PURPOSE = {"Kaynak sarfı": ["Sarf değişimi", "Sarf değişimi", "Çarpma / hasar", "Periyodik değişim"],
           "Filtre": ["Periyodik bakım", "Fark basıncı yüksek"],
           "Yağ / gres / kimyasal": ["Periyodik yağlama", "Yağ değişimi", "Kaçak sonrası tamamlama"]}
PURPOSE_DEFAULT = ["Arıza", "Arıza", "Periyodik bakım", "Revizyon", "Ses / titreşim", "Önleyici bakım"]


def _products(rnd) -> list[dict]:
    P = []

    def add(cat, brand, code, name, specs, rate, price, unit="adet", lot=(1, 1), life=0):
        P.append({"cat": cat, "brand": brand, "code": code, "name": name, "specs": specs, "rate": rate,
                  "price": round(price, 2), "unit": unit, "lot": lot, "life": life})

    # --- bearings ---
    sizes = [("6000", 10, 26, 8), ("6001", 12, 28, 8), ("6002", 15, 32, 9), ("6003", 17, 35, 10), ("6004", 20, 42, 12),
             ("6005", 25, 47, 12), ("6006", 30, 55, 13), ("6200", 10, 30, 9), ("6201", 12, 32, 10),
             ("6202", 15, 35, 11), ("6203", 17, 40, 12), ("6204", 20, 47, 14), ("6205", 25, 52, 15),
             ("6206", 30, 62, 16), ("6207", 35, 72, 17), ("6208", 40, 80, 18), ("6209", 45, 85, 19),
             ("6210", 50, 90, 20), ("6304", 20, 52, 15), ("6305", 25, 62, 17), ("6306", 30, 72, 19),
             ("6307", 35, 80, 21), ("6308", 40, 90, 23), ("6310", 50, 110, 27)]
    for code, d, D, B in sizes:
        base = 0.09 if code.startswith("62") else 0.05 if code.startswith("63") else 0.04
        for brand, suf, seal, k in (("SKF", "-2RS1", "2RS1 (iki taraf kauçuk keçe)", 1.0),
                                    ("SKF", "-2Z", "2Z (iki taraf metal kapak)", 0.5),
                                    ("FAG", "-2RSR", "2RSR (iki taraf kauçuk keçe)", 0.3)):
            add("Rulman", brand, code + suf, f"Rulman {d}x{D}x{B}",
                {"ic_cap": d, "dis_cap": D, "genislik": B, "sizdirmazlik": seal},
                base * k, 60 + D * 4 * (1.15 if brand == "SKF" else 1), lot=(1, 2))
    for n, d in ((204, 20), (205, 25), (206, 30), (207, 35), (208, 40), (210, 50)):
        add("Rulman", "SNR", f"UCP{n}", f"Yataklı rulman (sehpa) Ø{d}", {"ic_cap": d}, 0.015, 300 + d * 12)
    for code, d, D, B in (("22210E", 50, 90, 23), ("22212E", 60, 110, 28), ("22214E", 70, 125, 31),
                          ("22216E", 80, 140, 33)):
        add("Rulman", "SKF", code, f"Oynak makaralı rulman {d}x{D}x{B}",
            {"ic_cap": d, "dis_cap": D, "genislik": B}, 0.004, 2500 + D * 30)

    # --- sensors ---
    for body, dist in (("M8", 2), ("M12", 4), ("M18", 8), ("M30", 15)):
        for out, k in (("PNP", 1.0), ("NPN", 0.25)):
            add("Sensör", "Omron", f"E2E-X{dist}{'ME1' if out == 'PNP' else 'MF1'}-{body}",
                f"Endüktif sensör {body} {dist} mm {out}",
                {"tip": "Endüktif", "algilama_mesafesi": dist, "cikis": out, "govde": body}, 0.05 * k, 650 + dist * 20)
    for code, name, dist in (("WL12-3P2431", "Reflektörlü fotosel", 8000), ("WTB4-3P2161", "Cisimden yansımalı fotosel", 180),
                             ("WT12-2P430", "Cisimden yansımalı fotosel", 350), ("WS/WE12-2P460", "Karşılıklı fotosel", 15000),
                             ("KT5G-2P1111", "Kontrast sensörü", 10), ("UM18-212126111", "Ultrasonik sensör", 1300)):
        add("Sensör", "Sick", code, name, {"tip": name, "algilama_mesafesi": dist, "cikis": "PNP"}, 0.012, 2400)
    for code, name in (("IG5593", "Endüktif sensör M18 yüksek ısı"), ("IFS204", "Endüktif sensör M12 kaynak alanı"),
                       ("PN7094", "Basınç sensörü 0-10 bar"), ("TA2105", "Sıcaklık sensörü PT1000")):
        add("Sensör", "ifm", code, name, {"tip": name, "cikis": "PNP"}, 0.03 if "kaynak" in name else 0.008, 1900)
    for code, name, rate, price in (("DFS60B-S4PA10000", "Artımsal enkoder 10000 p/t", 0.003, 9800),
                                    ("C4000-E1510", "Güvenlik ışık perdesi 1500 mm", 0.0015, 42000),
                                    ("i110-RA223", "Emniyet kapı switchi", 0.01, 1800)):
        add("Sensör", "Sick", code, name, {"tip": name}, rate, price)

    # --- pneumatics ---
    for b in (16, 20, 25, 32, 40, 50):
        for st in (25, 50, 100, 160):
            add("Pnömatik", "Festo", f"DSNU-{b}-{st}-PPV-A" if b <= 25 else f"DSBC-{b}-{st}-PPVA-N3",
                f"Silindir Ø{b} x {st}", {"olcu": f"Ø{b}x{st}", "maks_basinc": 10}, 0.008 if b <= 32 else 0.004,
                900 + b * 18 + st * 3)
    for code, name, price in (("SY5120-5DZ-01", "Valf 5/2 tek bobin 24VDC", 1450), ("SY5220-5DZ-01", "Valf 5/2 çift bobin 24VDC", 1850),
                              ("SY3120-5DZ-M5", "Valf 5/2 mini 24VDC", 1150), ("VXZ2230-02", "Selenoid valf 2/2 1/4\"", 2100),
                              ("AW30-03BG", "Şartlandırıcı 3/8\"", 1700), ("AW20-02BG", "Şartlandırıcı 1/4\"", 1300),
                              ("ZP3-T16UMS", "Vakum vantuzu Ø16", 140), ("ZP3-T25UMS", "Vakum vantuzu Ø25", 170),
                              ("AN20-02", "Susturucu 1/4\"", 90), ("AN10-01", "Susturucu 1/8\"", 70)):
        fast = code.startswith(("ZP", "AN"))
        add("Pnömatik", "SMC", code, name, {"olcu": code.split("-")[-1], "maks_basinc": 10}, 0.06 if fast else 0.015,
            price, lot=(2, 4) if fast else (1, 1))
    for t in ("04", "06", "08", "10", "12"):
        for th in ("01", "02"):
            add("Pnömatik", "SMC", f"KQ2H{t}-{th}AS", f"Rakor düz Ø{int(t)} x R{'1/8' if th == '01' else '1/4'}",
                {"olcu": f"Ø{int(t)}"}, 0.09, 35 + int(t) * 3, lot=(3, 10))
    for t, price in (("0604", 380), ("0805", 520), ("1065", 690), ("1209", 820)):
        add("Pnömatik", "SMC", f"TU{t}B-20", f"Poliüretan hortum Ø{int(t[:2])} (20 m)", {"olcu": f"Ø{int(t[:2])}"},
            0.025, price, unit="makara")

    # --- switchgear ---
    for a in ("09", "12", "18", "25", "32", "40", "65"):
        for coil, txt in (("BD", "24 VDC"), ("P7", "230 VAC")):
            add("Şalt malzemesi", "Schneider", f"LC1D{a}{coil}", f"Kontaktör {int(a)} A bobin {txt}",
                {"akim": int(a), "bobin_kutup": txt}, 0.02 if int(a) <= 25 else 0.007, 450 + int(a) * 22)
    for p in ("1P", "3P"):
        for c in (6, 10, 16, 20, 25, 32, 40):
            add("Şalt malzemesi", "Schneider", f"A9F74{p[0]}{c:02d}", f"Otomatik sigorta iC60N {p} C{c}",
                {"akim": c, "bobin_kutup": p}, 0.015, 180 if p == "1P" else 520, lot=(1, 2))
    for code, rng in (("LRD08", "2,5-4"), ("LRD10", "4-6"), ("LRD14", "7-10"), ("LRD16", "9-13"), ("LRD21", "12-18"),
                      ("LRD22", "16-24"), ("LRD32", "23-32")):
        add("Şalt malzemesi", "Schneider", code, f"Termik röle {rng} A", {"bobin_kutup": rng}, 0.008, 620)
    add("Şalt malzemesi", "Phoenix Contact", "PLC-RSC-24DC/21", "Röle modülü 24VDC 1C", {"bobin_kutup": "24 VDC"},
        0.07, 260, lot=(1, 3))
    for a in (32, 63, 100, 160):
        add("Şalt malzemesi", "Siemens", f"3NA3{a:03d}", f"NH00 bıçaklı sigorta {a} A", {"akim": a}, 0.006, 140, lot=(3, 3))
    for code, name in (("XB5AA31", "Buton yeşil"), ("XB5AA42", "Buton kırmızı"), ("XB5AVB4", "Sinyal lambası kırmızı 24V"),
                       ("XB5AVB3", "Sinyal lambası yeşil 24V"), ("XB5AS8444", "Acil stop butonu"), ("XB5AD21", "Mandallı seçici 2 konum")):
        add("Şalt malzemesi", "Schneider", code, name, {"bobin_kutup": "22 mm"}, 0.03, 190, lot=(1, 2))

    # --- inverter / motor / servo / PLC ---
    for kw in (0.75, 1.5, 2.2, 4, 5.5, 7.5, 11, 15, 22):
        add("Frekans invertörü", "ABB", f"ACS580-01-{kw:g}KW", f"Frekans invertörü {kw:g} kW",
            {"guc": kw, "voltaj": 400}, 0.003 if kw <= 5.5 else 0.0015, 9000 + kw * 2400)
    for kw in (0.37, 0.75, 1.5, 3, 5.5):
        add("Frekans invertörü", "Danfoss", f"FC-302P{kw:g}K", f"Frekans invertörü FC302 {kw:g} kW",
            {"guc": kw, "voltaj": 400}, 0.0015, 11000 + kw * 2600)
    for kw in (0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3, 4, 5.5, 7.5, 11, 15):
        add("Elektrik motoru", "WEG", f"W22-{kw:g}-4P", f"Asenkron motor {kw:g} kW 4 kutup",
            {"guc": kw, "voltaj": 400, "devir": 1450}, 0.003 if kw <= 4 else 0.0015, 2800 + kw * 1700)
    for kw in (2.2, 4, 7.5):
        add("Elektrik motoru", "Gamak", f"AGM-{kw:g}-2P", f"Asenkron motor {kw:g} kW 2 kutup",
            {"guc": kw, "voltaj": 400, "devir": 2900}, 0.002, 2600 + kw * 1500)
    for code, name, kw, price in (("SGM7J-02AFC6S", "Servo motor 200 W", 0.2, 9500), ("SGM7J-04AFC6S", "Servo motor 400 W", 0.4, 11500),
                                  ("SGM7J-08AFC6S", "Servo motor 750 W", 0.75, 14500), ("SGD7S-2R8A00A", "Servo sürücü 400 W", 0.4, 12500),
                                  ("SGD7S-5R5A00A", "Servo sürücü 750 W", 0.75, 15500), ("1FK7042-5AF71", "Servo motor 1FK7 0,8 kW", 0.8, 21000),
                                  ("6SL3210-5FB10-8UF0", "Servo sürücü V90 0,75 kW", 0.75, 16000)):
        add("Servo sistem", "Yaskawa" if code.startswith("SG") else "Siemens", code, name,
            {"guc": kw, "tip": "Motor" if "motor" in name else "Sürücü"}, 0.002, price)
    for code, name, price in (("6ES7214-1AG40-0XB0", "CPU 1214C DC/DC/DC", 14500), ("6ES7221-1BH32-0XB0", "SM1221 DI16", 4200),
                              ("6ES7222-1BH32-0XB0", "SM1222 DQ16", 4400), ("6ES7231-4HD32-0XB0", "SM1231 AI4", 6800),
                              ("6ES7131-6BF01-0BA0", "ET200SP DI8", 1900), ("6ES7132-6BF01-0BA0", "ET200SP DQ8", 2100),
                              ("6ES7155-6AU01-0BN0", "ET200SP IM155-6PN", 6200), ("6AV2123-2GB03-0AX0", "HMI KTP700 Basic", 16500),
                              ("6EP1334-2BA20", "SITOP güç kaynağı 24V 10A", 4300), ("SDR-240-24", "Güç kaynağı 24V 10A", 2100),
                              ("SDR-120-24", "Güç kaynağı 24V 5A", 1350), ("6GK5005-0BA00-1AB2", "Ethernet switch 5 port", 3900)):
        add("PLC / HMI", "Mean Well" if code.startswith("SDR") else "Siemens", code, name, {"tip": name},
            0.004 if "Güç" in name or "güç" in name else 0.002, price)

    # --- hydraulics / seals / filters ---
    for code, name in (("4WE6D6X/EG24N9K4", "Yön valfi NG6 4/3 24V"), ("4WE6J6X/EG24N9K4", "Yön valfi NG6 4/3 J"),
                       ("4WE10D3X/CG24N9K4", "Yön valfi NG10 24V"), ("DBDS6K1X/200", "Emniyet valfi 200 bar"),
                       ("Z2FS6-2-4X/2QV", "Çift çek valf NG6"), ("R901085407", "Valf bobini 24VDC")):
        add("Hidrolik", "Rexroth", code, name, {"olcu": code.split("/")[0], "maks_basinc": 315},
            0.012 if "bobin" in name else 0.003, 4800 if "bobin" not in name else 950)
    for dn in (6, 8, 10, 12, 16, 20):
        for ln in (500, 1000):
            add("Hidrolik", "Semperit", f"2SN-DN{dn}-{ln}", f"Hidrolik hortum 2SN DN{dn} {ln} mm (preslenmiş)",
                {"olcu": f"DN{dn} {ln} mm", "maks_basinc": 400 - dn * 8}, 0.008, 250 + dn * 14 + ln * 0.15)
    for code, name in (("CK-P1-800", "Pres P1 silindir conta takımı"), ("CK-P2-630", "Pres P2 silindir conta takımı"),
                       ("CK-ENJ-250", "Enjeksiyon silindiri conta takımı")):
        add("Hidrolik", "Hallite", code, name, {"olcu": "takım"}, 0.003, 7800, unit="set")
    for cs in (2, 2.5, 3, 3.5, 5):
        for i_d in (10, 15, 20, 25, 30, 40, 50):
            add("O-ring / conta", "Parker", f"OR-{i_d}x{cs:g}-NBR70", f"O-ring {i_d} x {cs:g} NBR70",
                {"ic_cap": i_d, "kesit": cs, "malzeme": "NBR 70"}, 0.012, 6 + i_d * 0.3, lot=(2, 6), life=24)
    for code, name, rate, price, lot in (("1613610590", "Kompresör hava filtresi", 0.004, 1450, (1, 1)),
                                         ("1613610500", "Kompresör yağ filtresi", 0.004, 980, (1, 1)),
                                         ("2901056300", "Yağ separatörü", 0.002, 5600, (1, 1)),
                                         ("0160D010BN4HC", "Hidrolik filtre elemanı 10 µm", 0.006, 1250, (1, 1)),
                                         ("0330R010BN4HC", "Dönüş filtresi elemanı 10 µm", 0.006, 1650, (1, 1)),
                                         ("BKF-TAVAN-1x20", "Boya kabini tavan filtresi (rulo)", 0.025, 2900, (1, 2)),
                                         ("BKF-ZEMIN-20", "Boya kabini zemin filtresi (rulo)", 0.04, 1600, (1, 2)),
                                         ("CNC-SOG-25", "CNC soğutma sıvısı filtre torbası", 0.03, 140, (2, 5)),
                                         ("PK-G4-592", "Panel filtre G4 592x592", 0.02, 210, (2, 6))):
        brand = "Atlas Copco" if code.startswith(("16", "29")) else "Hydac" if "BN4HC" in code else "Filtrex"
        add("Filtre", brand, code, name, {"tip": name}, rate, price, lot=lot)

    # --- oil / chemicals (shelf life: fills the expiry report) ---
    for brand, code, name, unit, rate, price, lot, life in (
            ("Shell", "TELLUS-S2MX46-20", "Hidrolik yağı Tellus S2 MX 46 (20 L)", "bidon", 0.05, 2900, (1, 2), 12),
            ("Shell", "OMALA-S2GX220-20", "Dişli yağı Omala S2 GX 220 (20 L)", "bidon", 0.01, 3600, (1, 1), 12),
            ("Mobil", "VACTRA-2-20", "Kızak yağı Vactra No.2 (20 L)", "bidon", 0.02, 3300, (1, 1), 12),
            ("Shell", "GADUS-S2V220-18", "Gres Gadus S2 V220 2 (18 kg)", "kova", 0.008, 4200, (1, 1), 12),
            ("Mobil", "MOBILUX-EP2-400", "Gres Mobilux EP2 kartuş (400 g)", "kartuş", 0.12, 165, (2, 6), 12),
            ("Klüber", "ISOFLEX-NBU15-400", "Gres Isoflex NBU 15 (400 g)", "kartuş", 0.015, 950, (1, 2), 12),
            ("Castrol", "HYSOL-RX-20", "Bor yağı Hysol (20 L)", "bidon", 0.025, 3900, (1, 1), 12),
            ("Loctite", "LOC-243-50", "Vida sabitleyici 243 (50 ml)", "tüp", 0.03, 640, (1, 2), 12),
            ("Loctite", "LOC-270-50", "Vida sabitleyici 270 (50 ml)", "tüp", 0.015, 690, (1, 1), 12),
            ("Loctite", "LOC-542-50", "Boru sızdırmazlık 542 (50 ml)", "tüp", 0.012, 720, (1, 1), 12),
            ("Loctite", "LOC-638-50", "Rulman sabitleyici 638 (50 ml)", "tüp", 0.008, 880, (1, 1), 12),
            ("Loctite", "LOC-401-20", "Hızlı yapıştırıcı 401 (20 g)", "tüp", 0.02, 380, (1, 2), 9),
            ("Sika", "SIKAFLEX-221", "Poliüretan mastik (300 ml)", "tüp", 0.01, 260, (1, 2), 9),
            ("WD-40", "WD40-400", "Çok amaçlı sprey (400 ml)", "adet", 0.09, 190, (1, 3), 0),
            ("Würth", "KONTAKT-SPREY-400", "Kontak temizleyici (400 ml)", "adet", 0.03, 230, (1, 2), 0),
            # slow-moving chemicals: the opening lot ages on the shelf → EXPIRED / NEAR in the expiry report
            ("Sika", "SIKA-PRIMER-3N", "Astar Primer 3N (250 ml)", "kutu", 0.001, 1150, (1, 1), 9),
            ("Loctite", "LOC-5910-300", "Flanş contası 5910 (300 ml)", "tüp", 0.001, 980, (1, 1), 12),
            ("Molykote", "MOLY-1000-100", "Montaj pastası 1000 (100 g)", "tüp", 0.001, 1350, (1, 1), 12),
            ("Loctite", "LOC-3463-114", "Metal tamir macunu 3463 (114 g)", "adet", 0.001, 720, (1, 1), 11)):
        add("Yağ / gres / kimyasal", brand, code, name, {"ambalaj": unit}, rate, price, unit=unit, lot=lot, life=life)

    # --- power transmission ---
    for prof, lens in (("SPZ", (1000, 1180, 1250, 1400, 1600)), ("SPA", (1250, 1500, 1800, 2000)),
                       ("SPB", (1600, 2000, 2500, 3150)), ("A", (965, 1067, 1270)), ("B", (1270, 1524, 1905))):
        for ln in lens:
            add("V-kayış", "Optibelt", f"{prof}-{ln}", f"V-kayış {prof} {ln} mm", {"profil": prof, "uzunluk": ln},
                0.006, 140 + ln * 0.12, lot=(1, 3))
    for code, name in (("08B-1", "1/2\""), ("10B-1", "5/8\""), ("12B-1", "3/4\""), ("16B-1", "1\""), ("20B-1", "1 1/4\"")):
        add("Zincir / kaplin", "Renold", f"{code}-5M", f"Makaralı zincir {code} {name} (5 m)", {"olcu": code}, 0.004,
            900 + int(code[:2]) * 90, unit="makara")
        add("Zincir / kaplin", "Renold", f"{code}-BAKLA", f"Ek baklası {code}", {"olcu": code}, 0.015, 45, lot=(1, 4))
    for n in (19, 24, 28, 38, 42):
        add("Zincir / kaplin", "KTR", f"ROTEX-{n}", f"Kaplin seti Rotex {n}", {"olcu": str(n)}, 0.003, 900 + n * 40)
        add("Zincir / kaplin", "KTR", f"ROTEX-{n}-92SHA", f"Kaplin yıldızı Rotex {n} 92 ShA", {"olcu": str(n)}, 0.015,
            120 + n * 4, lot=(1, 2))
    for code, name, ratio, price in (("R37DRN80M4", "Helisel redüktörlü motor R37", 28.8, 24000),
                                     ("K47DRN90S4", "Konik dişli redüktör K47", 41.6, 33000),
                                     ("F67DRN100L4", "Paralel milli redüktör F67", 22.4, 39000),
                                     ("MN02-0.75", "Redüktörlü motor MN02 0,75 kW", 30, 15500),
                                     ("KR4-1.5", "Konik redüktör KR4 1,5 kW", 20, 21000)):
        add("Redüktör", "SEW" if code[0] in "RKF" else "Yılmaz", code, name, {"tip": name, "oran": ratio}, 0.001, price)

    # --- welding consumables (fastest moving) ---
    for code, name, rate, price, lot in (("140.0242", "Kontak memesi M6 Ø1,2 CuCrZr", 1.4, 9, (10, 30)),
                                         ("140.0179", "Kontak memesi M6 Ø1,0 CuCrZr", 0.7, 9, (10, 20)),
                                         ("140.0059", "Kontak memesi M6 Ø0,8 CuCrZr", 0.15, 9, (5, 10)),
                                         ("145.0123", "Gaz memesi konik Ø15", 0.6, 85, (2, 6)),
                                         ("145.0041", "Gaz memesi silindirik Ø17", 0.25, 85, (2, 4)),
                                         ("142.0003", "Gaz dağıtıcı", 0.25, 60, (2, 4)),
                                         ("124.0136", "Tel kılavuzu Ø1,0-1,2 3 m", 0.08, 340, (1, 2)),
                                         ("780.0225", "Torç boynu 22°", 0.02, 4200, (1, 1)),
                                         ("780.0245", "Torç boynu 45°", 0.01, 4200, (1, 1)),
                                         ("192.0080", "Çapak önleyici sprey (400 ml)", 0.35, 140, (2, 6)),
                                         ("PK-F16-CUCR", "Punta elektrot kepi F16", 0.7, 28, (10, 20)),
                                         ("PK-F20-CUCR", "Punta elektrot kepi F20", 0.35, 34, (10, 20)),
                                         ("SG2-1.0-15", "Kaynak teli SG2 Ø1,0 (15 kg)", 0.5, 1450, (1, 4))):
        add("Kaynak sarfı", "Binzel" if code[0].isdigit() else "Kaynak Teknik", code, name, {"olcu": name.split()[-1]},
            rate, price, unit="makara" if code.startswith("SG2") else "adet", lot=lot)
    return P


def _events(rnd, rate: float) -> int:
    n = int(rate)
    return n + (1 if rnd.random() < rate - n else 0)


def seed_factory(s, seed: int = 11, days: int = 365, progress=None, intensity: float = 3.0) -> dict:
    """Loads large factory data into an empty database. intensity: consumption intensity factor (3 → ~40 issues a day).
    progress(day, total) optional progress callback."""
    from ..models import StockCount
    rnd = random.Random(seed)
    now = datetime.now().replace(second=0, microsecond=0)
    for u, name, role, pw in USERS:
        auth.create_user(s, u, name, role, pw, actor="demo")
    stock.generate_locations(s, "ANA", list("ABCDEFGHIJKLMN"), 10, 5)        # 700 shelves
    stock.generate_locations(s, "KUCUK", list("KLM"), 8, 4)                   # 96 line-side shelves
    ana = [l["full"] for l in stock.list_locations(s, "ANA", {"NORMAL"})]
    kucuk = [l["full"] for l in stock.list_locations(s, "KUCUK", {"NORMAL"})]
    locs = {l.id: l for l in s.scalars(select(stock.Location))}
    loc_id = {l.full_code: i for i, l in locs.items()}
    for line, names in LINES.items():
        for n in names:
            maintenance.save_machine(s, None, n, line, user="demo")

    # ---- katalog ----
    cat_obj = {n: catalog.save_category(s, None, n, catalog.parse_fields(f), prefix=pre)
               for n, (pre, f, _l, _s) in CATS.items()}
    items = []
    for d in _products(rnd):
        pre, _f, lines, sup = CATS[d["cat"]]
        p = catalog.save_product(s, None, {"brand": d["brand"], "code": d["code"], "name": d["name"],
                                           "category_id": cat_obj[d["cat"]].id, "unit": d["unit"], "specs": d["specs"],
                                           "price": d["price"], "supplier": sup, "shelf_life_months": d["life"],
                                           "description": f"{d['cat']} — {', '.join(lines[:3])}"}, actor="demo")
        items.append({**d, "pid": p.id, "lines": lines, "sup": sup})
    for pid, d in belts.seed_catalog(s)["ids"]:                         # the invented belt sample (assembly / packaging)
        if d["unit"] == "rulo":
            continue
        rate = 0.05 if d["specs"].get("dayanim") == "Dayanıksız" else 0.02 if d["category"] == belts.CONVEYOR else 0.008
        items.append({"cat": d["category"], "pid": pid, "rate": rate, "lot": (1, 1), "unit": d["unit"], "life": 0,
                      "lines": ["Montaj", "Paketleme", "Boyahane"], "sup": "Kayış Tedarik A.Ş."})

    # ---- rules, locations (adjacent shelves in category order) ----
    machines = {ln: names for ln, names in LINES.items()}
    small_i = 0
    for i, it in enumerate(items):
        it["rate"] *= intensity
        lo, hi = it["lot"]
        daily = it["rate"] * (lo + hi) / 2
        lead = LEAD.get(it["sup"], 5)
        it["min"] = max(1, math.ceil(daily * (lead + 10) * 1.6))       # lead time + weekly review + safety
        # reorder point above min: with weekly orders goods arrive before stock falls to min (a planned store)
        it["rop"] = it["min"] + math.ceil(daily * (lead + 7))
        it["max"] = max(it["rop"] + (1 if it.get("price", 0) > 8000 else 2), math.ceil(daily * 35) + it["rop"])
        it["home"] = ana[i % len(ana)]
        stock.set_rule(s, it["pid"], "ANA", it["min"], it["max"])
        it["small"] = None
        if daily >= 0.12 and small_i < len(kucuk):                     # fast-moving: also has a line-side shelf
            it["small"] = kucuk[small_i]
            small_i += 1
            it["smin"] = max(hi, math.ceil(daily * 2))
            it["smax"] = max(it["smin"] * 2 + hi, math.ceil(daily * 6))
            stock.set_rule(s, it["pid"], "KUCUK", it["smin"], it["smax"])
    # every part is fitted to specific machines; a regular replacement period per machine × part (real maintenance pattern)
    sched = []                                        # [next day, item, machine, period]
    for it in items:
        pool = [m for ln in it["lines"] for m in machines[ln]]
        k = max(1, min(len(pool), math.ceil(it["rate"] * 20)))
        for m in rnd.sample(pool, k):
            period = k / it["rate"]
            sched.append([rnd.uniform(0, period), it, m, period])
    t0 = now - timedelta(days=days, hours=4)
    for i, it in enumerate(items):                                     # opening stock: into receiving, then onto the shelf
        q = max(1, it["max"] - rnd.randint(0, it["max"] // 3))
        ts = t0 + timedelta(seconds=20 * i)
        stock.receive(s, it["pid"], q, "ANA", ref="AÇILIŞ", note="Açılış stoğu", user="muhendis", ts=ts)
        stock.putaway(s, it["pid"], q, "ANA:GIRIS", it["home"], user=rnd.choice(OPERATORS), ts=ts + timedelta(hours=2))

    def tot(pid, wh, kinds=("NORMAL",)):
        out = {}
        for (lid, _p), q in stock.totals(s, pid).items():
            l = locs[lid]
            if l.warehouse.code == wh and l.kind in kinds and q > 0:
                out[l.full_code] = q
        return out

    pending, on_order = [], set()             # (arrival day, pid, quantity, order no, last part?)
    stats = {"issues": 0, "orders": 0, "receipts": 0, "stockouts": 0, "counts": 0}
    by_pid = {it["pid"]: it for it in items}
    wo = 260000
    shelves = [(it, it["home"]) for it in items] + [(it, it["small"]) for it in items if it["small"]]
    rnd.shuffle(shelves)
    rot = 0

    for day in range(days - 1, -1, -1):
        base = now - timedelta(days=day)
        if progress:
            progress(days - day, days)
        if base.weekday() == 6:
            continue
        clock = base.replace(hour=7, minute=30)
        if clock >= now:
            clock = now - timedelta(hours=3)

        def tick(lo=1, hi=8):
            nonlocal clock
            clock += timedelta(minutes=rnd.randint(lo, hi))
            return min(clock, now - timedelta(minutes=5))

        # 1) order deliveries: receipt (into receiving) + putaway
        for row in [r for r in pending if r[0] >= day]:             # a delivery falling on a Sunday arrives on Monday
            pending.remove(row)
            _, pid, q, no, last = row
            it = by_pid[pid]
            stock.receive(s, pid, q, "ANA", order_no=no, ref=f"IRS-{rnd.randint(10000, 99999)}",
                          user=rnd.choice(OPERATORS), ts=tick(2, 6))
            stock.putaway(s, pid, q, "ANA:GIRIS", it["home"], user=rnd.choice(OPERATORS), ts=tick(5, 25))
            stats["receipts"] += 1
            if last:
                on_order.discard(pid)
        # 2) Monday / Thursday: line-side top-up (main → line-side)
        if base.weekday() in (0, 3):
            for it in items:
                if not it["small"]:
                    continue
                have = sum(tot(it["pid"], "KUCUK").values())
                if have > it["smin"] * 2:                              # topped up before it falls to half of the target
                    continue
                src = tot(it["pid"], "ANA")
                if not src:
                    continue
                a, q = max(src.items(), key=lambda x: x[1])
                q = min(it["smax"] - have, q - it["min"])               # the main warehouse does not go below min
                if q > 0:
                    try:
                        stock.relocate(s, it["pid"], q, a, it["small"], user=rnd.choice(OPERATORS), ts=tick(1, 4),
                                       note="Hat başı ikmali")
                    except stock.StockError:
                        pass
        # 3) issues during the day (machine, work order, technician)
        t_day = days - 1 - day
        todo = []
        for row in sched:                                  # replacements that are due (those falling on Sunday on Monday)
            if row[0] <= t_day:
                todo.append((row[1], row[2]))
                late = rnd.random() < 0.08                 # a replacement occasionally late / failing early
                row[0] = t_day + row[3] * (rnd.uniform(1.25, 1.6) if late else rnd.uniform(0.8, 1.1))
        rnd.shuffle(todo)
        for it, mach in todo:
            pid = it["pid"]
            lo, hi = it["lot"]
            q = rnd.randint(lo, hi)
            pool = (tot(pid, "KUCUK") if it["small"] else {}) or tot(pid, "ANA")
            if not pool:
                stats["stockouts"] += 1
                continue
            src = max(pool, key=pool.get)
            q = min(q, pool[src])
            wo += rnd.randint(1, 3)
            try:
                if (it["cat"] in ("Rulman", "V-kayış", belts.CONVEYOR) and src.startswith("KUCUK:")
                        and rnd.random() < 0.06 and pool[src] >= q):          # to the area only from the line-side store
                    stock.to_area(s, pid, q, src, ref=mach, note="Planlı bakım", user=rnd.choice(OPERATORS),
                                  ts=tick(), receiver=rnd.choice(TECHS))
                    stock.close_area(s, pid, stock.DEFAULT_AREA, q, user=rnd.choice(OPERATORS), ts=tick(20, 90))
                else:
                    who = rnd.choice(OPERATORS + ENGINEERS[:1])
                    stock.issue(s, pid, q, src, ref=mach, note=rnd.choice(PURPOSE.get(it["cat"], PURPOSE_DEFAULT)),
                                user=who, ts=tick(), receiver=rnd.choice(TECHS), work_order=f"İE-{wo}")
                    if rnd.random() < 0.02 and it["unit"] == "adet":
                        stock.return_from_use(s, pid, 1, it["home"], ref="İade", note="Ölçü uymadı / kullanılmadı",
                                              user=who, ts=tick(10, 60))
                maintenance.learn_part(s, mach, pid)
                stats["issues"] += 1
            except stock.StockError:
                continue
        # 4) Monday: an order per supplier for items below critical
        if base.weekday() == 0 and day > 0:
            have_all: dict[int, float] = {}                 # the main-warehouse rule looks at stock in the main warehouse
            for (lid, pid), q in stock.totals(s).items():
                if locs[lid].warehouse.code == "ANA":
                    have_all[pid] = have_all.get(pid, 0) + q
            need: dict[str, list] = {}
            for it in items:
                h = have_all.get(it["pid"], 0)
                if it["pid"] not in on_order and h <= it["rop"]:
                    need.setdefault(it["sup"], []).append((it["pid"], it["max"] - h))
            for sup, lines in need.items():
                eng = rnd.choice(ENGINEERS)
                lead = LEAD.get(sup, 5)
                o = maintenance.create_order(s, lines, sup, expected=base + timedelta(days=lead),
                                             note="Haftalık ikmal (sipariş noktası altı)", user=eng)
                o.created_at = tick(1, 3)
                stats["orders"] += 1
                for pid, q in lines:
                    on_order.add(pid)
                    arr = day - lead - (rnd.randint(4, 10) if rnd.random() < 0.12 else rnd.randint(-1, 1))
                    if rnd.random() < 0.1 and q >= 4:                     # partial delivery
                        q1 = q // 2
                        pending += [(arr, pid, q1, o.no, False), (arr - rnd.randint(3, 7), pid, q - q1, o.no, True)]
                    else:
                        pending.append((arr, pid, q, o.no, True))
        # 5) cycle count: every working day ~1/24 of the shelves are counted in turn (each shelf about every 4 weeks); most
        #    without difference, a few 1 short. Shelves skipped in between show as "waiting to be counted" today.
        cnt_user = rnd.choice(OPERATORS)
        for _ in range(math.ceil(len(shelves) / 24)):
            it, addr = shelves[rot % len(shelves)]
            rot += 1
            if rnd.random() < 0.04:
                continue
            lots = [(b, q) for (lid, _p, b), q in stock.lots(s, it["pid"]).items() if lid == loc_id[addr]]
            if not lots:
                continue
            tot_q = sum(q for _b, q in lots)
            if rnd.random() < 0.06 and tot_q > 2:
                stock.adjust_to(s, it["pid"], addr, tot_q - 1, user=cnt_user, ts=tick(2, 6), note="Döngüsel sayım")
            else:
                r = sample_count(s, addr, [(it["pid"], b, q) for b, q in lots], cnt_user,
                                             rnd.choice(ENGINEERS), note="Döngüsel sayım")
                if r:
                    sc, t0 = s.get(StockCount, r["count_id"]), tick(2, 6)
                    sc.created_at = sc.counted_at = sc.closed_at = t0
            stats["counts"] += 1
        if day % 30 == 0:
            s.commit()

    # ---- today's pending work ----
    today = now - timedelta(hours=1)
    waiting = rnd.sample([it for it in items if it["unit"] == "adet" and it["pid"] not in on_order], 8)
    for it in waiting:                                                # received today, waiting for putaway
        stock.receive(s, it["pid"], max(2, it["min"]), "ANA", ref=f"IRS-{rnd.randint(10000, 99999)}",
                      user="ali.yildiz", note="Bugün gelen teslimat", ts=today)
    for it in [x for x in items if x["cat"] in ("Rulman", "V-kayış") and x["small"]]:  # open maintenance in the area
        src = tot(it["pid"], "KUCUK")                 # issue to area only from the line-side store
        if not (src and max(src.values()) >= 2):      # flow: main → line-side first
            ana = tot(it["pid"], "ANA")
            if not (ana and max(ana.values()) >= 2):
                continue
            try:
                stock.relocate(s, it["pid"], 2, max(ana, key=ana.get), it["small"], user="veli.cetin",
                               ts=now - timedelta(hours=3))
            except stock.StockError:
                continue
            src = tot(it["pid"], "KUCUK")
        if src and max(src.values()) >= 2:
            a = max(src, key=src.get)
            stock.to_area(s, it["pid"], 2, a, ref="Pres P2 630t", note="Yıllık revizyon (devam ediyor)",
                          user="veli.cetin", ts=now - timedelta(hours=2), receiver="Hakan Öz")
            break
    # today's counts: one without difference, one with a small difference, two with large differences (pending approval)
    stocked = [it for it in items if any(lid == loc_id[it["home"]] and q >= 4
                                         for (lid, _p, _b), q in stock.lots(s, it["pid"]).items())]
    for j, it in enumerate(rnd.sample(stocked, 4)):
        lots = [(b, q) for (lid, _p, b), q in stock.lots(s, it["pid"]).items() if lid == loc_id[it["home"]]]
        b0, q0 = lots[0]
        counted = q0 if j == 0 else q0 - 1 if j == 1 else 0 if j == 2 else q0 // 3
        sample_count(s, it["home"], [(it["pid"], b0, counted)] + [(it["pid"], b, q) for b, q in lots[1:]],
                                 "mehmet.tas", "kemal.arslan", note="Günlük sayım")
    # count orders waiting to be counted (opened by the engineer today)
    free = [it["home"] for it in rnd.sample(stocked, min(12, len(stocked)))]
    counting.open_counts(s, free[:6], "kemal.arslan", "Ay sonu sayımı")
    # reservations: upcoming planned maintenance
    for k, it in enumerate(rnd.sample([x for x in items if x["cat"] in ("Rulman", "V-kayış", "Filtre", "Hidrolik")], 30)):
        free = reservations.available(s, it["pid"])
        if free >= 2 and k < 30:
            line = rnd.choice(it["lines"])
            reservations.create(s, it["pid"], min(2, int(free)), f"İE-{wo + 100 + k}", rnd.choice(ENGINEERS),
                                machine=rnd.choice(machines[line]), needed=now + timedelta(days=rnd.randint(1, 14)),
                                note="Planlı bakım için ayrıldı")
    # supplier barcode: EAN for fast-moving items
    for k, it in enumerate([x for x in items if x.get("small")][:60]):
        catalog.link_barcode(s, f"8690{it['pid']:08d}", it["pid"])
    auth.audit(s, "demo", "DEMO_SEED", f"fabrika örnek verisi: {len(items)} kalem, {days} gün")
    stats.update(products=len(items), machines=sum(len(v) for v in LINES.values()), users=len(USERS),
                 open_orders=len({r[3] for r in pending}), waiting=len(waiting))
    return stats
