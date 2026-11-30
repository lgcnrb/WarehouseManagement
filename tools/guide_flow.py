# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Draws the user guide's flow diagrams (where a package goes, step by step) as PNG for both languages.

Usage:
    python tools/guide_flow.py        → docs/guide/tr/00_flow.png, docs/guide/en/00_flow.png
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PRIMARY, INK, MUTED, LINE = (37, 99, 235), (17, 24, 39), (100, 116, 139), (203, 213, 225)
FILLS = [(239, 246, 255), (238, 242, 255), (236, 253, 245), (255, 247, 237), (254, 242, 242)]
EDGES = [(37, 99, 235), (79, 70, 229), (5, 150, 105), (217, 119, 6), (220, 38, 38)]

TEXT = {
    "tr": {
        "title": "Bir paketin yolculuğu",
        "steps": [("1", "Mal geldi", "Giriş alanında", "parti etiketi basılır"),
                  ("2", "Rafa koy", "Ana depo rafında", "etiket okutulur"),
                  ("3", "Küçük depoya gönder", "Küçük depo rafında", "hatta yakın"),
                  ("4", "Alana ver", "Alanda", "henüz kullanılmadı"),
                  ("5", "Kullanıldı", "Stoktan düşer", "makine geçmişine yazılır")],
        "back": "Kullanılmayanı geri getir  →  küçük depo girişi  →  yeniden Rafa koy",
        "shortcut": "İpucu: raftan doğrudan Kullanıldı da olur (alana vermeden).",
        "scan": "Her adımda etiketi okutun: doğru adım kendiliğinden açılır.",
    },
    "en": {
        "title": "A package's journey",
        "steps": [("1", "Goods arrived", "In receiving", "lot label printed"),
                  ("2", "Put on shelf", "On a main-store shelf", "label scanned"),
                  ("3", "Send to line-side", "On a line-side shelf", "close to the line"),
                  ("4", "Give to area", "In the area", "not used yet"),
                  ("5", "Used", "Out of stock", "written to the machine")],
        "back": "Bring back unused  →  line-side receiving  →  Put on shelf again",
        "shortcut": "Tip: Used also works straight from a shelf (without giving to an area).",
        "scan": "Scan the label at every step: the right step opens by itself.",
    },
}


def _font(size: int, bold: bool = False):
    for name in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _center(d, box, text, font, fill):
    x0, y0, x1, _y1 = box
    w = d.textlength(text, font=font)
    d.text((x0 + (x1 - x0 - w) / 2, y0), text, font=font, fill=fill)


def _arrow(d, x0, y, x1, color, width=4):
    d.line((x0, y, x1 - 12, y), fill=color, width=width)
    d.polygon([(x1, y), (x1 - 16, y - 9), (x1 - 16, y + 9)], fill=color)


def flow(lang: str, out: Path):
    tx = TEXT[lang]
    W, H, scale = 1600, 520, 2                        # drawn at 2× for sharp text when the guide scales it down
    im = Image.new("RGB", (W * scale, H * scale), (255, 255, 255))
    d = ImageDraw.Draw(im)
    s = lambda v: int(v * scale)                      # noqa: E731
    d.text((s(48), s(30)), tx["title"], font=_font(s(30), True), fill=INK)
    d.text((s(48), s(74)), tx["scan"], font=_font(s(18)), fill=MUTED)
    n, gap, top, bw, bh = 5, 40, 130, 260, 190
    left = (W - (n * bw + (n - 1) * gap)) / 2
    centers = []
    for i, (num, name, where, note) in enumerate(tx["steps"]):
        x0 = left + i * (bw + gap)
        box = (s(x0), s(top), s(x0 + bw), s(top + bh))
        d.rounded_rectangle(box, radius=s(18), fill=FILLS[i], outline=EDGES[i], width=s(2.5))
        cx, cy = x0 + bw / 2, top + 44
        d.ellipse((s(cx - 22), s(cy - 22), s(cx + 22), s(cy + 22)), fill=EDGES[i])
        _center(d, (s(cx - 22), s(cy - 15), s(cx + 22), 0), num, _font(s(24), True), (255, 255, 255))
        _center(d, (s(x0), s(top + 82), s(x0 + bw), 0), name, _font(s(22), True), INK)
        _center(d, (s(x0), s(top + 120), s(x0 + bw), 0), where, _font(s(18)), EDGES[i])
        _center(d, (s(x0), s(top + 148), s(x0 + bw), 0), note, _font(s(16)), MUTED)
        centers.append(x0 + bw / 2)
        if i:
            _arrow(d, s(x0 - gap + 4), s(top + bh / 2), s(x0 - 4), PRIMARY, s(3))
    # back from the machine to the line-side store; the shortcut from a shelf to Used
    by = top + bh + 70
    x_m, x_k = centers[3], centers[2]
    d.line((s(x_m), s(top + bh + 4), s(x_m), s(by)), fill=EDGES[3], width=s(3))
    d.line((s(x_k), s(by), s(x_m), s(by)), fill=EDGES[3], width=s(3))
    d.line((s(x_k), s(by), s(x_k), s(top + bh + 18)), fill=EDGES[3], width=s(3))
    d.polygon([(s(x_k), s(top + bh + 4)), (s(x_k - 9), s(top + bh + 20)), (s(x_k + 9), s(top + bh + 20))], fill=EDGES[3])
    font = _font(s(17), True)
    tw = d.textlength(tx["back"], font=font)
    d.text((s((x_k + x_m) / 2) - tw / 2, s(by + 12)), tx["back"], font=font, fill=EDGES[3])
    d.text((s(48), s(H - 48)), tx["shortcut"], font=_font(s(16)), fill=MUTED)
    out.parent.mkdir(parents=True, exist_ok=True)
    im = im.resize((W, H), Image.LANCZOS)
    im.save(out, optimize=True)
    return out


def main():
    for lang in TEXT:
        print(flow(lang, ROOT / "docs" / "guide" / lang / "00_flow.png"))


if __name__ == "__main__":
    main()
