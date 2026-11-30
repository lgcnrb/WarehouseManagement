# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
#!/usr/bin/env python3
"""Turns the illustrated user guide into a single-file HTML.

Usage:
    .\\.venv-build\\Scripts\\python.exe tools\\guide_html.py

- docs/USER_GUIDE.tr.md → docs/USER_GUIDE.tr.html, docs/USER_GUIDE.en.md → docs/USER_GUIDE.en.html
  (--lang tr | en | all; default both). The app's "User guide" opens the one for the UI language.
- Screenshots are embedded into the HTML as base64 (the file is fully self-contained).
- Heading anchors are produced with the same rule as wms.help.heading_slug().
- The theme uses the app's colours; unless chosen, it follows Windows' light / dark setting.

No external package needed; standard library only.
"""
from __future__ import annotations

import argparse
import base64
import html
import re
import struct
import sys
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
DEFAULT_SOURCE = DOCS / "USER_GUIDE.tr.md"
DEFAULT_OUTPUT = DOCS / "USER_GUIDE.tr.html"
CSS_FILES = (ROOT / "tools" / "guide_html.css", ROOT / "tools" / "guide_html_print.css")
JS_FILE = ROOT / "tools" / "guide_html.js"
# language → (Markdown source, HTML output)
GUIDES = {"tr": (DOCS / "USER_GUIDE.tr.md", DOCS / "USER_GUIDE.tr.html"),
          "en": (DOCS / "USER_GUIDE.en.md", DOCS / "USER_GUIDE.en.html")}

# fixed texts on the page (guide language)
TEXTS = {
    "tr": dict(app="Depo Yönetimi", guide="Resimli Kullanım Kılavuzu", figure="Görsel", anchor_aria="Bu bölüme doğrudan bağlantı",
               anchor_title="Bölüm bağlantısı", yes="var", table="Tablo", table_aria="{} tablosu",
               toc_lead="{} bölüm, {} ekran görüntüsü. Bir başlığa tıklayarak doğrudan o bölüme gidebilirsiniz.",
               sections="{} bölüm", shots="{} ekran görüntüsü", images="{} görsel", language="Türkçe",
               nav_aria="Kılavuz bölümleri", toc_title="içindekiler", fallback_group="Bölümler", version="Sürüm",
               credit="Ekran görüntüleri", skip="İçeriğe geç", menu_open="Menüyü aç", to_top="Sayfanın başına dön",
               print_title="Yazdır veya PDF olarak kaydet", print="Yazdır / PDF", theme_dark="Koyu temaya geç",
               theme_title="Temayı değiştir", sidebar_aria="Kılavuz içindekiler", search="Bölüm ara…",
               no_match="Eşleşen bölüm yok.", footer="Tek dosya · Ekran görüntüleri HTML içine gömülüdür", top="Başa dön"),
    "en": dict(app="Warehouse Management", guide="Illustrated User Guide", figure="Figure", anchor_aria="Direct link to this section",
               anchor_title="Section link", yes="yes", table="Table", table_aria="{} table",
               toc_lead="{} sections, {} screenshots. Click a title to jump straight to that section.",
               sections="{} sections", shots="{} screenshots", images="{} images", language="English",
               nav_aria="Guide sections", toc_title="contents", fallback_group="Sections", version="Version",
               credit="Screenshots", skip="Skip to content", menu_open="Open menu", to_top="Back to top",
               print_title="Print or save as PDF", print="Print / PDF", theme_dark="Switch to dark theme",
               theme_title="Change theme", sidebar_aria="Guide contents", search="Search sections…",
               no_match="No matching section.", footer="Single file · Screenshots are embedded in the HTML", top="Back to top"),
}
L = TEXTS["tr"]

# the Markdown model is shared with the app (wms/guide_md.py): the guide window and this HTML use the same parser
sys.path.insert(0, str(ROOT))
from wms.guide_md import (  # noqa: E402
    Block, BulletList, Heading, Image, MarkdownParser, Paragraph, Quote, Table, callout_kind, heading_slug,
    plain_text, render_inline, render_list, tr_lower)


# === RENDERER ===

INFO_ICON = (
    '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>'
)
TIP_ICON = (
    '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.4 1 1.1 1 1.8V16h5v-.3c0-.7.4-1.4 1-1.8A6 6 0 0 0 12 3z"/></svg>'
)
WARN_ICON = (
    '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M10.3 4.3 2.8 17.4A1.8 1.8 0 0 0 4.4 20h15.2a1.8 1.8 0 0 0 1.6-2.6L13.7 4.3a2 2 0 0 0-3.4 0z"/>'
    '<path d="M12 9v4M12 17h.01"/></svg>'
)


def png_size(data: bytes) -> tuple[int, int] | None:
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    return None


class Renderer:
    def __init__(self, base_dir: Path, h2_by_num: dict[int, Heading]):
        self.base_dir = base_dir
        self.h2_by_num = h2_by_num
        self.image_cache: dict[str, tuple[str, int, int]] = {}
        self.image_count = 0
        self.warnings: list[str] = []

    # -- images -------------------------------------------------------------

    def image_uri(self, src: str) -> tuple[str, int, int]:
        if src in self.image_cache:
            return self.image_cache[src]
        path = (self.base_dir / src).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"Kılavuz görseli bulunamadı: {path}")
        data = path.read_bytes()
        mime = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".svg": "image/svg+xml",
            ".webp": "image/webp",
        }.get(path.suffix.lower(), "application/octet-stream")
        width, height = png_size(data) or (0, 0)
        uri = f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
        self.image_cache[src] = (uri, width, height)
        return uri, width, height

    def render_image(self, image: Image) -> str:
        uri, width, height = self.image_uri(image.src)
        self.image_count += 1
        size = f' width="{width}" height="{height}"' if width and height else ""
        alt = html.escape(image.alt, quote=True)
        return (
            '<figure class="shot">'
            f'<div class="shot-frame"><img src="{uri}" alt="{alt}"{size} '
            'decoding="async"></div>'
            '<figcaption>'
            f'<span class="shot-no">{L["figure"]} {self.image_count}</span>'
            f'<span class="shot-caption">{html.escape(image.alt)}</span>'
            "</figcaption></figure>"
        )

    # -- headings -----------------------------------------------------------

    def render_heading(self, heading: Heading) -> str:
        anchor = (
            f'<a class="anchor" href="#{quote(heading.slug, safe="-_.~")}" '
            f'aria-label="{L["anchor_aria"]}" title="{L["anchor_title"]}">#</a>'
        )
        if heading.level == 2:
            match = re.match(r"^(\d+)\.\s+(.*)$", heading.text)
            if match:
                number, title = int(match.group(1)), match.group(2)
                inner = (
                    f'<span class="h2-num" aria-hidden="true">{number:02d}</span>'
                    f'<span class="h2-title">{render_inline(title)}</span>'
                )
            else:
                inner = f'<span class="h2-title">{render_inline(heading.text)}</span>'
            return f"<h2>{inner}{anchor}</h2>"

        if heading.level == 3:
            step = re.match(r"^(\d+)\s*·\s*(.*)$", heading.text)
            if step:
                inner = (
                    f'<span class="h3-step" aria-hidden="true">{step.group(1)}</span>'
                    f'<span>{render_inline(step.group(2))}</span>'
                )
            else:
                inner = render_inline(heading.text)
            return f'<h3 id="{html.escape(heading.slug, quote=True)}">{inner}{anchor}</h3>'

        tag = f"h{heading.level}"
        return f'<{tag} id="{html.escape(heading.slug, quote=True)}">{render_inline(heading.text)}{anchor}</{tag}>'

    # -- tables -------------------------------------------------------------

    def render_table(self, table: Table) -> str:
        head = "".join(
            f'<th scope="col" class="align-{table.aligns[i] if i < len(table.aligns) else "left"}">'
            f"{render_inline(cell)}</th>"
            for i, cell in enumerate(table.header)
        )
        body_rows = []
        for row in table.rows:
            cells = []
            for i, cell in enumerate(row):
                align = table.aligns[i] if i < len(table.aligns) else "left"
                if cell.strip() == "✔":
                    cell_html = f'<span class="check" aria-label="{L["yes"]}">✔</span>'
                else:
                    cell_html = render_inline(cell)
                cells.append(f'<td class="align-{align}">{cell_html}</td>')
            body_rows.append("<tr>" + "".join(cells) + "</tr>")
        label = html.escape(L["table_aria"].format(plain_text(table.header[0]) if table.header else L["table"]),
                            quote=True)
        return (
            f'<div class="table-wrap" role="region" aria-label="{label}" tabindex="0">'
            f'<table><thead><tr>{head}</tr></thead><tbody>{"".join(body_rows)}</tbody></table>'
            "</div>"
        )

    # -- quote / callout box -----------------------------------------------

    def render_quote(self, quote: Quote) -> str:
        inner = "".join(self.render_block(block) for block in quote.blocks)
        text = " ".join(
            plain_text(block.text) for block in quote.blocks if isinstance(block, Paragraph)
        )
        kind = callout_kind(text)
        icon = {"tip": TIP_ICON, "warn": WARN_ICON}.get(kind, INFO_ICON)
        return f'<aside class="callout callout--{kind}" role="note">{icon}<div class="callout-body">{inner}</div></aside>'

    # -- blocks -------------------------------------------------------------

    def render_block(self, block: Block) -> str:
        if isinstance(block, Heading):
            return self.render_heading(block)
        if isinstance(block, Paragraph):
            return f"<p>{render_inline(block.text)}</p>"
        if isinstance(block, Image):
            return self.render_image(block)
        if isinstance(block, Table):
            return self.render_table(block)
        if isinstance(block, Quote):
            return self.render_quote(block)
        if isinstance(block, BulletList):
            return render_list(block.items)
        return ""

    # -- table of contents --------------------------------------------------

    def toc_link(self, number: int, title: str, anchor: str, css: str = "") -> str:
        class_attr = f' class="{css}"' if css else ""
        return (
            f'<li><a{class_attr} href="#{quote(anchor, safe="-_.~")}">'
            f'<span class="toc-num">{number:02d}</span>'
            f"<span>{render_inline(title)}</span></a></li>"
        )

    def render_toc_section(self, heading: Heading, groups: list[dict], image_count: int) -> str:
        cards = []
        total = 0
        for group in groups:
            links = []
            for entry in group["entries"]:
                number = entry["num"]
                target = self.h2_by_num.get(number)
                title = re.sub(r"^\d+\.\s*", "", target.text) if target else entry["title"]
                anchor = target.slug if target else entry["anchor"]
                links.append(self.toc_link(number, title, anchor))
                total += 1
            if links:
                cards.append(
                    '<div class="toc-card">'
                    f'<h3>{html.escape(group["title"])}'
                    f'<span class="toc-count">{len(links)}</span></h3>'
                    f'<ol class="toc-list">{"".join(links)}</ol></div>'
                )
        lead = f'<p class="toc-lead">{L["toc_lead"].format(total, image_count)}</p>'
        return (
            f'<section class="doc-section toc-section" id="{html.escape(heading.slug, quote=True)}">'
            f"{self.render_heading(heading)}{lead}"
            f'<div class="toc-grid">{"".join(cards)}</div></section>'
        )

    # -- body ---------------------------------------------------------------

    def render_body(
        self,
        blocks: list[Block],
        hero_idx: set[int],
        toc_range: range,
        credit_idx: int | None,
        toc_groups: list[dict],
        image_count: int,
    ) -> str:
        parts: list[str] = []
        section_open = False
        for index, block in enumerate(blocks):
            if index in hero_idx or index in toc_range:
                if index == toc_range.start and isinstance(block, Heading):
                    parts.append(self.render_toc_section(block, toc_groups, image_count))
                continue
            if index == credit_idx:
                continue
            if isinstance(block, Heading) and block.level == 2:
                if section_open:
                    parts.append("</section>")
                parts.append(
                    f'<section class="doc-section" id="{html.escape(block.slug, quote=True)}">'
                )
                section_open = True
                parts.append(self.render_heading(block))
                continue
            parts.append(self.render_block(block))
        if section_open:
            parts.append("</section>")
        return "".join(parts)

    # -- kapak --------------------------------------------------------------

    def render_hero(
        self,
        title: str,
        version_line: Paragraph,
        note: Quote | None,
        section_count: int,
        image_count: int,
    ) -> str:
        if "—" in title:
            eyebrow, main_title = [part.strip() for part in title.split("—", 1)]
        else:
            eyebrow, main_title = L["app"], title.strip()
        version = ""
        lead = plain_text(version_line.text)
        match = re.match(rf"\*\*({L['version']} [^*]+)\*\*\s*·\s*(.*)", version_line.text.strip())
        if match:
            version, lead = match.group(1), match.group(2)
        note_html = ""
        if note:
            note_text = " ".join(
                block.text for block in note.blocks if isinstance(block, Paragraph)
            )
            note_html = (
                '<div class="hero-note">'
                '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
                'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>'
                f"<p>{render_inline(note_text)}</p></div>"
            )
        chips = []
        if version:
            chips.append(f'<span class="hero-chip hero-chip--strong">{html.escape(version)}</span>')
        chips.append(f'<span class="hero-chip">{L["sections"].format(section_count)}</span>')
        chips.append(f'<span class="hero-chip">{L["shots"].format(image_count)}</span>')
        chips.append(f'<span class="hero-chip">{L["language"]}</span>')
        return (
            '<section class="hero" aria-labelledby="guide-title">'
            f'<p class="hero-eyebrow"><span class="eyebrow-dot"></span>{html.escape(eyebrow)}</p>'
            f'<h1 id="guide-title">{render_inline(main_title)}</h1>'
            f'<p class="hero-lead">{render_inline(lead)}</p>'
            f'<div class="hero-meta">{"".join(chips)}</div>'
            f"{note_html}</section>"
        )


def extract_toc(blocks: list[Block]) -> list[dict]:
    groups: list[dict] = []
    current: dict | None = None
    for block in blocks:
        if isinstance(block, Paragraph):
            match = re.fullmatch(r"\*\*(.+?)\*\*", block.text.strip())
            if match:
                current = {"title": match.group(1), "entries": []}
                groups.append(current)
        elif isinstance(block, BulletList) and current is not None:
            for item in block.items:
                match = re.fullmatch(r"\[([^\]]+)\]\((#[^)]+)\)", item.text.strip())
                if not match:
                    continue
                label, href = match.group(1), unquote(match.group(2)[1:])
                number_match = re.match(r"^(\d+)\.\s*(.*)$", label)
                number = item.number if item.ordered and item.number else 0
                if not number and number_match:
                    number = int(number_match.group(1))
                title = number_match.group(2) if number_match else label
                current["entries"].append({"num": number, "title": title, "anchor": href})
    return [group for group in groups if group["entries"]]


# ---------------------------------------------------------------------------
# Page generation
# ---------------------------------------------------------------------------

LOGO_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="m21 8-9-5-9 5v8l9 5 9-5V8z"/><path d="m3 8 9 5 9-5M12 13v8"/></svg>'
)
SEARCH_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.2-3.2"/></svg>'
)
MENU_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M4 7h16M4 12h16M4 17h16"/></svg>'
)
PRINT_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M7 8V4h10v4M7 17H5a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/>'
    '<path d="M7 14h10v6H7z"/></svg>'
)
SUN_ICON = (
    '<svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4'
    'M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'
)
MOON_ICON = (
    '<svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M20 15.2A8.5 8.5 0 0 1 8.8 4 8.5 8.5 0 1 0 20 15.2z"/></svg>'
)
UP_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 19V5M6 11l6-6 6 6"/></svg>'
)


def render_sidebar(groups: list[dict], h2_by_num: dict[int, Heading]) -> str:
    out = [f'<nav class="sidebar-nav" aria-label="{L["nav_aria"]}">']
    for group in groups:
        links = []
        for entry in group["entries"]:
            target = h2_by_num.get(entry["num"])
            title = re.sub(r"^\d+\.\s*", "", target.text) if target else entry["title"]
            anchor = target.slug if target else entry["anchor"]
            links.append(
                f'<a class="nav-link" href="#{quote(anchor, safe="-_.~")}" '
                f'data-num="{entry["num"]:02d}"><span class="nav-num">{entry["num"]:02d}</span>'
                f'<span class="nav-text">{render_inline(title)}</span></a>'
            )
        if links:
            out.append(
                '<div class="nav-group">'
                f'<p class="nav-title">{html.escape(group["title"])}</p>'
                f'{"".join(links)}</div>'
            )
    out.append("</nav>")
    return "".join(out)


def find_index(blocks: list[Block], predicate, start: int = 0) -> int | None:
    for index in range(start, len(blocks)):
        if predicate(blocks[index]):
            return index
    return None


LANG = "tr"


def build(source: Path, output: Path, lang: str = "tr", subtitle: str | None = None) -> dict:
    """subtitle: replaces the fixed "illustrated user guide" line (e.g. for the button reference document)."""
    global L, LANG
    LANG, L = lang, dict(TEXTS[lang], **({"guide": subtitle} if subtitle else {}))
    source = source.resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Kaynak kılavuz bulunamadı: {source}")
    text = source.read_text(encoding="utf-8")
    blocks = MarkdownParser(text.splitlines()).parse()

    h1_i = find_index(blocks, lambda b: isinstance(b, Heading) and b.level == 1)
    if h1_i is None:
        raise ValueError("Kılavuzda H1 başlık yok.")
    h1 = blocks[h1_i]
    title_i = find_index(blocks, lambda b: isinstance(b, Paragraph), h1_i + 1)
    if title_i is None:
        raise ValueError("Başlıktan sonra sürüm/açıklama satırı yok.")
    version_line = blocks[title_i]
    note_i = find_index(blocks, lambda b: isinstance(b, Quote), title_i + 1)
    hero_idx = {h1_i, title_i}
    note = None
    if note_i is not None and note_i == title_i + 1:
        note = blocks[note_i]
        hero_idx.add(note_i)

    toc_i = find_index(
        blocks,
        lambda b: isinstance(b, Heading)
        and b.level == 2
        and tr_lower(plain_text(b.text)) == L["toc_title"],
    )
    if toc_i is None:
        raise ValueError("İçindekiler bölümü bulunamadı.")
    toc_end = find_index(
        blocks, lambda b: isinstance(b, Heading) and b.level == 2, toc_i + 1
    ) or len(blocks)
    toc_groups = extract_toc(blocks[toc_i + 1 : toc_end])

    h2s = [
        block
        for block in blocks
        if isinstance(block, Heading) and block.level == 2 and block is not h1
    ]
    h2_by_num: dict[int, Heading] = {}
    for block in h2s:
        match = re.match(r"^(\d+)\.\s+", block.text)
        if match:
            h2_by_num[int(match.group(1))] = block
    if not toc_groups:
        toc_groups = [
            {
                "title": L["fallback_group"],
                "entries": [
                    {
                        "num": number,
                        "title": re.sub(r"^\d+\.\s*", "", heading.text),
                        "anchor": heading.slug,
                    }
                    for number, heading in sorted(h2_by_num.items())
                ],
            }
        ]

    credit_i = find_index(
        blocks,
        lambda b: isinstance(b, Paragraph)
        and plain_text(b.text).startswith(L["credit"])
        and "guide_screenshots.py" in b.text,
    )
    image_count = sum(1 for block in blocks if isinstance(block, Image))
    section_count = len(h2_by_num)

    renderer = Renderer(source.parent, h2_by_num)
    body = renderer.render_body(
        blocks,
        hero_idx,
        range(toc_i, toc_end),
        credit_i,
        toc_groups,
        image_count,
    )
    hero = renderer.render_hero(h1.text, version_line, note, section_count, image_count)
    sidebar = render_sidebar(toc_groups, h2_by_num)

    version_match = re.search(rf"\*\*({L['version']} [^*]+)\*\*", version_line.text)
    version = version_match.group(1) if version_match else ""
    version_suffix = f" · {version}" if version else ""
    credit_text = ""
    if credit_i is not None and isinstance(blocks[credit_i], Paragraph):
        credit_text = render_inline(blocks[credit_i].text)

    css_parts = []
    for path in CSS_FILES:
        if not path.is_file():
            raise FileNotFoundError(f"Stil dosyası bulunamadı: {path}")
        css_parts.append(path.read_text(encoding="utf-8"))
    if not JS_FILE.is_file():
        raise FileNotFoundError(f"Betik dosyası bulunamadı: {JS_FILE}")
    css = "\n\n".join(css_parts)
    script = JS_FILE.read_text(encoding="utf-8")

    description = html.escape(plain_text(version_line.text), quote=True)
    full_title = html.escape(plain_text(h1.text), quote=False)
    version_pill = f'<span class="top-version">{html.escape(version)}</span>' if version else ""
    # Theme: without the user's choice (button) the Windows / browser light-dark setting is followed; applied before first paint
    theme_boot = (
        "<script>(function(){var t=null;try{t=localStorage.getItem('wms-guide-theme')}catch(e){}"
        "if(t!=='dark'&&t!=='light'){t=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches"
        "?'dark':'light'}document.documentElement.dataset.theme=t})()</script>"
    )
    footer_note = L["footer"]
    footer_credit = f'<p class="footer-credit">{credit_text}</p>' if credit_text else ""

    page = f"""<!doctype html>
<html lang="{LANG}" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{description}">
<meta name="generator" content="tools/guide_html.py">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#0E1526">
{theme_boot}
<style>
{css}
</style>
</head>
<body id="top">
<a class="skip-link" href="#main">{L["skip"]}</a>
<header class="topbar">
  <div class="topbar-inner">
    <button class="icon-btn nav-toggle" id="nav-toggle" type="button" aria-label="{L["menu_open"]}" aria-controls="sidebar" aria-expanded="false">{MENU_ICON}</button>
    <a class="brand" href="#top" aria-label="{L["to_top"]}">
      <span class="brand-mark">{LOGO_ICON}</span>
      <span class="brand-copy"><strong>{L["app"]}</strong><small>{L["guide"]}</small></span>
    </a>
    <div class="topbar-actions">
      {version_pill}
      <button class="top-btn print-btn" id="print-btn" type="button" title="{L["print_title"]}">{PRINT_ICON}<span>{L["print"]}</span></button>
      <button class="icon-btn theme-btn" id="theme-btn" type="button" aria-label="{L["theme_dark"]}" title="{L["theme_title"]}">{SUN_ICON}{MOON_ICON}</button>
    </div>
  </div>
  <div class="progress-track" aria-hidden="true"><div class="progress-bar" id="progress"></div></div>
</header>
<div class="layout">
  <aside class="sidebar" id="sidebar" aria-label="{L["sidebar_aria"]}">
    <div class="sidebar-search">
      <label class="search-box" for="nav-search">{SEARCH_ICON}<input id="nav-search" type="search" placeholder="{L["search"]}" aria-label="{L["search"]}" autocomplete="off" spellcheck="false"><kbd>/</kbd></label>
    </div>
    {sidebar}
    <p class="nav-empty" id="nav-empty" role="status" aria-live="polite" hidden>{L["no_match"]}</p>
    <div class="sidebar-foot"><span>{L["sections"].format(section_count)}</span><span class="dot" aria-hidden="true"></span><span>{L["images"].format(image_count)}</span><span class="dot" aria-hidden="true"></span><span>{html.escape(version or L["language"])}</span></div>
  </aside>
  <div class="sidebar-overlay" id="sidebar-overlay"></div>
  <main class="main" id="main">
    <div class="paper">
      {hero}
      {body}
      <footer class="doc-footer">
        <div class="footer-brand"><span class="brand-mark brand-mark--small">{LOGO_ICON}</span><div><strong>{L["app"]}</strong><span>{L["guide"]}{version_suffix}</span></div></div>
        {footer_credit}
        <p class="footer-note">{footer_note}</p>
      </footer>
    </div>
  </main>
</div>
<button class="to-top" id="to-top" type="button" aria-label="{L["to_top"]}" title="{L["top"]}">{UP_ICON}</button>
<script>
{script}
</script>
</body>
</html>
"""

    # --- verification ------------------------------------------------------
    ids = set(re.findall(r'id="([^"]+)"', page))
    hrefs = re.findall(r'href="#([^"]*)"', page)
    missing = sorted({unquote(html.unescape(href)) for href in hrefs if unquote(html.unescape(href)) not in ids})
    if missing:
        raise ValueError("Çözülemeyen sayfa içi bağlantılar: " + ", ".join(missing))
    embedded = page.count("data:image/")
    if embedded != image_count or renderer.image_count != image_count:
        raise ValueError(
            f"Görsel sayısı tutmuyor: beklenen {image_count}, gömülen {embedded}, üretilen {renderer.image_count}"
        )
    if page.count('class="h2-num"') != section_count:
        raise ValueError("Bölüm sayısı ile başlık rozetleri tutmuyor.")

    source_ids = {
        heading_slug(block.text)
        for block in blocks
        if isinstance(block, Heading)
    }
    warnings = list(renderer.warnings)
    for raw in re.findall(r"\]\(#([^)]+)\)", text):
        anchor = unquote(raw)
        if anchor not in source_ids and anchor != "top":
            warnings.append(f"Kaynak Markdown'da çözülemeyen bağlantı: #{anchor}")

    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_name(output.name + ".tmp")
    temp.write_text(page, encoding="utf-8", newline="\n")
    temp.replace(output)
    return {
        "sections": section_count,
        "images": image_count,
        "size": output.stat().st_size,
        "warnings": warnings,
        "output": output,
    }


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass
    parser = argparse.ArgumentParser(description="Resimli kullanım kılavuzunu tek dosyalık HTML'e çevirir.")
    parser.add_argument("--lang", choices=[*GUIDES, "all"], default="all",
                        help="tr, en veya all (varsayılan: ikisi birden)")
    parser.add_argument("--source", type=Path, help="Markdown kaynağı (yalnız tek dilde)")
    parser.add_argument("--output", type=Path, help="HTML çıktısı (yalnız tek dilde)")
    parser.add_argument("--subtitle", help="kapak / üst çubuk alt başlığı (varsayılan: Resimli Kullanım Kılavuzu)")
    args = parser.parse_args(argv)

    langs = list(GUIDES) if args.lang == "all" else [args.lang]
    for lang in langs:
        src, out = GUIDES[lang]
        if len(langs) == 1:
            src, out = args.source or src, args.output or out
        stats = build(src, out, lang, args.subtitle if len(langs) == 1 else None)
        for warning in stats["warnings"]:
            print(f"Uyarı: {warning}", file=sys.stderr)
        size_mb = stats["size"] / (1024 * 1024)
        print(
            f"Yazıldı: {stats['output']} — {size_mb:.1f} MB · "
            f"{stats['sections']} bölüm · {stats['images']} görsel gömülü"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


