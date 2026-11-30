# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Units and quantity formatting.

Counted units (piece, box…) are integers; measured units (metre, kg, litre…) may have decimals.
Quantities are stored as float and rounded to QTY_DECIMALS places (so floating-point leftovers such as
0.1 + 0.2 do not accumulate in stock). A unit not in the list, typed by hand, is treated as decimal.
"""
COUNT_UNITS = {"adet", "kutu", "takım", "rulo", "paket", "çift"}
MEASURE_UNITS = {"metre", "kg", "litre", "lt", "gram", "ml", "m²"}
QTY_DECIMALS = 3
EPS = 10 ** -(QTY_DECIMALS + 1)


def is_count_unit(unit: str | None) -> bool:
    return (unit or "adet").strip().lower() in COUNT_UNITS


def decimals_for(unit: str | None) -> int:
    """Number of decimal places for the quantity box in the UI."""
    return 0 if is_count_unit(unit) else QTY_DECIMALS


def norm(q) -> float | int:
    """Rounds; returns an int if whole (consistent display and comparison)."""
    v = round(float(q or 0), QTY_DECIMALS)
    if abs(v - round(v)) < EPS:
        return int(round(v))
    return v


def is_whole(q) -> bool:
    return abs(float(q) - round(float(q))) < EPS


def fmt(q, thousands: bool = True) -> str:
    """Turkish format: 1.250 · 2,5 · 0,125"""
    v = norm(q)
    if isinstance(v, int):
        return f"{v:,}".replace(",", ".") if thousands else str(v)
    s = f"{v:,.{QTY_DECIMALS}f}".rstrip("0").rstrip(".")
    return s.replace(",", "§").replace(".", ",").replace("§", ".") if thousands else s.replace(",", "").replace(".", ",")
