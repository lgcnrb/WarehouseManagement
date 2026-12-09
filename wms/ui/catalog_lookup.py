# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# SPDX-License-Identifier: MIT
"""Open a product reference or search in the user's browser."""
import re
from urllib.parse import urlencode

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices


def search_url(brand="", model="", name="", sku="") -> str:
    brand, model, name, sku = ((value or "").strip() for value in (brand, model, name, sku))
    if brand.casefold() in {"ifm", "ifm electronic"} and re.fullmatch(r"[A-Z]{2}[0-9]{4}", model.upper()):
        return "https://www.ifm.com/tr/tr/product/" + model.upper()
    if model:
        query = " ".join(filter(None, (brand, f'"{model}"', "datasheet")))
    elif name and name.casefold() != sku.casefold():
        query = " ".join(filter(None, (brand, name, "teknik özellikler")))
    else:
        return ""
    return "https://www.google.com/search?" + urlencode({"q": query})


def open_search(url, ctx):
    if url and not QDesktopServices.openUrl(QUrl.fromEncoded(url.encode("ascii"))):
        ctx.warn("Varsayılan tarayıcı açılamadı.")
