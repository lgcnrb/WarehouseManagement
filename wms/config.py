# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Application constants, roles and permissions."""
import os

APP_NAME = "Depo Yönetimi"
APP_ORG = os.environ.get("WMS_SETTINGS_ORG", "WarehouseManagement")   # tests use a separate settings key
VERSION = "2.0.13"
AUTHOR = "Selim Birincioğlu"                  # copyright holder (LICENSE)
GITHUB_USERNAME = "lgcnrb"
AUTHOR_URL = f"https://github.com/{GITHUB_USERNAME}"
PROJECT_URL = f"{AUTHOR_URL}/WarehouseManagement"

from . import paths, setup_config  # noqa: E402

if "WMS_SETTINGS_ORG" not in os.environ:   # preferences of versions up to 1.5.4 (HKCU\Software\DepoYonetimi) move once
    paths.migrate_settings()

DATA_DIR = paths.data_home()          # %USERPROFILE%\.wms (an old .depo_yonetimi is migrated once, see paths.py)
# database: WMS_DB (e.g. a network database) > the name chosen in the installer (setup.ini) > warehouse.db
_db_file = setup_config.database_file(DATA_DIR) or paths.default_db(DATA_DIR)
DEFAULT_DB_URL = paths.resolve_db(os.environ.get("WMS_DB") or f"sqlite:///{_db_file.as_posix()}")
BACKUP_DIR = DATA_DIR / paths.BACKUPS

ROLES = {
    "ADMIN": "Yönetici",
    "ENGINEER": "Mühendis",
    "OPERATOR": "Operatör",
    "VIEWER": "İzleyici",
}
LEGACY_ROLES = {"MANAGER": "ENGINEER"}            # old "Depo sorumlusu" (store keeper) → Engineer (the schema 8 migration converts it too)

_STAFF = {"ADMIN", "ENGINEER"}
# permission -> allowed roles
PERMISSIONS = {
    "operate": _STAFF | {"OPERATOR"},             # add stock, putaway, issue, transfer, area, return
    "count": _STAFF | {"OPERATOR"},               # count entry (blind count for operators)
    "labels": _STAFF | {"OPERATOR"},
    "adjust": _STAFF,                             # open count / adjustment (system quantity visible)
    "stock_correct": {"ADMIN"},
    "approve": _STAFF,                            # approve count differences above the threshold (two-person rule)
    "cancel_any": _STAFF,                         # cancel any operation (operator: only their own from today)
    "catalog": _STAFF,                            # product, category, location, machine, barcode
    "rules": _STAFF,                              # critical stock rules, min/max suggestions
    "plan": _STAFF,                               # order, reservation, count plan settings
    "audit": _STAFF,                              # audit log screen
    "cost": _STAFF,                               # see prices, usage cost and stock value (desktop)
    "ifs": {"ADMIN"},                             # approve the company's IFS codes (everyone sees them)
    "users": {"ADMIN"},
    "settings": {"ADMIN"},
}


ROLE_INFO = {
    "ADMIN": "Her şey: kullanıcılar, ayarlar, yedekleme ve mühendisin tüm yetkileri.",
    "ENGINEER": "Katalog, makineler, kurallar, sipariş ve rezervasyon, açık sayım ve sayım farkı onayı, raporlar, "
                "denetim kaydı, her işlemin iptali ve tüm depo işlemleri.",
    "OPERATOR": "Stok ekle, adresleme, çıkış, transfer, alan işlemleri, kör sayım, etiket basma; yalnız kendi "
                "bugünkü işlemlerini iptal eder. Büyük sayım farkları mühendis onayına gider.",
    "VIEWER": "Yalnızca görüntüler: stok, ürünler, hareketler, raporlar. İşlem yapamaz.",
}

PERMISSION_LABELS = {
    "operate": "Depo işlemleri (stok ekle, adresleme, çıkış, transfer, iade)",
    "count": "Sayım girişi (kör sayım)",
    "labels": "Etiket basma",
    "adjust": "Açık sayım",
    "stock_correct": "Doğrudan stok düzeltme",
    "approve": "Sayım farkı onayı",
    "cancel_any": "Herkesin işlemini iptal etme",
    "catalog": "Ürün, kategori, adres ve makine yönetimi",
    "rules": "Kritik stok kuralları",
    "plan": "Sipariş, rezervasyon, sayım planı",
    "audit": "Denetim kaydı",
    "cost": "Maliyet ve fiyat görme",
    "ifs": "IFS kodunu onaylama",
    "users": "Kullanıcı yönetimi",
    "settings": "Ayarlar ve yedekleme",
}


# the one-time load of shelves, products and opening stock (services/full_load.py); the database guards use them too
LOAD_REF, LOAD_ACTION = "İLK YÜKLEME", "INITIAL_LOAD"
LOAD_INFO_ACTION = "LOAD_INFO"                 # a load without any stock (shelves and product data): it closes nothing
EMPTY_LOAD = "0 stok kaydı,"                   # 1.9.0 wrote LOAD_ACTION for such a load too: its text starts with this


def can(role: str, perm: str) -> bool:
    role = LEGACY_ROLES.get(role, role)
    return role in PERMISSIONS.get(perm, set())


# why a product is deactivated (the reason stays on the product; "Diğer" asks for a note)
DEACTIVATE_REASONS = ["Tedarikçi değişti", "Ürün değişti / yeni model geldi", "Üretimden kalktı, tedarik edilemiyor",
                      "Muadil ürüne geçildi", "Makine kaldırıldı / artık kullanılmıyor", "Hatalı veya mükerrer kayıt",
                      "Diğer"]
# address transfer: why the stock moves (optional, fixed list — nothing typed by hand)
MOVE_REASONS = ["Raf boşaltma", "Raf değişimi", "Depolar arası transfer", "Yer düzenleme", "Hasarlı raf / ambalaj",
                "Sayım sonrası düzeltme"]
# what a consumption was for (Consume form, field terminal, web UI) — fixed list so the usage report groups cleanly
USE_REASONS = ["Arıza", "Periyodik bakım", "Planlı değişim", "Revizyon / iyileştirme", "Kurulum / montaj", "Diğer"]

MOVEMENT_LABELS = {
    "RECEIVE": "Mal kabul",
    "PUTAWAY": "Adres değişimi",
    "ISSUE": "Kullanım (çıkış)",
    "TRANSFER_OUT": "Transfer ana → küçük",
    "TRANSFER_IN": "Transfer teslim (eski)",
    "RETURN_OUT": "Transfer küçük → ana",
    "RETURN_IN": "İade teslim (eski)",
    "RETURN_USE": "Kullanımdan dönüş",
    "ADJUST": "Sayım düzeltme",
    "REVERSE": "Geri alma",
    "AREA_OUT": "Alana verildi",
    "AREA_RETURN": "Alandan iade",
    "BATCH_ASSIGN": "Parti ataması",       # lot code assigned to unlotted stock (quantity unchanged)
    "BATCH_SPLIT": "Parti bölme",          # sub-lot created while part of a lot goes to another location
    "TRANSIT_SPLIT": "Yolda ayrıştırma",   # one-off migration: returns on the old shared path → YOLDA:IADE (return in transit)
}

LOCATION_KINDS = {"NORMAL": "Raf", "GIRIS": "Giriş alanı", "TRANSIT": "Yolda", "KARANTINA": "Karantina",
                  "ALAN": "Ekipman alanı"}
UNITS = ["adet", "metre", "rulo", "kutu", "takım", "kg", "litre", "gram", "paket"]   # bkz. units.py
WARNING_FACTOR = 1.5   # qty <= min * factor → WARNING
MIN_PASSWORD = 8
MAX_FAILED_LOGINS = 5
LOCK_MINUTES = 5
