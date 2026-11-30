# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Operations page: operation definitions, groups and "when to use" texts (no code)."""
# key: (label, description, source, target, warehouse, quantity label)
#   source: from = warehouse location with stock, from_any = count location, area = equipment area with stock
#   target: shelf = shelf, any = shelf/receiving, area = equipment area
OPS = {
    "receive": ("Mal geldi", "Gelen paketi giriş alanına al: parti kodu şimdi verilir, etiketi pakete yapıştırılır",
                None, None, True, "Paketteki miktar"),
    "putaway": ("Rafa koy", "Parti etiketini okut, rafı seç: paketin tamamı rafa gider",
                "entry", "shelf", False, "Partinin miktarı"),
    "transfer": ("Küçük depoya gönder", "Ürünü ana depodan küçük depoya gönder; gerekirse küçük depodan ana depoya geri al "
                 "veya aynı depoda rafını değiştir",
                 "from", "move", False, "Taşınan miktar"),
    "issue": ("Kullanıldı", "Parça kullanıldı: raftan ya da alandan stoktan düşer", "from", None, False,
              "Tüketilen miktar"),
    "area_out": ("Alana ver", "Ürünü küçük depodan makine / hat / ekipman alanına ver; kullanılınca 'Tüket', artanı "
                 "'Alandan iade'",
                 "from", "area", False, "Verilen miktar"),
    "area_use": ("Alanda tüketildi", "Alana verilmiş parçanın kullanılan kısmını stoktan düş; kalanı alanda kalır",
                 "area", None, False, "Tüketilen miktar"),
    "area_close": ("Kullanılmayanı geri getir", "Alanda artan parçayı depoya geri al; kalanı alanda kalır",
                   "area", None, True, "İade edilen miktar"),
    "return_use": ("Kullanılmadan dönen", "Tüketime verilmiş ama kullanılmamış ürünü depoya geri al", None, "any",
                   False, "Dönen miktar"),
}

# "When to use?" for the person doing the operation — in plain words to avoid confusion
WHEN = {
    "receive": "Tedarikçiden paket geldiğinde: ürünü ve paketteki adedi girin (her paket ayrı kayıt); kutuda son "
               "kullanma tarihi varsa SKT'yi yazın. Kaydedince paketin PARTİ KODU verilir: etiketini basıp pakete "
               "yapıştırın.",
    "putaway": "Paketi rafa koyarken: önce paketin PARTİ ETİKETİNİ okutun (ya da yandaki listeden partiyi seçin), "
               "sonra rafı seçin / okutun. Miktar partinin tamamıdır, değiştirilemez. Parti kodu olmadan adresleme "
               "yapılmaz.",
    "transfer": "Akışın 3. adımı: ana depodaki ürünü küçük depoya gönderin (alana yalnızca küçük depodan verilir). "
                "Küçük depodan ana depoya geri almak veya rafını değiştirmek için de kullanılır. Tek adımda tamamlanır.",
    "area_out": "1) Parçayı makineye / hatta verirken. Küçük depodan alınır, ekipman alanına geçer; henüz "
                "tüketilmiş sayılmaz. Ürün ana depodaysa önce 'Küçük depo' adımında Taşı ile gönderin.",
    "area_use": "Alana verilen parça makinede kullanıldığında: kullanılan miktar stoktan düşer.",
    "area_close": "3) Alanda kullanılmayan parça depoya geri getirildiğinde: seçilen deponun giriş alanına döner.",
    "issue": "2) Parça kullanıldığında: alandaki (veya doğrudan raftaki) miktar stoktan düşer. Alandakiler listenin "
             "başındadır.",
    "return_use": "Depodan çıkmış ama kullanılmadan geri getirilen ürün için.",
}

# (key, title, operations) — the flow left to right (user, 2026-11-18): receiving → main → line-side store → area
GROUPS = [
    ("in", "1 · Mal geldi", ["receive"]),                               # goods receipt: the package gets its lot code
    ("main", "2 · Rafa koy", ["putaway"]),                         # the package goes onto its shelf (only way into a store)
    ("small", "3 · Küçük depoya gönder", ["transfer"]),          # main → line-side (back / shelf change also allowed)
    ("area", "4 · Makine", ["area_out", "issue", "area_close"]),      # issue to area → consume → return from area
]
AREA_SOURCE_WH = "KUCUK"                                 # issue to area only from the line-side store (= stock.AREA_SOURCE_WH)
GROUP_OF = {op: g for g, _, ops in GROUPS for op in ops}
PICK_OPS = {"issue": None, "transfer": None, "area_out": AREA_SOURCE_WH}   # op → warehouse filter
USE_OPS = {"issue", "area_out", "area_use", "area_close", "return_use"}
AREA_OPS = {"area_use", "area_close"}                    # source is an equipment area   # operations that ask for machine / what for
MACHINE_OPS = {"issue"}
from ...config import USE_REASONS  # noqa: E402
REASONS = USE_REASONS                                    # one list for the desktop, the field terminal and the web UI                     # machine / line required (the usage report is built from it)
OP_ALIAS = {"area_use": "issue", "return_use": "area_close"}   # old operation names (links) → the new three operations
INBOUND = {"receive", "return_use"}                   # the system assigns the lot code (new stock)
TRANSIT_SOURCE: dict = {}                                # no waiting (in transit) place: moves are direct
AUTO = "__auto__"                                        # no lot selected: oldest lot first (FIFO)
# operations checked for duplicate records. Not putaway: a package moves whole, the same package cannot be put
# away twice (the service rejects it); putting away TWO DIFFERENT packages of the same qty in a row is no duplicate.
DUP_TYPES = {"receive": "RECEIVE", "issue": "ISSUE", "area_out": "AREA_OUT", "return_use": "RETURN_USE"}
