# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Offline extraction and reviewed product suggestions from browser research."""
from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Category, Product
from . import auth, catalog, picklists, spec_presets

GOOGLE_AI_SEARCH_URL = "https://www.google.com/ai"
CHATGPT_SEARCH_URL = "https://chatgpt.com/"

# Common industrial automation, mechanical, electrical, pneumatic, and MRO brands.
KNOWN_BRANDS: tuple[str, ...] = (
    "SKF", "FAG", "NSK", "INA", "NTN", "Timken", "Koyo", "IKO", "THK", "HIWIN",
    "SMC", "Festo", "Aventics", "Camozzi", "Metal Work", "Norgren", "Parker", "AirTac", "Pisco", "CKD",
    "Omron", "Siemens", "Schneider Electric", "Schneider", "ABB", "Eaton", "Finder", "Legrand",
    "Phoenix Contact", "Wago", "Weidmüller", "Mean Well", "Delta", "Mitsubishi", "Yaskawa", "Panasonic",
    "Keyence", "IFM", "Sick", "Balluff", "Pepperl+Fuchs", "Turck", "Autonics", "Banner", "Leuze", "Cognex",
    "Hikvision", "Basler", "TP-Link", "Zebra", "Cisco", "Moxa",
    "Bosch Rexroth", "MISUMI", "igus", "Gates", "Optibelt", "ContiTech", "Megadyne",
    "SEW", "Nord", "Lenze", "Nidec", "Danfoss", "Wika", "Endress+Hauser",
    "Edwards", "Leybold", "Pfeiffer", "Busch", "Swagelok", "Festo", "Wera", "Knipex", "Fluke", "Mitutoyo",
    "CHINT", "LS Electric", "Pilz", "Rittal", "Lapp", "Helukabel", "Harting", "TE Connectivity", "Molex",
)

# ISO deep-groove ball bearing dimensions: code -> (inner_mm, outer_mm, width_mm)
_BEARING_DIMS: dict[str, tuple[float, float, float]] = {
    # 6000 series
    "6000": (10, 26, 8), "6001": (12, 28, 8), "6002": (15, 32, 9), "6003": (17, 35, 10),
    "6004": (20, 42, 12), "6005": (25, 47, 12), "6006": (30, 55, 13), "6007": (35, 62, 14),
    "6008": (40, 68, 15), "6009": (45, 75, 16), "6010": (50, 80, 16), "6011": (55, 90, 18),
    "6012": (60, 95, 18), "6013": (65, 100, 18), "6014": (70, 110, 20), "6015": (75, 115, 20),
    # 6200 series
    "6200": (10, 30, 9), "6201": (12, 32, 10), "6202": (15, 35, 11), "6203": (17, 40, 12),
    "6204": (20, 47, 14), "6205": (25, 52, 15), "6206": (30, 62, 16), "6207": (35, 72, 17),
    "6208": (40, 80, 18), "6209": (45, 85, 19), "6210": (50, 90, 20), "6211": (55, 100, 21),
    "6212": (60, 110, 22), "6213": (65, 120, 23), "6214": (70, 125, 24), "6215": (75, 130, 25),
    # 6300 series
    "6300": (10, 35, 11), "6301": (12, 37, 12), "6302": (15, 42, 13), "6303": (17, 47, 14),
    "6304": (20, 52, 15), "6305": (25, 62, 17), "6306": (30, 72, 19), "6307": (35, 80, 21),
    "6308": (40, 90, 23), "6309": (45, 100, 25), "6310": (50, 110, 27), "6311": (55, 120, 29),
    "6312": (60, 130, 31),
    # 6800 / 6900 thin section & miniature
    "608": (8, 22, 7), "625": (5, 16, 5), "626": (6, 19, 6), "627": (7, 22, 7), "629": (9, 26, 8),
    "6800": (10, 19, 5), "6801": (12, 21, 5), "6802": (15, 24, 5), "6803": (17, 26, 5),
    "6804": (20, 32, 7), "6805": (25, 37, 7), "6806": (30, 42, 7), "6808": (40, 52, 7),
    "6900": (10, 22, 6), "6901": (12, 24, 6), "6902": (15, 28, 7), "6903": (17, 30, 7),
    "6904": (20, 37, 9), "6905": (25, 42, 9), "6906": (30, 47, 9), "6908": (40, 62, 12),
    # Linear ball bearings
    "LM6UU": (6, 12, 19), "LM8UU": (8, 15, 24), "LM10UU": (10, 19, 29), "LM12UU": (12, 21, 30),
    "LM16UU": (16, 28, 37), "LM20UU": (20, 32, 42), "LM25UU": (25, 40, 59), "LM30UU": (30, 45, 64),
}

_PITCH_MM = {
    "MXL": 2.032, "XL": 5.08, "L": 9.525, "H": 12.7,
    "2M": 2.0, "3M": 3.0, "5M": 5.0, "8M": 8.0, "14M": 14.0,
    "T2.5": 2.5, "T5": 5.0, "T10": 10.0, "AT5": 5.0, "AT10": 10.0,
    "S3M": 3.0, "S5M": 5.0, "S8M": 8.0, "2GT": 2.0, "3GT": 3.0, "5GT": 5.0,
}

# Canonical spec keys -> synonyms used across categories (normalized via picklists.key)
_SPEC_SYNONYMS: dict[str, tuple[str, ...]] = {
    "ic cap": ("ic cap", "ic capi", "mil capi", "boru ic capi", "id", "inner diameter"),
    "dis cap": ("dis cap", "dis capi", "govde capi", "od", "outer diameter"),
    "genislik": ("genislik", "bant genisligi", "kayis genisligi", "width"),
    "uzunluk": ("uzunluk", "boy", "kablo uzunlugu", "length"),
    "kalinlik": ("kalinlik", "thickness"),
    "hatve": ("hatve", "dis adimi", "pitch"),
    "profil": ("profil", "profil / dis tipi", "dis tipi", "profile"),
    "sizdirmazlik": ("sizdirmazlik", "kapak", "seal"),
    "ic bosluk": ("ic bosluk", "bosluk", "clearance"),
    "rulman tipi": ("rulman tipi", "parca turu", "tip"),
    "gerilim": ("gerilim", "besleme gerilimi", "calisma gerilimi", "cikis gerilimi", "bobin gerilimi",
                "giris gerilimi", "anma gerilimi", "voltage"),
    "besleme tipi": ("besleme tipi (ac/dc)", "bobin besleme tipi", "besleme tipi", "ac/dc"),
    "akim": ("akim", "cikis akimi", "anma akimi", "maksimum akim", "current"),
    "guc": ("guc", "anma gucu", "cikis gucu", "power"),
    "frekans": ("frekans", "frequency"),
    "devir": ("devir", "hiz", "rpm"),
    "tork": ("tork", "torque"),
    "koruma sinifi": ("koruma sinifi", "ip sinifi", "ip"),
    "baglanti disi": ("baglanti disi", "dis olcusu", "baglanti", "thread"),
    "calisma basinci": ("calisma basinci", "basinc", "maksimum basinc", "pressure"),
    "valf tipi": ("valf tipi / konum", "valf tipi", "konum"),
    "algilama tipi": ("algilama tipi", "sensor tipi"),
    "algilama mesafesi": ("algilama mesafesi", "menzil"),
    "cikis tipi": ("cikis tipi (pnp/npn, no/nc)", "cikis tipi", "dijital cikis teknolojisi"),
    "kontak tipi": ("kontak tipi", "kontak"),
    "parca turu": ("parca turu", "tur", "tip"),
    "dis olcusu": ("dis olcusu", "dis", "cap"),
    "malzeme": ("malzeme", "govde malzemesi", "material"),
    "dayanim sinifi": ("dayanim sinifi", "kalite", "sinif"),
    "kesit": ("kesit", "kablo kesiti"),
    "port sayisi": ("port sayisi", "port"),
    "soket tipi": ("soket tipi", "konnektor", "baglanti tipi"),
    "standart": ("standart", "norm"),
}


class ProductAIError(Exception):
    """Raised when an AI provider call fails or returns an unusable answer."""


# ---------------------------------------------------------------- helpers
def _clean_text(v: Any) -> str:
    return " ".join(str(v if v is not None else "").split())


def _fmt_num(v: float) -> str:
    return f"{v:g}"


def _detect_brand(text: str) -> str:
    if not text:
        return ""
    low = text.casefold()
    for b in sorted(KNOWN_BRANDS, key=len, reverse=True):
        if re.search(rf"(?<![0-9a-zA-ZçğıöşüÇĞİÖŞÜ]){re.escape(b.casefold())}(?![0-9a-zA-ZçğıöşüÇĞİÖŞÜ])", low):
            return b
    return ""


def _match_category(text: str, categories: list[dict], hint_name: str = "") -> dict | None:
    """Find best category from the user's catalog categories using exact/hint/keyword/Turkish-stem scoring."""
    if not categories:
        return None
    if hint_name:
        hk = picklists.key(hint_name)
        for c in categories:
            if picklists.key(c["name"]) == hk or (c.get("prefix") and picklists.key(c["prefix"]) == hk):
                return c
        matched = [c for c in categories if hk and
                   (hk in picklists.key(c["name"]) or picklists.key(c["name"]) in hk)]
        if len(matched) == 1:
            return matched[0]
    combined = f"{hint_name} {text}".strip()
    if not combined:
        return None
    suggested_id = spec_presets.suggested_category(combined, categories)
    if suggested_id is not None:
        hit = next((c for c in categories if c["id"] == suggested_id), None)
        if hit is not None:
            return hit
    # Secondary token & Turkish 5-char stem overlap (e.g. "elemani" <-> "elemanlari", "rulman" <-> "rulmanlar")
    words = {w for w in re.split(r"[^0-9a-z]+", picklists.key(combined)) if len(w) >= 3}
    stems = {w[:5] for w in words if len(w) >= 5}
    if not words:
        return None
    best, best_score = None, 0
    for c in categories:
        cwords = {w for w in re.split(r"[^0-9a-z]+", picklists.key(c["name"])) if len(w) >= 3}
        cstems = {w[:5] for w in cwords if len(w) >= 5}
        score = 2 * len(words & cwords) + len(stems & cstems)
        if score > best_score:
            best, best_score = c, score
        elif score == best_score:
            best = None
    return best if best_score > 0 else None


_MEASUREMENT = re.compile(r"([+-]?\d{1,20}(?:[.,]\d{1,12})?)\s*([\wµμ°/%²³·.-]*)")
_UNITS = {
    "µm": ("length", "0.001"), "um": ("length", "0.001"), "mm": ("length", "1"),
    "cm": ("length", "10"), "m": ("length", "1000"),
    "mv": ("voltage", "0.001"), "v": ("voltage", "1"), "kv": ("voltage", "1000"),
    "ma": ("current", "0.001"), "a": ("current", "1"),
    "w": ("power", "1"), "kw": ("power", "1000"),
    "hz": ("frequency", "1"), "khz": ("frequency", "1000"),
    "pa": ("pressure", "0.00001"), "kpa": ("pressure", "0.01"), "mpa": ("pressure", "10"),
    "bar": ("pressure", "1"),
}


def _numeric_value(value: str, unit: str, expected: str) -> str:
    match = _MEASUREMENT.fullmatch(value)
    if not match:
        return ""
    number = Decimal(match[1].replace(",", "."))
    stated = (match[2] or unit).lower().replace("μ", "µ")
    expected = expected.lower().replace("μ", "µ")
    if match[2] and unit and stated != unit.lower().replace("μ", "µ"):
        return ""
    if stated and stated != expected:
        src, dst = _UNITS.get(stated), _UNITS.get(expected)
        if not src or not dst or src[0] != dst[0]:
            return ""
        number = number * Decimal(src[1]) / Decimal(dst[1])
    return format(number.normalize(), "f")


def _map_specs_to_category(raw_specs: list[dict[str, str]], category: dict | None,
                           existing_specs: dict[str, str] | None = None) -> tuple[dict[str, str], list[dict[str, str]]]:
    """Map extracted specs into the category's defined fields, returning (mapped_specs, suggested_new_fields)."""
    existing = {picklists.key(k) for k, value in (existing_specs or {}).items() if value not in (None, "")}
    cat_fields = (category or {}).get("fields") or []
    by_key = {picklists.key(f[field]): f for f in cat_fields for field in ("key", "label")}

    # Build reverse synonym lookup for this category's fields
    syn_to_field: dict[str, dict] = {}
    for f in cat_fields:
        fk = picklists.key(f["label"])
        syn_to_field[fk] = f
        for canon, syns in _SPEC_SYNONYMS.items():
            if fk == canon or fk in syns or any(s in fk for s in syns if len(s) >= 4):
                syn_to_field.setdefault(canon, f)
                for s in syns:
                    syn_to_field.setdefault(s, f)

    mapped: dict[str, str] = {}
    new_fields: list[dict[str, str]] = []
    seen_new: set[str] = set()
    conflicted: set[str] = set()

    for item in raw_specs:
        lbl = _clean_text(item.get("label"))
        val = _clean_text(item.get("value"))
        if not lbl or not val or val.casefold() in {"—", "-", "n/a", "bilinmiyor", "unknown"}:
            continue
        lk = picklists.key(lbl)
        ftype = item.get("type") or ("number" if re.fullmatch(r"-?\d+([.,]\d+)?", val) else "text")
        unit = _clean_text(item.get("unit"))

        target = by_key.get(lk) or syn_to_field.get(lk)
        if target is None:
            for canon, syns in _SPEC_SYNONYMS.items():
                if lk in syns or lk == canon:
                    target = syn_to_field.get(canon)
                    if target:
                        break
        if target is not None:
            field_key = target["key"]
            if field_key in conflicted or picklists.key(field_key) in existing or picklists.key(target["label"]) in existing:
                continue
            clean_val = val
            if target.get("type") == "number":
                clean_val = _numeric_value(val, unit, target.get("unit") or "")
                if not clean_val:
                    continue
            elif unit and unit.casefold() not in clean_val.casefold() and target.get("type") != "number":
                clean_val = f"{clean_val} {unit}".strip()
            if field_key in mapped and mapped[field_key].casefold() != clean_val.casefold():
                mapped.pop(field_key)
                conflicted.add(field_key)
            else:
                mapped[field_key] = clean_val
        else:
            if lk and len(lbl) <= 40 and lk not in seen_new and lk not in existing and picklists.key(catalog.slug(lbl)) not in existing:
                seen_new.add(lk)
                clean_val = val
                if ftype == "number":
                    clean_val = _numeric_value(val, unit, unit)
                    if not clean_val:
                        continue
                new_fields.append({"label": lbl, "type": ftype, "unit": unit if ftype == "number" else "",
                                   "value": clean_val})
    return mapped, new_fields


# ---------------------------------------------------------------- Layer 1A: Local industrial analyzer (zero API)
def _extract_industrial_specs(name: str, code: str, desc: str) -> tuple[list[dict[str, str]], str]:
    """Extract technical specs & optional category hint from industrial part codes and Turkish/English descriptions."""
    hay = " ".join(x for x in (name, code, desc) if x).strip()
    low = hay.casefold()
    up = hay.upper()
    specs: list[dict[str, str]] = []
    cat_hint = ""

    def add(label: str, value: str, ftype: str = "text", unit: str = ""):
        if value and not any(picklists.key(s["label"]) == picklists.key(label) for s in specs):
            specs.append({"label": label, "value": str(value).strip(), "type": ftype, "unit": unit})

    # 1) ISO Bearings (6000/6200/6300/6800/6900/608/LM..UU)
    bm = re.search(r"\b(LM\d{1,2}UU|6[02389]\d{2}|608|62[5679])(?:\s*[-/ ]?\s*(2RSH|2RS1?|RS|2Z|ZZ|Z|OPEN))?(?:\s*[-/ ]?\s*(C[2345N]))?\b", up)
    if bm and (bm.group(1).startswith("LM") or any(w in low for w in ("rulman", "bearing", "skf", "fag", "nsk", "ina", "ntn", "koyo", "timken")) or bm.group(2)):
        base = bm.group(1)
        if base in _BEARING_DIMS:
            d_in, d_out, width = _BEARING_DIMS[base]
            add("İç çap", _fmt_num(d_in), "number", "mm")
            add("Dış çap", _fmt_num(d_out), "number", "mm")
            add("Genişlik" if not base.startswith("LM") else "Uzunluk", _fmt_num(width), "number", "mm")
            add("Rulman tipi", "Lineer" if base.startswith("LM") else "Bilyalı", "text")
            seal = bm.group(2) or ""
            if seal:
                add("Sızdırmazlık", {"2Z": "ZZ", "OPEN": "Açık"}.get(seal, seal), "text")
            if bm.group(3):
                add("İç boşluk", bm.group(3), "text")
            cat_hint = cat_hint or ("Lineer" if base.startswith("LM") else "Rulman")

    # 2) Timing belts / conveyor belts (e.g. 30-5M-4650, 5M-30-3250, HTD 5M-500-15, L490-W15)
    tbm = re.search(r"\b(\d{1,3})\s*-\s*(2M|3M|5M|8M|14M|T5|T10|AT5|AT10|XL|L|H|S5M|S8M)\s*-\s*(\d{3,5})\b", up)
    tbm2 = re.search(r"\b(2M|3M|5M|8M|14M|T5|T10|AT5|AT10|XL|L|H|S5M|S8M)\s*[- ]\s*(\d{1,3})\s*[- ]\s*(\d{3,5})\b", up)
    tbm3 = re.search(r"\b(2M|3M|5M|8M|14M|T5|T10|AT5|AT10)\s*[- ]\s*(\d{3,5})\s*[- ]\s*(\d{1,3})\b", up)
    if tbm or tbm2 or tbm3:
        if tbm:
            width_v, prof, length_v = tbm.group(1), tbm.group(2), tbm.group(3)
        elif tbm2:
            prof, width_v, length_v = tbm2.group(1), tbm2.group(2), tbm2.group(3)
        else:
            prof, length_v, width_v = tbm3.group(1), tbm3.group(2), tbm3.group(3)
        add("Profil", prof, "text")
        if prof in _PITCH_MM:
            add("Hatve", _fmt_num(_PITCH_MM[prof]), "number", "mm")
        add("Genişlik", width_v, "number", "mm")
        add("Uzunluk", length_v, "number", "mm")
        if "PU" in up or "POLIURETAN" in picklists.key(hay).upper():
            add("Malzeme", "PU", "text")
        cat_hint = cat_hint or "Senkron Triger Kayış"
    else:
        lw = re.search(r"\bL(\d{2,5})\s*[-xX ]\s*W(\d{1,4})\b", up)
        if lw:
            add("Uzunluk", lw.group(1), "number", "mm")
            add("Genişlik", lw.group(2), "number", "mm")
            if any(w in low for w in ("kayış", "kayis", "bant", "belt")):
                cat_hint = cat_hint or "Konveyör"

    # 3) Fasteners (M6x20, M8x40, DIN 912, somun, pul, dübel)
    fm = re.search(r"\b(M\d{1,2}(?:[.,]\d)?)\s*[xX×]\s*(\d{1,3}(?:[.,]\d)?)\b", hay)
    if fm and not re.search(r"\bsens[oö]r|kablo|konnekt[oö]r|soket", low):
        add("Diş ölçüsü", fm.group(1).upper(), "text")
        add("Uzunluk", fm.group(2).replace(",", "."), "number", "mm")
        if any(w in low for w in ("civata", "cıvata", "vida", "imbus", "allen", "bolt", "screw")):
            add("Parça türü", "Civata", "text")
        cat_hint = cat_hint or "Bağlantı elemanı"
    elif any(w in low for w in ("somun", "pul", "rondela", "dübel", "dubel", "civata", "cıvata", "vida")):
        mm = re.search(r"\b(M\d{1,2})\b", up)
        if mm:
            add("Diş ölçüsü", mm.group(1), "text")
        for kw, ptype in (("somun", "Somun"), ("rondela", "Pul"), ("pul", "Pul"), ("dübel", "Dübel"),
                          ("dubel", "Dübel"), ("civata", "Civata"), ("cıvata", "Civata"), ("vida", "Vida")):
            if kw in low:
                add("Parça türü", ptype, "text")
                break
        cat_hint = cat_hint or "Bağlantı elemanı"
    din = re.search(r"\b((?:DIN|ISO)\s*\d{3,5})\b", up)
    if din:
        add("Standart", re.sub(r"\s+", " ", din.group(1)), "text")
    grade = re.search(r"\b(8\.8|10\.9|12\.9|A2-70|A4-70|A4-80|304|316)\b", up)
    if grade and cat_hint == "Bağlantı elemanı":
        if grade.group(1) in ("304", "316", "A2-70", "A4-70", "A4-80"):
            add("Malzeme", f"Paslanmaz {grade.group(1)}", "text")
        else:
            add("Dayanım sınıfı", grade.group(1), "text")

    # 4) Pneumatic fittings / valves / pressure (D12-D8, G1/4, 10 bar, 5/2)
    red = re.search(r"\bD(\d{1,2})\s*-\s*D(\d{1,2})\b", up)
    if red and any(w in low for w in ("rekor", "düşürücü", "dönüştürücü", "pnömatik", "pnomatik", "hortum")):
        add("Giriş çapı", red.group(1), "number", "mm")
        add("Çıkış çapı", red.group(2), "number", "mm")
        cat_hint = cat_hint or "Pnömatik Rekor"
    thr = re.search(r"\b((?:G|R|Rp|NPT|PT)\s*\d/\d)\b", hay, re.I)
    if thr:
        add("Bağlantı dişi", re.sub(r"\s+", "", thr.group(1).upper()), "text")
    bar = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(bar|kpa|mpa)\b", low)
    if bar:
        add("Çalışma basıncı", bar.group(1).replace(",", "."), "number",
            "bar" if bar.group(2) == "bar" else "kPa" if bar.group(2) == "kpa" else "MPa")
    valve = re.search(r"\b(5/3|5/2|3/2|2/2)\b", hay)
    if valve and any(w in low for w in ("valf", "valve", "pnömatik", "solenoid")):
        add("Valf tipi / konum", valve.group(1), "text")
        cat_hint = cat_hint or "Valf"

    # 5) Electrical / Power / Motor / Sensor / Network
    vm = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(?:v|volt)\s*(ac/dc|dc|ac)?\b", low)
    if vm:
        add("Gerilim", vm.group(1).replace(",", "."), "number", "V")
        if vm.group(2):
            add("Besleme tipi (AC/DC)", vm.group(2).upper(), "text")
    elif re.search(r"\b(24|12|48|110|220|230|240|380|400)\s*(vdc|vac)\b", low):
        vm2 = re.search(r"\b(24|12|48|110|220|230|240|380|400)\s*(vdc|vac)\b", low)
        add("Gerilim", vm2.group(1), "number", "V")
        add("Besleme tipi (AC/DC)", "DC" if vm2.group(2) == "vdc" else "AC", "text")
    elif re.search(r"\bdc\s*(\d{1,3})\s*v\b", low):
        vm3 = re.search(r"\bdc\s*(\d{1,3})\s*v\b", low)
        add("Gerilim", vm3.group(1), "number", "V")
        add("Besleme tipi (AC/DC)", "DC", "text")

    am = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(ma|a)\b", low)
    if am and not re.search(r"\b\d+\s*a\s*(?:kalite|sınıf)", low):
        if am.group(2) == "ma" or float(am.group(1).replace(",", ".")) >= 0.5:
            add("Akım", am.group(1).replace(",", "."), "number", "mA" if am.group(2) == "ma" else "A")

    pm = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(kw|w|va)\b", low)
    if pm:
        unit_p = {"kw": "kW", "w": "W", "va": "VA"}[pm.group(2)]
        add("Güç", pm.group(1).replace(",", "."), "number", unit_p)

    rpm = re.search(r"\b(\d{2,5})\s*rpm\b", low)
    if rpm:
        add("Devir", rpm.group(1), "number", "rpm")

    hz = re.search(r"\b(50/60|50|60)\s*hz\b", low)
    if hz:
        add("Frekans", hz.group(1) + " Hz", "text")

    ipm = re.search(r"\b(IP\d{2}[A-Z]?)\b", up)
    if ipm:
        add("Koruma sınıfı", ipm.group(1), "text")

    # Sensor outputs & types
    if re.search(r"\b(pnp|npn)\b", low):
        pol = "PNP" if re.search(r"\bpnp\b", low) else "NPN"
        cont = "NO" if re.search(r"\bno\b", low) else ("NC" if re.search(r"\bnc\b", low) else "")
        add("Çıkış tipi (PNP/NPN, NO/NC)", f"{pol} {cont}".strip(), "text")
    elif re.search(r"\b4[-–]20\s*ma\b", low):
        add("Çıkış tipi (PNP/NPN, NO/NC)", "4–20 mA", "text")
    elif re.search(r"\b0[-–]10\s*v\b", low):
        add("Çıkış tipi (PNP/NPN, NO/NC)", "0–10 V", "text")

    for kw, stype in (("endüktif", "Endüktif"), ("indüktif", "Endüktif"), ("inductive", "Endüktif"),
                      ("kapasitif", "Kapasitif"), ("capacitive", "Kapasitif"),
                      ("fotoelektrik", "Fotoelektrik"), ("optik", "Fotoelektrik"), ("lazer", "Fotoelektrik"),
                      ("ultrasonik", "Ultrasonik"), ("manyetik", "Manyetik")):
        if kw in low:
            add("Algılama tipi", stype, "text")
            break

    # Cable cross section & length & connectors
    cs = re.search(r"\b(\d+)\s*[xX×]\s*(\d+(?:[.,]\d+)?)\s*mm[²2]\b", low)
    if cs:
        add("Kesit", f"{cs.group(1)}×{cs.group(2).replace(',', '.')} mm²", "text")
    sock = re.search(r"\b(M8|M12|M18|M30|RJ45|USB|RS485|RS232|DIN\s*43650)\b", up)
    if sock and any(w in low for w in ("sensör", "sensor", "kablo", "konnektör", "soket", "valf", "switch", "ethernet")):
        add("Soket tipi", sock.group(1), "text")
    ports = re.search(r"\b(\d{1,2})\s*port", low)
    if ports:
        add("Port sayısı", ports.group(1), "number", "adet")
        cat_hint = cat_hint or "BT ve ağ"

    # SSR / Contactor / Power supply hints
    if "ssr" in low or "katı hal" in low or "solid state" in low:
        cat_hint = cat_hint or "Katı Hal Röle"
    elif "güç kaynağı" in low or "smps" in low or "power supply" in low:
        cat_hint = cat_hint or "Güç Kayna"
    elif "kontaktör" in low or "kontaktor" in low:
        cat_hint = cat_hint or "Kontaktör"

    return specs, cat_hint


def _clean_product_name(name: str, brand: str, code: str) -> str:
    cleaned = _clean_text(name)
    if not cleaned and (brand or code):
        cleaned = _clean_text(f"{brand} {code}")
    return cleaned


def _field_schema(category: dict | None, keys) -> dict:
    return {f["key"]: {"type": f["type"], "unit": f.get("unit") or ""}
            for f in (category or {}).get("fields", []) if f["key"] in keys}


def analyze_local(product_input: dict[str, Any], categories: list[dict]) -> dict[str, Any]:
    """Instant, offline, zero-API analyzer for any product."""
    name = _clean_text(product_input.get("name"))
    brand = _clean_text(product_input.get("brand"))
    code = _clean_text(product_input.get("code"))
    desc = _clean_text(product_input.get("description"))
    cur_cat_id = product_input.get("category_id")
    cur_specs = dict(product_input.get("specs") or {})

    detected_brand = brand or _detect_brand(f"{name} {code} {desc}")
    raw_specs, cat_hint = _extract_industrial_specs(name, code, desc)
    cur_cat = next((c for c in categories if c["id"] == cur_cat_id), None)
    matched_cat = cur_cat or _match_category(f"{name} {code} {desc}", categories, hint_name=cat_hint)
    mapped_specs, new_fields = _map_specs_to_category(raw_specs, matched_cat, cur_specs)

    labels = {f["key"]: f["label"] for f in (matched_cat or {}).get("fields", [])}
    summary_bits = [f"{labels[k]}: {v}" for k, v in list(mapped_specs.items())[:5]]
    suggested_desc = desc
    if not desc and summary_bits:
        suggested_desc = " · ".join(summary_bits)

    return {
        "source": "local",
        "name": _clean_product_name(name, detected_brand, code),
        "brand": detected_brand,
        "code": code,
        "category_id": matched_cat["id"] if matched_cat else cur_cat_id,
        "category_name": matched_cat["name"] if matched_cat else "",
        "unit": _clean_text(product_input.get("unit")) or "adet",
        "description": suggested_desc,
        "specs": mapped_specs,
        "field_schema": _field_schema(matched_cat, mapped_specs),
        "new_category_fields": new_fields,
        "sources": [],
        "notes": ("Yerel endüstriyel analiz (API anahtarsız): "
                  + (f"{len(mapped_specs)} teknik özellik eşleştirildi" if mapped_specs else "eşleşen teknik alan bulunamadı")
                  + (f", {len(new_fields)} yeni kategori özelliği önerildi" if new_fields else "")),
    }


# ---------------------------------------------------------------- Browser research prompt and paste parser
def build_ai_prompt(product_input: dict[str, Any], categories: list[dict]) -> str:
    """Prepare a catalog research request for browser search tools."""
    name = _clean_text(product_input.get("name"))[:200]
    brand = _clean_text(product_input.get("brand"))[:100]
    code = _clean_text(product_input.get("code"))[:100]
    cur_cat_id = product_input.get("category_id")
    cur_cat = next((c for c in categories if c["id"] == cur_cat_id), None)

    cat_names = [c["name"] for c in categories[:80]] if not cur_cat else []
    field_lines = []
    if cur_cat and cur_cat.get("fields"):
        for f in cur_cat["fields"]:
            if (product_input.get("specs") or {}).get(f["key"]) not in (None, ""):
                continue
            u = f" ({f['unit']})" if f.get("unit") else ""
            field_lines.append(f"- {f['label']} [{f.get('type', 'text')}]{u}")

    parts = [
        "Web’de arama yap. Aşağıdaki endüstriyel yedek parçayı resmi üretici kataloğu, teknik veri sayfası veya ölçü çiziminde araştır. Yalnız geçerli JSON döndür.",
        "Marka ve modelin tüm son ekleriyle tam eşleşmesini doğrula. Seri adı veya benzer model yeterli değil.",
        "Her teknik değer için kaynakta yazan birimi ve varsa çalışma koşulunu koru. Gövde, kaplama ve temas yüzeyi malzemesini ayrı belirt.",
        "Tam eşleşme veya üretici belgesi bulunamazsa özellikleri boş bırak; notes alanına etiketten hangi bilginin okunması gerektiğini yaz.",
        f"Ürün adı: {name or '—'}",
        f"Marka: {brand or '—'}",
        f"Model / Üretici kodu: {code or '—'}",
    ]
    if cur_cat:
        parts.append(f"Mevcut kategori: {cur_cat['name']}")
    if field_lines:
        parts.append("Öncelikli doldurulacak teknik özellik alanları:\n" + "\n".join(field_lines))
    else:
        parts.append("Yalnız bu parçayla ilgili doğrulanabilir özellikleri araştır: malzeme, montaj ölçüleri, bağlantı, nominal değerler ve çalışma sınırları.")
    if cat_names:
        parts.append("Katalog kategorileri (en uygun olanı seç): " + " | ".join(cat_names))
    parts.append(
        'JSON biçimi (bilmediğin alanı boş bırak, uydurma):\n'
        '{\n'
        '  "name": "Temiz Türkçe ürün adı",\n'
        '  "brand": "Marka",\n'
        '  "code": "Üretici model kodu",\n'
        '  "category": "Katalog kategorilerinden en uygun ad",\n'
        '  "unit": "adet|m|kg|L|set",\n'
        '  "description": "Kısa teknik özet (max 180 karakter)",\n'
        '  "specs": {"Özellik adı": "Değer"},\n'
        '  "new_category_fields": [{"label": "Yeni özellik", "type": "number|text", "unit": "mm|V|A|...", "value": "Değer"}],\n'
        '  "sources": [{"title": "Üretici belgesi", "url": "https://...", "page": "Sayfa veya tablo adı"}],\n'
        '  "notes": "Belirsiz kalan alanlar ve nasıl doğrulanacağı"\n'
        '}'
    )
    return "\n".join(parts)


def _extract_json_block(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S | re.I)
    candidates = [fenced.group(1)] if fenced else []
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        candidates.append(text[start:end + 1])
    for cand in candidates:
        try:
            obj = json.loads(cand)
            if isinstance(obj, dict):
                return obj
        except ValueError:
            continue
    return None


def parse_ai_response(raw_text: str, product_input: dict[str, Any], categories: list[dict],
                      source_label: str = "paste") -> dict[str, Any]:
    """Parse a browser research response or a technical data table into structured suggestions."""
    text = (raw_text or "").strip()
    if not text:
        raise ProductAIError("Ayrıştırılacak metin boş")
    if len(text) > 60_000:
        raise ProductAIError("Yalnızca ilgili teknik tabloyu veya JSON yanıtını yapıştırın")

    cur_specs = dict(product_input.get("specs") or {})
    cur_cat_id = product_input.get("category_id")
    obj = _extract_json_block(text)
    raw_specs: list[dict[str, str]] = []
    sources = []
    notes = ""

    if obj is not None:
        notes = _clean_text(obj.get("notes"))[:500]
        if isinstance(obj.get("sources"), list):
            for item in obj["sources"][:8]:
                if not isinstance(item, dict):
                    continue
                url = _clean_text(item.get("url"))
                try:
                    valid_url = url.startswith("https://") and urlsplit(url).hostname
                except ValueError:
                    continue
                if valid_url:
                    title = " · ".join(filter(None, (_clean_text(item.get("title")), _clean_text(item.get("page")))))
                    sources.append({"title": title[:150] or url, "url": url})
        name = _clean_text(obj.get("name")) or _clean_text(product_input.get("name"))
        brand = _clean_text(obj.get("brand")) or _clean_text(product_input.get("brand"))
        code = _clean_text(obj.get("code") or obj.get("model")) or _clean_text(product_input.get("code"))
        cat_hint = _clean_text(obj.get("category"))
        unit = _clean_text(obj.get("unit")) or _clean_text(product_input.get("unit")) or "adet"
        desc = _clean_text(obj.get("description")) or _clean_text(product_input.get("description"))
        specs_obj = obj.get("specs")
        if isinstance(specs_obj, dict):
            for k, v in specs_obj.items():
                if isinstance(v, (str, int, float)) and not isinstance(v, bool) and v not in ("", "—", "-"):
                    raw_specs.append({"label": str(k), "value": str(v), "type": "text", "unit": ""})
        extra = obj.get("new_category_fields")
        if isinstance(extra, list):
            for it in extra:
                if isinstance(it, dict) and it.get("label") and isinstance(it.get("value"), (str, int, float)) and (
                        not isinstance(it["value"], bool) and it["value"] not in ("", "—")):
                    raw_specs.append({
                        "label": str(it["label"]),
                        "value": str(it["value"]),
                        "type": "number" if str(it.get("type", "")).lower() in ("number", "sayı", "sayi") else "text",
                        "unit": str(it.get("unit") or ""),
                    })
    else:
        # Plain text / bullet list / datasheet table parsing
        name = _clean_text(product_input.get("name"))
        brand = _clean_text(product_input.get("brand"))
        code = _clean_text(product_input.get("code"))
        cat_hint = ""
        unit = _clean_text(product_input.get("unit")) or "adet"
        desc = _clean_text(product_input.get("description"))
        for line in text.splitlines():
            ln = re.sub(r"^[\s•\-*·▪►]+", "", line).strip()
            if not ln:
                continue
            if "|" in ln:
                parts = [value.strip() for value in ln.strip("|").split("|", maxsplit=2)][:2]
            else:
                parts = re.split(r"\s*[:\t]\s*", ln, maxsplit=1)
            if len(parts) != 2:
                continue
            k, v = _clean_text(parts[0]).strip("*_`"), _clean_text(parts[1]).strip("*_`")
            if not k or not v or len(k) > 48:
                continue
            kk = picklists.key(k)
            if not kk or kk in {"alan", "ozellik", "field", "parameter", "property", "specification"}:
                continue
            if kk in ("urun adi", "ad", "isim", "name", "product name"):
                name = v
            elif kk in ("marka", "brand", "uretici", "manufacturer"):
                brand = v
            elif kk in ("model", "kod", "uretici kodu", "parca kodu", "part number", "code"):
                code = v
            elif kk in ("kategori", "category"):
                cat_hint = v
            elif kk in ("birim", "unit"):
                unit = v
            elif kk in ("aciklama", "ozet", "description", "summary"):
                desc = v
            else:
                num_m = re.fullmatch(r"(-?\d+(?:[.,]\d+)?)\s*([a-zA-Zµ°²/%]+)?", v)
                if num_m:
                    raw_specs.append({"label": k, "value": num_m.group(1).replace(",", "."),
                                      "type": "number", "unit": num_m.group(2) or ""})
                else:
                    raw_specs.append({"label": k, "value": v, "type": "text", "unit": ""})
    current_code = _clean_text(product_input.get("code"))
    current_brand = _clean_text(product_input.get("brand"))
    if current_code and code and catalog.norm_code(current_code) != catalog.norm_code(code):
        raise ProductAIError("Yanıttaki üretici kodu ürünle eşleşmiyor")
    if current_brand and brand and picklists.key(current_brand) != picklists.key(brand):
        raise ProductAIError("Yanıttaki marka ürünle eşleşmiyor")
    cur_cat = next((c for c in categories if c["id"] == cur_cat_id), None)
    matched_cat = cur_cat or _match_category(f"{name} {code}", categories, hint_name=cat_hint)
    mapped_specs, new_fields = _map_specs_to_category(raw_specs, matched_cat, cur_specs)
    return {
        "source": source_label,
        "name": name,
        "brand": brand,
        "code": code,
        "category_id": matched_cat["id"] if matched_cat else cur_cat_id,
        "category_name": matched_cat["name"] if matched_cat else "",
        "unit": unit,
        "description": desc[:240],
        "specs": mapped_specs,
        "field_schema": _field_schema(matched_cat, mapped_specs),
        "new_category_fields": new_fields,
        "sources": sources,
        "notes": (f"{len(mapped_specs)} teknik özellik ayrıştırıldı"
                  + (f", {len(new_fields)} yeni kategori özelliği önerildi" if new_fields else "")
                  + (f" · {notes}" if notes else "")),
    }


def diff_suggestion(current: dict[str, Any], suggestion: dict[str, Any]) -> dict[str, Any]:
    """Return only meaningful proposed changes compared to current product values."""
    changes: dict[str, Any] = {}
    cur_name = _clean_text(current.get("name"))
    cur_brand = _clean_text(current.get("brand"))
    cur_code = _clean_text(current.get("code"))
    cur_desc = _clean_text(current.get("description"))
    cur_cat = current.get("category_id")
    cur_specs = dict(current.get("specs") or {})

    if suggestion.get("name") and (not cur_name or len(cur_name) < 3):
        changes["name"] = suggestion["name"]
    if suggestion.get("brand") and not cur_brand:
        changes["brand"] = suggestion["brand"]
    if suggestion.get("code") and not cur_code:
        changes["code"] = suggestion["code"]
    if suggestion.get("category_id") and not cur_cat:
        changes["category_id"] = suggestion["category_id"]
        changes["category_name"] = suggestion.get("category_name", "")
    if suggestion.get("description") and not cur_desc:
        changes["description"] = suggestion["description"]

    new_specs = {k: v for k, v in (suggestion.get("specs") or {}).items()
                 if v not in (None, "") and cur_specs.get(k) in (None, "")}
    if new_specs:
        changes["specs"] = new_specs
        schema = suggestion.get("field_schema", {})
        changes["expected_fields"] = {k: schema[k] for k in new_specs if k in schema}
    if suggestion.get("new_category_fields"):
        changes["new_category_fields"] = list(suggestion["new_category_fields"])
    if changes:
        changes["expected_category_id"] = cur_cat
    return changes


def candidates_for_enrichment(s: Session, filter_kind: str = "missing_specs", limit: int = 200,
                              selected_ids: list[int] | None = None) -> list[dict[str, Any]]:
    """List active products that benefit from metadata / spec enrichment."""
    query = select(Product).where(Product.active.is_(True)).order_by(Product.sku, Product.id)
    if selected_ids:
        query = query.where(Product.id.in_(selected_ids))
    prods = s.scalars(query)
    out = []
    for p in prods:
        d = catalog.product_dict(p)
        specs = d.get("specs") or {}
        present = {picklists.key(k) for k, v in specs.items() if v not in (None, "")}
        fields = p.category.fields if p.category else []
        missing = not present or any(not ({picklists.key(f["key"]), picklists.key(f["label"])} & present) for f in fields)
        if filter_kind == "missing_specs" and not missing:
            continue
        if filter_kind == "missing_category" and d.get("category_id"):
            continue
        if filter_kind == "missing_brand" and (d.get("brand") or "").strip():
            continue
        if filter_kind == "missing_desc" and (d.get("description") or "").strip():
            continue
        if filter_kind == "any_missing" and not missing and all(d.get(k) for k in ("category_id", "brand", "description")):
            continue
        out.append(d)
        if len(out) >= limit:
            break
    return out


def register_category_fields(s: Session, category_id: int, proposals: list[dict]) -> int:
    """Register approved definitions through the same validation as the category editor."""
    cat = s.get(Category, category_id)
    if not cat:
        raise ProductAIError("Kategori artık mevcut değil")
    added = 0
    for proposal in proposals:
        title = _clean_text(proposal.get("label"))
        if any(f["key"] == catalog.slug(title) or picklists.key(f["label"]) == picklists.key(title) for f in cat.fields):
            continue
        catalog.add_category_field(s, category_id, title, proposal.get("type") == "number", _clean_text(proposal.get("unit")))
        added += 1
    return added


def apply_enrichment(s: Session, product_id: int, changes: dict[str, Any],
                     add_category_fields: bool = False, username: str = "") -> dict[str, Any]:
    """Apply approved enrichment changes to a product (and optionally add suggested fields to its category)."""
    p = s.get(Product, int(product_id))
    if p is None or not p.active:
        raise ProductAIError("Ürün bulunamadı")

    d = catalog.product_dict(p)
    if "expected_category_id" in changes and changes["expected_category_id"] != p.category_id:
        raise ProductAIError("Ürünün kategorisi değişti. Analizi yeniden çalıştırın")
    target_cat_id = p.category_id or changes.get("category_id")
    if changes.get("category_id") and changes["category_id"] != target_cat_id:
        raise ProductAIError("Ürünün kategorisi değişti. Analizi yeniden çalıştırın")
    cat = s.get(Category, target_cat_id) if target_cat_id else None
    if target_cat_id and not cat:
        raise ProductAIError("Kategori artık mevcut değil")
    expected_fields = changes.get("expected_fields")
    if expected_fields and expected_fields != _field_schema({"fields": cat.fields} if cat else None, expected_fields):
        raise ProductAIError("Kategori alanlarının türü veya birimi değişti. Analizi yeniden çalıştırın")
    added_fields = 0
    specs = dict(d.get("specs") or {})
    raw = [{"label": k, "value": v} for k, v in (changes.get("specs") or {}).items()]
    mapped, _ = _map_specs_to_category(raw, {"fields": cat.fields} if cat else None, specs)
    proposals = changes.get("new_category_fields") or []
    if add_category_fields and cat and proposals:
        added_fields = register_category_fields(s, cat.id, proposals)
        approved, _ = _map_specs_to_category(proposals, {"fields": cat.fields}, {**specs, **mapped})
        mapped.update(approved)
    specs.update(mapped)

    payload = {
        "brand": d["brand"] or _clean_text(changes.get("brand")),
        "code": d["model"] or _clean_text(changes.get("code")),
        "name": d["raw_name"] or _clean_text(changes.get("name")),
        "category_id": target_cat_id,
        "unit": d["unit"],
        "price": d["price"],
        "description": d["description"] or _clean_text(changes.get("description")),
        "supplier": d["supplier"],
        "consumable": d.get("consumable", ""),
        "has_expiry": d["has_expiry"],
        "shelf_life_months": d["shelf_life_months"],
        "specs": specs,
    }
    changed = bool(added_fields or mapped or any(payload[key] != old for key, old in (
        ("name", d["raw_name"]), ("brand", d["brand"]), ("code", d["model"]),
        ("category_id", d["category_id"]), ("description", d["description"]))))
    if not changed:
        return {"id": p.id, "sku": p.sku, "added_fields": 0, "changed": False}
    catalog.save_product(s, p.id, payload, actor=username)
    if username:
        bits = [k for k in ("name", "brand", "code", "category_id", "description", "specs") if k in changes]
        if added_fields:
            bits.append(f"+{added_fields} özellik")
        auth.audit(s, username, "PRODUCT_ENRICH", f"{p.sku}: {', '.join(bits)}")
    return {"id": p.id, "sku": p.sku, "added_fields": added_fields, "changed": True}
