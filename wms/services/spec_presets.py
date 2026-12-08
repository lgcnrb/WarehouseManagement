# Copyright (c) 2026 Selim Birincioğlu. MIT License.
"""Shared optional technical fields for the desktop and web product forms."""
import re

from . import electrical_presets, industrial_presets

PRESETS = {
    **industrial_presets.CATEGORIES,
    **electrical_presets.AUTOMATION,
    **electrical_presets.ELECTRICAL,
    **electrical_presets.ELECTRONICS,
    "Servo motor": {"Güç": ("W", "kW"), "Gerilim": ("V",), "Akım": ("A", "mA"), "Tork": ("Nm",),
                    "Devir": ("rpm",), "Mil çapı": ("mm",), "Fren": (), "Enkoder tipi": ()},
    "Servo sürücü": {"Güç": ("W", "kW"), "Giriş gerilimi": ("V",), "Çıkış akımı": ("A", "mA"), "Haberleşme": ()},
    "Pnömatik valf": {"Valf tipi / konum": (), "Bağlantı dişi": (), "Çalışma basıncı": ("bar", "kPa"),
                      "Debi": ("L/min",), "Bobin gerilimi": ("V",), "Besleme tipi (AC/DC)": ()},
    "Pnömatik silindir": {"Piston çapı": ("mm",), "Strok": ("mm", "cm"), "Çalışma basıncı": ("bar", "kPa"),
                          "Bağlantı dişi": (), "Çalışma tipi": ()},
    "Solenoid / bobin": {"Gerilim": ("V",), "Besleme tipi (AC/DC)": (), "Akım": ("mA", "A"),
                        "Güç": ("W", "VA"), "Soket tipi": (), "Koruma sınıfı": ()},
    "Sensör": {"Algılama tipi": (), "Algılama mesafesi": ("mm", "cm", "m"), "Besleme gerilimi": ("V",),
               "Çıkış tipi (PNP/NPN, NO/NC)": (), "Çıkış akımı": ("mA", "A"),
               "Kablo uzunluğu": ("m", "cm"), "Soket tipi": (), "Koruma sınıfı": ()},
    "Limit şalteri": {"Kontak tipi": (), "Gerilim": ("V",), "Akım": ("mA", "A"), "Tetikleyici tipi": (),
                     "Kablo uzunluğu": ("m", "cm"), "Koruma sınıfı": ()},
    "Enkoder": {"Enkoder tipi": (), "Çözünürlük": ("PPR", "bit"), "Besleme gerilimi": ("V",),
                "Çıkış / protokol": (), "Mil çapı": ("mm",), "Kablo uzunluğu": ("m", "cm")},
    "Konveyör kayışı": {"Uzunluk": ("mm", "cm", "m"), "Genişlik": ("mm", "cm", "m"), "Kalınlık": ("mm",),
                      "Malzeme": (), "Profil / diş tipi": (), "Diş adımı": ("mm",)},
    "Rulman": {"İç çap": ("mm",), "Dış çap": ("mm",), "Genişlik": ("mm",), "Rulman tipi": (),
               "Sızdırmazlık": (), "İç boşluk": ()},
    "Konveyör bandı": {"Uzunluk": ("mm",), "Genişlik": ("mm",), "Kalınlık": ("mm",), "Malzeme": (),
                      "Yüzey tipi": (), "Tip kodu": ()},
    "Senkron kayış": {"Profil": (), "Hatve": ("mm",), "Diş sayısı": ("adet",), "Genişlik": ("mm",),
                     "Uzunluk": ("mm",)},
    "V kayışı": {"Profil": (), "Üst genişlik": ("mm",), "Yükseklik": ("mm",), "Uzunluk": ("mm",),
                "Uzunluk referansı": ()},
    "BT ve ağ": {"Parça türü": (), "Port sayısı": ("adet",), "Bağlantı": (), "Veri hızı": ("Mbit/s", "Gbit/s")},
    "Güç kaynağı": {"Giriş gerilimi": ("V",), "Çıkış gerilimi": ("V",), "Çıkış akımı": ("A",), "Güç": ("W",)},
    "Kablo ve konnektör": {"Soket tipi": (), "Pin sayısı": ("adet",), "Kablo uzunluğu": ("m",),
                          "Kesit": ("mm²",), "Koruma sınıfı": ()},
    "Bağlantı elemanı": {"Parça türü": (), "Diş ölçüsü": (), "Diş adımı": ("mm",), "Uzunluk": ("mm",),
                        "Malzeme": (), "Dayanım sınıfı": ()},
    "Burç ve yatak": {"İç çap": ("mm",), "Dış çap": ("mm",), "Uzunluk": ("mm",), "Malzeme": ()},
    "Filtre": {"Filtre tipi": (), "Filtrasyon derecesi": ("µm",), "Debi": ("L/min",), "Bağlantı dişi": ()},
    "Buton ve sinyal": {"Parça türü": (), "Montaj çapı": ("mm",), "Kontak tipi": (), "Renk": (), "Gerilim": ("V",)},
}

CHOICES = {
    "Bobin besleme tipi": ("AC", "DC", "AC/DC"), "Açma eğrisi": ("B", "C", "D", "K", "Z"),
    "Dijital çıkış teknolojisi": ("Röle", "Transistör PNP", "Transistör NPN", "Triyak"),
    "Analog sinyal aralığı": ("0–10 V", "±10 V", "0–20 mA", "4–20 mA"),
    "Algılayıcı eleman": ("Pt100", "Pt1000", "Termokupl K", "Termokupl J", "NTC"),
    "Kanal tipi": ("N kanal", "P kanal"), "Polarite": ("Kutuplu", "Kutupsuz"),
    "Kaçak akım tipi": ("AC", "A", "F", "B"), "Bağlama tekniği": ("Vidalı", "Yaylı", "Push-in"),
    "Fren": ("Var", "Yok"), "Besleme tipi (AC/DC)": ("AC", "DC"),
    "Algılama tipi": ("Endüktif", "Kapasitif", "Fotoelektrik", "Manyetik", "Ultrasonik"),
    "Çıkış tipi (PNP/NPN, NO/NC)": ("PNP NO", "PNP NC", "NPN NO", "NPN NC", "4–20 mA", "0–10 V"),
    "Enkoder tipi": ("Artımlı", "Mutlak"), "Valf tipi / konum": ("2/2", "3/2", "5/2", "5/3"),
    "Malzeme": ("PVC", "PU", "Kauçuk", "Silikon"), "İç boşluk": ("C2", "CN", "C3", "C4"),
    "Sızdırmazlık": ("Açık", "ZZ", "2RS"), "Rulman tipi": ("Bilyalı", "Makaralı", "İğneli"),
    "Çalışma tipi": ("Tek etkili", "Çift etkili"), "Kontak tipi": ("NO", "NC", "NO + NC"),
    "Tetikleyici tipi": ("Makaralı kol", "Makaralı pim", "Pim", "Yaylı kol"),
}


CATEGORY_TERMS = {
    "Operatör paneli": ("HMI", "dokunmatik operatör paneli"),
    "Frekans sürücüsü": ("VFD", "frekans konvertörü"),
    "Emniyet rölesi": ("safety relay",), "Işık perdesi": ("light curtain",),
    "Dijital I/O modülü": ("dijital giriş modülü", "dijital çıkış modülü"),
    "Analog I/O modülü": ("analog giriş modülü", "analog çıkış modülü"),
    "Kaçak akım koruma şalteri": ("RCCB",), "Otomatik sigorta": ("MCB",),
    "Kondansatör": ("kapasitör", "capacitor"), "Direnç": ("resistor",),
    "Konveyör bandı": ("konveyör bant", "konveyör kayışı", "conveyor belt"),
    "Senkron kayış": ("triger kayışı", "zaman kayışı", "timing belt"),
    "Sensör": ("sensörü", "sensor"),
    "Rulman": ("rulmanı", "bearing"),
    "Güç kaynağı": ("power supply",),
    "Pnömatik silindir": ("pneumatic cylinder",),
    "Servo motor": ("servo motoru", "servomotor"),
}


def suggested_category(product_name, categories):
    """Prefer the longest complete phrase; ties require manual selection."""
    from .picklists import key

    def words(value):
        return tuple(key(w) for w in re.findall(r"[^\W_]+", value) if key(w))

    tokens = words(product_name)
    scores = {}
    for category in categories:
        name = category["name"]
        for phrase in (name, *CATEGORY_TERMS.get(name, ())):
            term = words(phrase)
            if term and any(tokens[i:i + len(term)] == term for i in range(len(tokens))):
                cid = category["id"]
                scores[cid] = max(scores.get(cid, 0), len(term))
    best = max(scores.values(), default=0)
    winners = [cid for cid, score in scores.items() if score == best]
    return winners[0] if len(winners) == 1 else None


def format_value(value: str, unit: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Özellik değeri girin")
    if unit and not re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", value):
        raise ValueError("Değeri sayı olarak girin, birimi listeden seçin")
    return f"{value} {unit}" if unit else value
