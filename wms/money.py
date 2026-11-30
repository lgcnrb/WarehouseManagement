# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Currency of costs / prices (a setting): the symbol shown next to amounts. Amounts are stored as plain numbers in
this currency; changing the setting does not convert them. Costs are only for the cost permission, desktop only."""
CURRENCIES = {"TRY": ("₺", "Türk lirası (₺)"), "USD": ("$", "ABD doları ($)"), "EUR": ("€", "Euro (€)")}
SETTING = "currency"
_code = "TRY"


def code() -> str:
    return _code


def symbol() -> str:
    return CURRENCIES[_code][0]


def load(s) -> str:
    """Reads the setting (at start-up and after it is saved)."""
    global _code
    from .db import get_setting
    c = get_setting(s, SETTING, "TRY")
    _code = c if c in CURRENCIES else "TRY"
    return _code


def save(s, new: str) -> str:
    """Stores the currency (administrator, Settings); amounts are not converted. Returns the previous code."""
    global _code
    from .db import set_setting
    if new not in CURRENCIES:
        raise ValueError(f"Bilinmeyen para birimi: {new}")
    old = _code
    set_setting(s, SETTING, new)
    _code = new
    return old


def fmt(v: float, decimals: int = 2) -> str:
    """₺1.234,50 / $1.234,50 (Turkish digit grouping, as everywhere in the app)."""
    v = 0.0 if abs(v) < 0.5 * 10 ** -decimals else v      # never "-0,00"
    return symbol() + f"{v:,.{decimals}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def short(v: float) -> str:
    """Fits on a dashboard card: ₺1,90 Mn · ₺896 B · ₺750."""
    if v >= 1_000_000:
        return symbol() + f"{v / 1_000_000:.2f}".replace(".", ",") + " Mn"
    if v >= 10_000:
        return symbol() + f"{v / 1000:,.0f}".replace(",", ".") + " B"
    return fmt(v, 0)


def excel_format() -> str:
    """Excel number format of an amount in this currency."""
    s = symbol()
    return f'#,##0.00 "{s}";[Red]-#,##0.00 "{s}"'
