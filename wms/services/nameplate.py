# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Machine nameplate (the label on the machine): a flexible list of properties, because every maker prints other
things. Property names come from a shared list (built-in + added ones, look-alike check); the value depends on the
property: picked from the property's shared list, a number with a fixed unit, or — for identifiers such as the asset
number — written as on the plate. Information only: nothing in the stock flow depends on it."""
import re

from sqlalchemy.orm import Session

from . import picklists

PROP_KIND = "plateprop"                  # pick list of the property names
ID = "#"                                 # unit marker: an identifier, typed exactly as on the plate
# (property, unit): None = value from the property's shared list; "" or a unit = number (+ unit); ID = identifier
PROPS = [("Açıklama", None), ("Gerilim (AC)", None), ("Frekans", None), ("Faz", None), ("Maks. güç tüketimi", "kW"),
         ("Nominal güç", "kW"), ("Akım", "A"), ("Kontrol gerilimi", None), ("Hava basıncı", "bar"),
         ("Hava tüketimi", "l/dk"), ("Ağırlık", "kg"), ("Üretim yılı", ""), ("Demirbaş no", ID),
         ("Koruma sınıfı", None), ("Kısa devre dayanımı", "kA"), ("Sertifika", None)]
CHOICES = {"Gerilim (AC)": ("230 V", "380 V", "400 V", "415 V", "480 V"), "Frekans": ("50 Hz", "60 Hz", "50/60 Hz"),
           "Faz": ("1~", "3~", "3~ + N + PE"), "Kontrol gerilimi": ("24 V DC", "110 V AC", "230 V AC"),
           "Koruma sınıfı": ("IP20", "IP44", "IP54", "IP55", "IP65"), "Sertifika": ("CE", "UL", "CE + UL")}
DEFAULT = ("Açıklama", "Gerilim (AC)", "Frekans", "Maks. güç tüketimi")    # rows of a new machine's form
UNIT = dict(PROPS)
_NUM = re.compile(r"^\s*(\d+(?:[.,]\d+)?)")


def kind(prop: str) -> str:
    return f"plate:{prop}"


def unit_of(prop: str) -> str | None:
    """None = list value (also every property added by users), "" / unit = number, ID = identifier."""
    return UNIT.get(prop)


def list_props(s: Session) -> list[str]:
    """Properties whose value is picked from a list (Lists page)."""
    return [p for p in picklists.values(s, PROP_KIND) if unit_of(p) is None]


def props_meta(s: Session) -> list[dict]:
    """Every property for the forms: name, unit, list values."""
    return [{"name": p, "unit": unit_of(p), "values": picklists.values(s, kind(p)) if unit_of(p) is None else []}
            for p in picklists.values(s, PROP_KIND)]


def fmt_number(v: float, unit: str) -> str:
    txt = f"{v:.3f}".rstrip("0").rstrip(".").replace(".", ",")
    return f"{txt} {unit}" if unit else txt


def clean(s: Session, plate: dict) -> dict:
    """Stored form: property names and list values in the shared lists' spelling, numbers as "80 kW", empty rows
    dropped; order kept. ValueError for a measurement that is not a number."""
    out = {}
    for prop, val in (plate or {}).items():
        val = " ".join(str(val or "").split())
        prop = picklists.canonical(s, PROP_KIND, str(prop or "")) if val else ""
        if not prop:
            continue
        u = unit_of(prop)
        if u == ID:
            out[prop] = val[:80]
        elif u is not None:
            m = _NUM.match(val)
            if not m:
                raise ValueError(f"{prop}: sayı girin (ör. 80)")
            out[prop] = fmt_number(float(m.group(1).replace(",", ".")), u)
        else:
            out[prop] = picklists.canonical(s, kind(prop), val)[:120]
    return out
