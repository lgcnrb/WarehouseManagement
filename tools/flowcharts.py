# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Flowcharts for the documentation (docs/flow/*.svg): how the app is used, with the optional paths.

    python tools/flowcharts.py
Each chart is a small grid: nodes at (column, row), arrows between them. Shapes: start / end (pill), step (box),
decision (diamond), screen (box with the menu path in grey). Self-contained SVG, readable on light and dark pages."""
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "flow"

CW, RH = 280, 124                 # grid cell width / height
NW, NH = 200, 68                  # node box size
DW = 0.52                         # decision diamond half-width (× NW)
PAD = 26
FONT = "Segoe UI, Arial, sans-serif"
C = dict(bg="#FFFFFF", border="#D9DEE7", text="#1A1F2C", muted="#5B6475", line="#7A8496",
         start="#0F6CBD", start_t="#FFFFFF", step="#EEF4FB", step_b="#0F6CBD", dec="#FFF4E0", dec_b="#C27C0E",
         end="#E7F6EC", end_b="#1B7F3B", warn="#FDECEC", warn_b="#C42B1C", yes="#1B7F3B", no="#C42B1C")


def _center(n):
    return PAD + n["c"] * CW + CW / 2, PAD + 34 + n["r"] * RH + RH / 2


def _wrap(text: str, width: int) -> list[str]:
    out, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > width and cur:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return out + ([cur] if cur else [])


def _text(x, y, text, size=13, color=C["text"], weight=400, width=26):
    lines = []
    for part in text.split("\n"):
        lines += _wrap(part, width)
    y0 = y - (len(lines) - 1) * (size + 3) / 2
    return "".join(f'<text x="{x:.0f}" y="{y0 + i * (size + 3):.0f}" font-size="{size}" fill="{color}" '
                   f'font-weight="{weight}" text-anchor="middle" dominant-baseline="middle">{escape(t)}</text>'
                   for i, t in enumerate(lines))


def _node(n):
    x, y = _center(n)
    k, label = n["k"], n["t"]
    if k == "dec":
        w, h = NW * DW, NH * 0.8
        pts = f"{x},{y - h} {x + w},{y} {x},{y + h} {x - w},{y}"
        return (f'<polygon points="{pts}" fill="{C["dec"]}" stroke="{C["dec_b"]}" stroke-width="1.6"/>'
                + _text(x, y, label, 12, weight=600, width=18))
    fill, stroke, color, rx = {"start": (C["start"], C["start"], C["start_t"], NH / 2),
                               "end": (C["end"], C["end_b"], C["text"], NH / 2),
                               "warn": (C["warn"], C["warn_b"], C["text"], 10)}.get(k, (C["step"], C["step_b"], C["text"], 10))
    sub = n.get("s", "")
    body = (_text(x, y - (9 if sub else 0), label, 13, color, 600 if k in ("start", "end") else 500, 24)
            + (_text(x, y + 19, sub, 10.5, C["muted"] if k != "start" else "#DCE9F7", 400, 32) if sub else ""))
    return (f'<rect x="{x - NW / 2}" y="{y - NH / 2}" width="{NW}" height="{NH}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.6"/>' + body)


def _port(n, side):
    x, y = _center(n)
    hw = NW * DW if n["k"] == "dec" else NW / 2
    hh = NH * 0.8 if n["k"] == "dec" else NH / 2
    return {"b": (x, y + hh), "t": (x, y - hh), "l": (x - hw, y), "r": (x + hw, y)}[side]


def _edge(a, b, label="", tone=""):
    ax, ay = _center(a)
    bx, by = _center(b)
    if a["c"] == b["c"]:                                  # straight down / up
        p1, p2 = (_port(a, "b"), _port(b, "t")) if by > ay else (_port(a, "t"), _port(b, "b"))
        pts = [p1, p2]
    elif a["r"] == b["r"]:                                # straight sideways
        pts = [_port(a, "r"), _port(b, "l")] if bx > ax else [_port(a, "l"), _port(b, "r")]
    elif by > ay and a["k"] == "dec":                     # decision: out of the side, then down into the target
        p1 = _port(a, "r" if bx > ax else "l")
        p2 = _port(b, "t")
        pts = [p1, (p2[0], p1[1]), p2]
    else:                                                 # down (or up) to the gap between rows, across, into the target
        down = by > ay
        p1, p2 = _port(a, "b" if down else "t"), _port(b, "t" if down else "b")
        mid = (p1[1] + p2[1]) / 2 if abs(b["r"] - a["r"]) == 1 else p2[1] + (-RH / 4 if down else RH / 4)
        pts = [p1, (p1[0], mid), (p2[0], mid), p2]
    color = {"yes": C["yes"], "no": C["no"]}.get(tone, C["line"])
    path = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    (x1, y1), (x2, y2) = pts[-2], pts[-1]                 # arrow head drawn as a triangle (SVG markers are not
    dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)  # supported by every renderer, e.g. Qt)
    bx_, by_ = x2 - dx * 10, y2 - dy * 10
    head = f"{x2},{y2} {bx_ - dy * 5},{by_ + dx * 5} {bx_ + dy * 5},{by_ - dx * 5}"
    out = (f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="1.8"/>'
           f'<polygon points="{head}" fill="{color}"/>')
    if label:
        (x1, y1), (x2, y2) = pts[0], pts[1]
        lx, ly = (x1 + x2) / 2, (y1 + y2) / 2
        if x1 == x2:                                      # vertical: label beside the line, not on the arrow head
            lx, ly = x1 + 6 + len(label) * 3.6, y1 + 14
        out += (f'<rect x="{lx - 4 - len(label) * 3.4:.0f}" y="{ly - 10:.0f}" width="{8 + len(label) * 6.8:.0f}" '
                f'height="18" rx="4" fill="{C["bg"]}"/>' + _text(lx, ly, label, 11.5, color, 700, 40))
    return out


def chart(title: str, nodes: dict, edges: list) -> str:
    cols = max(n["c"] for n in nodes.values()) + 1
    rows = max(n["r"] for n in nodes.values()) + 1
    w, h = PAD * 2 + cols * CW, PAD * 2 + 34 + rows * RH
    body = "".join(_edge(nodes[a], nodes[b], *rest) for a, b, *rest in edges)
    body += "".join(_node(n) for n in nodes.values())
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="{FONT}">'
            f'<rect width="{w}" height="{h}" rx="14" fill="{C["bg"]}" stroke="{C["border"]}"/>'
            f'<text x="{PAD}" y="{PAD + 10}" font-size="16" font-weight="700" fill="{C["text"]}">{escape(title)}</text>'
            f'{body}</svg>')


def N(c, r, t, k="step", s=""):
    return {"c": c, "r": r, "t": t, "k": k, "s": s}


CHARTS = {
    "01_overview": ("Genel akış: kurulumdan rapora", {
        "a": N(0, 0, "Kurulum", "start", "firma adı, veritabanı"),
        "b": N(0, 1, "Etkinleştirme", s="cihaz kodu → satıcı → kod"),
        "c": N(0, 2, "Tanımlar", s="adres, kategori, ürün, makine"),
        "d": N(1, 2, "1 Mal geldi", s="giriş alanı → etiket"),
        "e": N(1, 1, "2 Rafa koy", s="parti → tanımlı raf"),
        "f": N(1, 0, "3 Küçük depoya gönder", s="ana depo → küçük depo"),
        "g": N(2, 0, "4 Makine", s="ver, kullanıldı, geri getir"),
        "h": N(2, 1, "Sayım", s="aç → say → onayla"),
        "i": N(2, 2, "Raporlar", "end", s="kullanım, eksik, makine"),
    }, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e"), ("e", "f"), ("f", "g"), ("g", "h"), ("h", "i")]),

    "02_receive": ("Mal geldi ve rafa koy", {
        "a": N(1, 0, "Paket geldi", "start"),
        "b": N(1, 1, "Ürün sistemde var mı?", "dec"),
        "c": N(0, 1, "Yeni ürün", s="Mal geldi → Yeni ürün (mühendis)"),
        "d": N(1, 2, "Ürünün rafı var mı?", "dec"),
        "e": N(2, 2, "Raf seç", s="boş raf önerilir, değiştirilebilir"),
        "f": N(1, 3, "Miktar, paket sayısı, SKT", s="İşlemi kaydet"),
        "g": N(1, 4, "Etiketi bas, pakete yapıştır", s="her paket = 1 parti kodu"),
        "h": N(1, 5, "Rafa koy", s="parti etiketini okut"),
        "i": N(2, 5, "Paket tanımlı rafta", "end", s="başka raf seçilemez"),
    }, [("a", "b"), ("b", "c", "Hayır", "no"), ("c", "d"), ("b", "d", "Evet", "yes"), ("d", "e", "Hayır", "no"),
        ("e", "f"), ("d", "f", "Evet", "yes"), ("f", "g"), ("g", "h"), ("h", "i")]),

    "03_usage": ("Kullanım: parçayı makineye vermek", {
        "a": N(1, 0, "Parça lazım", "start", s="makine / hat için"),
        "b": N(1, 1, "Hemen takılıp bitecek mi?", "dec"),
        "c": N(0, 2, "Kullanıldı", s="makine seç (zorunlu), ne için"),
        "d": N(2, 2, "Alana ver", s="küçük depodan alana"),
        "f": N(2, 3, "Kullanıldı (kullanılan)", s="makine seçilir, alandan düşer"),
        "e": N(2, 4, "Artan parça var mı?", "dec"),
        "g": N(1, 5, "Kullanılmayanı geri getir", s="kalan → küçük deponun girişi"),
        "h": N(0, 5, "Rafa koy", s="tanımlı rafına geri"),
        "i": N(0, 3, "Raporlara yazılır", "end", s="makineye göre kullanım"),
        "j": N(2, 5, "İş kapandı", "end", s="alanda bir şey kalmadı"),
    }, [("a", "b"), ("b", "c", "Evet", "yes"), ("b", "d", "Hayır", "no"), ("d", "f"), ("f", "e"),
        ("e", "g", "Evet", "yes"), ("e", "j", "Hayır", "no"), ("g", "h"), ("c", "i")]),
    "04_transfer": ("Küçük depoyu beslemek (makineye yalnız buradan)", {
        "a": N(0, 0, "Küçük depoda azalan", "warn", s="min seviyenin altında"),
        "b": N(0, 1, "Uyarı bandı", s="Küçük depo: … ürün düşük"),
        "c": N(1, 1, "Transfer et", s="İşlemler → 3 Küçük depoya gönder"),
        "d": N(1, 2, "Ürün, miktar, hedef raf", s="ana depodan → küçük depo"),
        "e": N(2, 2, "Tek adımda taşındı", "end", s="iki depo da güncel"),
    }, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")]),

    "05_count": ("Sayım: aç → say → onayla", {
        "a": N(0, 0, "Sayım aç", "start", s="mühendis rafları seçer"),
        "b": N(0, 1, "Say", s="operatör kör sayar (sistem miktarı gizli)"),
        "c": N(1, 1, "Fark var mı?", "dec"),
        "d": N(2, 1, "Sayım kapanır", "end", s="stok değişmez"),
        "e": N(1, 2, "Onay", s="mühendis farkı inceler"),
        "f": N(2, 2, "Onayla ve stoğa işle", "end", s="düzeltme kaydı yazılır"),
        "g": N(0, 2, "Yeniden saydır", "warn", s="raf tekrar sayıma açılır"),
    }, [("a", "b"), ("b", "c"), ("c", "d", "Hayır", "yes"), ("c", "e", "Evet", "no"), ("e", "f", "Doğru"),
        ("e", "g", "Şüpheli"), ("g", "b")]),

    "06_undo": ("Yanlış işlemi düzeltmek", {
        "a": N(1, 0, "Yanlış kayıt", "warn"),
        "b": N(1, 1, "Az önce mi yaptınız?", "dec"),
        "c": N(0, 1, "Geri al (bant)", s="kayıttan hemen sonra"),
        "d": N(1, 2, "Hareketler → Seçili işlemi iptal et", s="neden seçilir"),
        "e": N(2, 2, "Sonradan hareket görmüş mü?", "dec"),
        "f": N(2, 3, "Sayım / düzeltme ile", "warn", s="geri alınamaz: rafı sayın"),
        "g": N(1, 3, "Ters kayıt yazılır", "end", s="kayıt silinmez, iz kalır"),
    }, [("a", "b"), ("b", "c", "Evet", "yes"), ("b", "d", "Hayır", "no"), ("d", "e"), ("e", "f", "Evet", "no"),
        ("e", "g", "Hayır", "yes"), ("c", "g")]),

    "07_purchase": ("Kritik stoktan satın almaya", {
        "a": N(0, 0, "Ana depoda kritik", "warn", s="min seviye veya altı"),
        "b": N(0, 1, "Eksik listesi", s="Raporlar → Eksik / sipariş"),
        "c": N(1, 1, "Sipariş ver", s="önerilen miktar, Excel"),
        "d": N(1, 2, "Paket geldi", s="İşlemler → 1 Mal geldi"),
        "e": N(2, 2, "Stok yeterli", "end", s="uyarı kendiliğinden kalkar"),
    }, [("a", "b"), ("b", "c"), ("c", "d"), ("d", "e")]),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (title, nodes, edges) in CHARTS.items():
        (OUT / f"{name}.svg").write_text(chart(title, nodes, edges), encoding="utf-8")
        print("  ", name)


if __name__ == "__main__":
    main()
