# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Zebra ZPL II output: sent straight (RAW) to the label printer, without a driver.

Why: the Windows driver turns the page into an image; size / orientation / scale depend on the driver. With ZPL the QR
code and text are printed by the printer's own fonts and QR generator, dot-accurate — the sharpest and fastest way.
The content is produced from the same lines as the on-screen / PDF label (label_lines).
^CI28 (UTF-8) is used for Turkish characters (Zebra firmware V60.14 / V53.15 and later)."""
from textwrap import wrap

from .label_content import (CARD_KINDS, card_fields, card_layout, code128, label_barcode, label_kind, label_lines,
                            qr_matrix, simple_layout)
from .label_templates import LabelTemplate


def _clean(text: str) -> str:
    return str(text).replace("^", " ").replace("~", "-")


def label_zpl(t: LabelTemplate, d: dict, copies: int = 1) -> str:
    dpm = t.dpi / 25.4                                      # nokta / mm
    W, H = round(t.w_mm * dpm), round(t.h_mm * dpm)
    pad = round(1.6 * dpm)
    n = len(qr_matrix(d["payload"]))
    out = ["^XA", "^CI28", f"^PW{W}", f"^LL{H}", f"^LH{round(t.offset_x_mm * dpm)},{round(t.offset_y_mm * dpm)}",
           "^POI" if t.rotate == 180 else "^PON"]
    if label_kind(d) in CARD_KINDS:                            # card layout (same as on screen)
        return "\n".join([*out, *_card(t, d, W, H, dpm, n), f"^PQ{max(1, copies)}", "^XZ"])
    bc = label_barcode(t, d)
    L = simple_layout(t, W, H, dpm, bool(bc))
    pad, bh, TH = round(L["pad"]), round(L["bar"]), round(L["top"])
    mag = max(1, min(10, int(L["qr"] // n)))                 # QR module size (dots)
    q = mag * n
    if t.border or d.get("kind") == "test":
        out.append(f"^FO0,0^GB{W},{H},{max(2, round(0.25 * dpm))}^FS")
    lines = [(_clean(text), max(12, round(pt / 72 * 25.4 * dpm * (1.08 if bold else 1.0))))
             for text, pt, bold, _color in label_lines(t, d)]
    out.append(f"^FO{pad if lines else (W - q) // 2},{max(0, (TH - q) // 2)}^BQN,2,{mag}^FDMA,{_clean(d['payload'])}^FS")
    if bc:                                                   # Code 128, bottom band
        modules = sum(code128(bc)) + 20
        mw = max(1, min(10, int((W - 2 * pad) // modules)))
        bx = max(pad, (W - mw * (modules - 20)) // 2)
        out.append(f"^BY{mw},2,{bh}^FO{bx},{H - pad - bh}^BCN,{bh},N,N,N,A^FD{_clean(bc)}^FS")
    tx = pad + q + pad
    tw, room = W - pad - tx, TH - 2 * pad
    small, used = [], 0.0                                    # lines that do not fit (from the bottom) are skipped
    for txt, h in lines[1:]:
        max_chars = max(4, int(tw / (h * 0.55)))
        if used + h * 1.15 > room * 0.6:
            break
        small.append((txt if len(txt) <= max_chars else txt[:max_chars - 1] + "…", h))
        used += h * 1.15
    if lines:
        text, h = lines[0]
        while True:                                          # the title: up to three lines, smaller until it fits
            rows = wrap(text, max(4, int(tw / (h * 0.6)))) or [text]
            if h <= 14 or (len(rows) <= 3 and len(rows) * h * 1.1 <= room - used):
                break
            h -= 2
        if len(rows) > 3:
            rows = [*rows[:2], rows[2][:-1] + "…"]
        total = len(rows) * h * 1.1
        y = (TH - total - used) / 2
        for r in rows:
            out.append(f"^FO{tx},{round(y)}^A0N,{h},{h}^FB{tw},1,0,L^FD{r}^FS")
            y += h * 1.1
        for txt, sh in small:
            out.append(f"^FO{tx},{round(y)}^A0N,{sh},{sh}^FB{tw},1,0,L^FD{txt}^FS")
            y += sh * 1.15
    out += [f"^PQ{max(1, copies)}", "^XZ"]
    return "\n".join(out)


def _text(box, s: str, k: float = 0.8) -> str:
    """Single line of text in a box: if it does not fit it is first shrunk (to at least 60%), then shortened with '…'."""
    x, y, w, h = box
    txt = _clean(s)
    fh = round(h * k)
    fh = max(10, round(fh * 0.6), min(fh, int(w / (max(1, len(txt)) * 0.56))))
    max_chars = max(3, int(w / (fh * 0.56)))
    if len(txt) > max_chars:
        txt = txt[:max_chars - 1] + "…"
    return f"^FO{round(x)},{round(y + (h - fh) / 2)}^A0N,{fh},{fh}^FB{max(1, round(w))},1,0,L^FD{txt}^FS"


def _card(t: LabelTemplate, d: dict, W: int, H: int, dpm: float, n: int) -> list[str]:
    """ZPL commands for the card label (same as the on-screen drawing via label_content.card_layout)."""
    bc = label_barcode(t, d)
    modules = sum(code128(bc)) + 20 if bc else 0
    F = card_fields(t, d)
    L = card_layout(W, H, dpm, modules, len(F["cols"]), thermal=True)
    lw = max(2, round(L["line"]))
    out = []
    if t.border:
        rnd = max(0, min(8, round(L["radius"] / (min(W, H) / 2) * 8)))
        out.append(f"^FO0,0^GB{W},{H},{lw},B,{rnd}^FS")
    tx, ty, tw, th = L["tab"]                                 # top-left stripe (filled)
    out.append(f"^FO0,0^GB{round(tw)},{round(th)},{round(min(tw, th))}^FS")
    if F["sku"]:
        out.append(_text(L["sku"], F["sku"], 0.82))
    cap = ("STOK KODU" + (f"  ·  {F['company']}" if F["company"] else "")) if F["sku"] else F["company"]
    if cap:
        out.append(_text(L["sku_cap"], cap, 0.78))
    qx, qy, qs = L["qr"]
    mag = max(1, min(10, int(qs // n)))
    out.append(f"^FO{round(qx + qs - mag * n)},{round(qy)}^BQN,2,{mag}^FDMA,{_clean(d['payload'])}^FS")
    if F["name"]:
        out.append(_text(L["name_cap"], "ÜRÜN", 0.78))
        out.append(_text(L["name"], F["name"], 0.82))
    if F["maker"]:
        out.append(_text(L["maker"], F["maker"], 0.78))
    rx, ry, rw, _rh = L["rule"]
    out.append(f"^FO{round(rx)},{round(ry)}^GB{round(rw)},{lw},{lw}^FS")
    for (cx, cy, cw, ch, vh), (lab, val) in zip(L["cols"], F["cols"]):
        out.append(_text((cx, cy, cw, ch), lab, 0.8))
        out.append(_text((cx, cy + ch, cw, vh), val, 0.82))
    if L["bc"]:
        bx, by, _bw, bh, mw = L["bc"]
        out.append(f"^BY{max(1, int(mw))},2,{round(bh)}^FO{round(bx + 10 * mw)},{round(by)}^BCN,{round(bh)},N,N,N,A"
                   f"^FD{_clean(bc)}^FS")
        out.append(_text(L["bc_text"], bc, 0.82))
    if F["date"]:
        x, y, w, h = L["date"]
        fh = max(10, round(h * 0.8))
        out.append(f"^FO{round(x)},{round(y + (h - fh) / 2)}^A0N,{fh},{fh}^FB{round(w)},1,0,R^FD{_clean(F['date'])}^FS")
    return out


def render(t: LabelTemplate, items: list[dict]) -> str:
    return "\n".join(label_zpl(t, d) for d in items) + "\n"
