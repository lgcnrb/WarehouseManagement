# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# SPDX-License-Identifier: MIT
"""Industrial catalogue templates grouped by the function of the part."""

AUTOMATION = {
    "PLC": {"Ürün serisi": (), "Besleme gerilimi": ("V",), "Dijital giriş sayısı": ("adet",),
            "Dijital çıkış sayısı": ("adet",), "Haberleşme": ()},
    "Dijital I/O modülü": {"Uyumlu ürün serisi": (), "Dijital giriş sayısı": ("adet",),
                          "Dijital çıkış sayısı": ("adet",), "Dijital çıkış teknolojisi": (), "Sinyal gerilimi": ("V",)},
    "Analog I/O modülü": {"Uyumlu ürün serisi": (), "Analog giriş sayısı": ("adet",), "Analog çıkış sayısı": ("adet",),
                         "Analog sinyal aralığı": (), "Dönüştürücü çözünürlüğü": ("bit",)},
    "Operatör paneli": {"Ekran boyutu": ("inç",), "Ekran çözünürlüğü": (), "Besleme gerilimi": ("V",), "Haberleşme": ()},
    "Frekans sürücüsü": {"Motor gücü": ("kW",), "Anma çıkış akımı": ("A",), "Giriş faz sayısı": ("adet",),
                        "Giriş gerilimi alt sınırı": ("V",), "Giriş gerilimi üst sınırı": ("V",), "Haberleşme": ()},
    "Emniyet rölesi": {"Besleme gerilimi": ("V",), "Emniyet giriş tipi": (), "Emniyet çıkış sayısı": ("adet",),
                      "Sıfırlama tipi": ()},
    "Işık perdesi": {"Koruma yüksekliği": ("mm",), "Algılama çözünürlüğü": ("mm",),
                    "Çalışma mesafesi": ("m",), "Emniyet çıkış tipi": ()},
    "Sıcaklık probu": {"Algılayıcı eleman": (), "Ölçüm alt sınırı": ("°C",), "Ölçüm üst sınırı": ("°C",),
                      "Prob çapı": ("mm",), "Prob uzunluğu": ("mm",)},
}

ELECTRICAL = {
    "Kontaktör": {"Kutup sayısı": ("adet",), "Kullanım kategorisi": (), "Anma çalışma akımı": ("A",),
                 "Bobin gerilimi": ("V",), "Bobin besleme tipi": (), "Yardımcı kontak düzeni": ()},
    "Otomatik sigorta": {"Kutup sayısı": ("adet",), "Anma akımı": ("A",), "Açma eğrisi": (),
                        "Kesme kapasitesi": ("kA",), "Anma gerilimi": ("V",)},
    "Eriyen telli sigorta": {"Anma akımı": ("A",), "Anma gerilimi": ("V",), "Sigorta sınıfı": (), "Gövde ölçüsü": ()},
    "Kaçak akım koruma şalteri": {"Kutup sayısı": ("adet",), "Anma akımı": ("A",),
                                 "Anma kaçak akımı": ("mA",), "Kaçak akım tipi": ()},
    "Termik aşırı yük rölesi": {"Ayar akımı alt sınırı": ("A",), "Ayar akımı üst sınırı": ("A",),
                               "Açma sınıfı": (), "Uyumlu ürün serisi": ()},
    "Röle": {"Bobin gerilimi": ("V",), "Bobin besleme tipi": (), "Kontak düzeni": (), "Montaj tipi": ()},
    "Klemens": {"Klemens tipi": (), "Bağlama tekniği": (), "Anma kesiti": ("mm²",),
               "Anma akımı": ("A",), "Kat sayısı": ("adet",)},
    "Transformatör": {"Anma görünür gücü": ("VA",), "Primer gerilimi": ("V",), "Sekonder gerilimi": ("V",),
                      "Faz sayısı": ("adet",)},
}

ELECTRONICS = {
    "Direnç": {"Direnç değeri": ("Ω", "kΩ", "MΩ"), "Tolerans": ("%",), "Anma gücü": ("W",), "Kılıf kodu": ()},
    "Kondansatör": {"Kapasitans": ("µF", "nF", "pF"), "Anma gerilimi": ("V",), "Dielektrik tipi": (),
                   "Polarite": (), "Kılıf kodu": ()},
    "Endüktör": {"Endüktans": ("µH", "mH"), "Anma akımı": ("A",), "Doyma akımı": ("A",), "Kılıf kodu": ()},
    "Diyot": {"Diyot tipi": (), "Tekrarlamalı tepe ters gerilimi": ("V",), "Ortalama ileri akım": ("A",),
             "Kılıf kodu": ()},
    "MOSFET": {"Kanal tipi": (), "Drain-source gerilimi": ("V",), "Sürekli drain akımı": ("A",), "Kılıf kodu": ()},
    "Entegre devre": {"Devre işlevi": (), "Besleme alt sınırı": ("V",), "Besleme üst sınırı": ("V",),
                     "Pin sayısı": ("adet",), "Kılıf kodu": ()},
    "Elektronik kart": {"Kart işlevi": (), "Kart revizyonu": (), "Uyumlu ürün serisi": (), "Besleme gerilimi": ("V",)},
}
