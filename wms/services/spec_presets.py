# Copyright (c) 2026 Selim Birincioğlu. MIT License.
"""Shared optional technical fields for the desktop and web product forms."""
import re

PRESETS = {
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
}

CHOICES = {
    "Fren": ("Var", "Yok"), "Besleme tipi (AC/DC)": ("AC", "DC"),
    "Algılama tipi": ("Endüktif", "Kapasitif", "Fotoelektrik", "Manyetik", "Ultrasonik"),
    "Çıkış tipi (PNP/NPN, NO/NC)": ("PNP NO", "PNP NC", "NPN NO", "NPN NC", "4–20 mA", "0–10 V"),
    "Enkoder tipi": ("Artımlı", "Mutlak"), "Valf tipi / konum": ("2/2", "3/2", "5/2", "5/3"),
    "Malzeme": ("PVC", "PU", "Kauçuk", "Silikon"), "İç boşluk": ("C2", "CN", "C3", "C4"),
    "Sızdırmazlık": ("Açık", "ZZ", "2RS"), "Rulman tipi": ("Bilyalı", "Makaralı", "İğneli"),
    "Çalışma tipi": ("Tek etkili", "Çift etkili"), "Kontak tipi": ("NO", "NC", "NO + NC"),
    "Tetikleyici tipi": ("Makaralı kol", "Makaralı pim", "Pim", "Yaylı kol"),
}


def format_value(value: str, unit: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("Özellik değeri girin")
    if unit and not re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", value):
        raise ValueError("Değeri sayı olarak girin, birimi listeden seçin")
    return f"{value} {unit}" if unit else value
