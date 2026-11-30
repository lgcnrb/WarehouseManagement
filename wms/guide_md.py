# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""User-guide Markdown model: parser and inline formatting.

Single source: the in-app guide window (wms/ui/guide_view.py) and the single-file HTML for the browser
(tools/guide_html.py) use the same parser. Supports only the Markdown subset used in the guide: headings,
paragraphs, images, tables, quotes (callout boxes), bullet / numbered lists, horizontal rules; inline **bold**,
*italic*, `code` and [links](#section).
"""
from __future__ import annotations

import html
import re
from dataclasses import dataclass
from urllib.parse import quote, unquote

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
HR_RE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
IMAGE_RE = re.compile(r'^!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)\s*$')
LIST_RE = re.compile(r"^(\s*)([-*+]|\d+\.)\s+(.*)$")
TABLE_DELIM_RE = re.compile(r"^:?-+:?$")
CODE_RE = re.compile(r"`([^`]+)`")
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*", re.S)
ITALIC_RE = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", re.S)


def heading_slug(text: str) -> str:
    """Anchor name of a heading (GitHub style): '7. Mal kabul — Stok ekle' → '7-mal-kabul--stok-ekle'.
    The guide's table-of-contents links (#…) are written with these names."""
    text = text.strip().replace("İ", "i").lower()
    return "".join(ch for ch in text if ch.isalnum() or ch in " -_").replace(" ", "-")


def tr_lower(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


# Callout box type (both languages): tip / warning / info
TIP_WORDS = ("ipucu", "iyi sayım", "tip:", "for a good count")
WARN_WORDS = ("mutlaka", "uyarı", "engellendi", "kaybolur", "dikkat", "alınamaz", "geçmez",
              "always", "warning", "blocked", "is lost", "careful", "cannot be undone", "does not work")


def callout_kind(text: str) -> str:
    """'tip' | 'warn' | 'info' — decides the colour and icon of the box."""
    low = tr_lower(plain_text(text))
    if any(w in low for w in TIP_WORDS):
        return "tip"
    if any(w in low for w in WARN_WORDS):
        return "warn"
    return "info"


def plain_text(text: str) -> str:
    text = CODE_RE.sub(lambda m: m.group(1), text)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("*", "")
    return text


@dataclass
class Heading:
    level: int
    text: str
    slug: str


@dataclass
class Paragraph:
    text: str


@dataclass
class Image:
    alt: str
    src: str


@dataclass
class Table:
    header: list[str]
    aligns: list[str]
    rows: list[list[str]]


@dataclass
class Quote:
    blocks: list


@dataclass
class ListItem:
    indent: int
    ordered: bool
    number: int
    text: str


@dataclass
class BulletList:
    items: list[ListItem]


@dataclass
class Rule:
    pass


Block = Heading | Paragraph | Image | Table | Quote | BulletList | Rule


def split_table_row(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", s)]


class MarkdownParser:
    def __init__(self, lines: list[str], seen_slugs: dict[str, int] | None = None):
        self.lines = lines
        self.seen_slugs = seen_slugs if seen_slugs is not None else {}

    def _slug(self, text: str) -> str:
        slug = heading_slug(text)
        base = slug
        count = self.seen_slugs.get(base, 0) + 1
        self.seen_slugs[base] = count
        if count > 1:
            slug = f"{base}-{count}"
        return slug

    def _is_table_start(self, i: int) -> bool:
        if not self.lines[i].strip().startswith("|") or i + 1 >= len(self.lines):
            return False
        cells = split_table_row(self.lines[i + 1])
        return bool(cells) and all(TABLE_DELIM_RE.match(cell) for cell in cells)

    def _is_block_start(self, i: int) -> bool:
        line = self.lines[i]
        if HEADING_RE.match(line) or HR_RE.match(line) or IMAGE_RE.match(line.strip()):
            return True
        if line.lstrip().startswith(">") or LIST_RE.match(line):
            return True
        return self._is_table_start(i)

    def _table(self, i: int) -> tuple[Table, int]:
        header = split_table_row(self.lines[i])
        aligns = []
        for cell in split_table_row(self.lines[i + 1]):
            if cell.startswith(":") and cell.endswith(":"):
                aligns.append("center")
            elif cell.endswith(":"):
                aligns.append("right")
            else:
                aligns.append("left")
        rows: list[list[str]] = []
        i += 2
        while i < len(self.lines) and self.lines[i].strip().startswith("|"):
            cells = split_table_row(self.lines[i])
            if len(cells) < len(header):
                cells += [""] * (len(header) - len(cells))
            elif len(cells) > len(header):
                cells = cells[: len(header)]
            rows.append(cells)
            i += 1
        return Table(header, aligns, rows), i

    def _list(self, i: int) -> tuple[BulletList, int]:
        items: list[ListItem] = []
        while i < len(self.lines):
            line = self.lines[i]
            if not line.strip():
                break
            match = LIST_RE.match(line)
            if match:
                indent = len(match.group(1).expandtabs(4))
                marker = match.group(2)
                ordered = marker[0].isdigit()
                number = int(marker[:-1]) if ordered else 0
                items.append(ListItem(indent, ordered, number, match.group(3).strip()))
                i += 1
                continue
            if items and (line.startswith(" ") or line.startswith("\t")):
                items[-1].text += " " + line.strip()
                i += 1
                continue
            break
        return BulletList(items), i

    def parse(self) -> list[Block]:
        blocks: list[Block] = []
        i = 0
        while i < len(self.lines):
            line = self.lines[i]
            if not line.strip():
                i += 1
                continue

            match = HEADING_RE.match(line)
            if match:
                text = match.group(2).strip()
                blocks.append(Heading(len(match.group(1)), text, self._slug(text)))
                i += 1
                continue

            if HR_RE.match(line):
                blocks.append(Rule())
                i += 1
                continue

            match = IMAGE_RE.match(line.strip())
            if match:
                blocks.append(Image(match.group(1), match.group(2)))
                i += 1
                continue

            if self._is_table_start(i):
                table, i = self._table(i)
                blocks.append(table)
                continue

            if line.lstrip().startswith(">"):
                quote_lines = []
                while i < len(self.lines) and self.lines[i].lstrip().startswith(">"):
                    quote_lines.append(re.sub(r"^\s*>\s?", "", self.lines[i]))
                    i += 1
                blocks.append(Quote(MarkdownParser(quote_lines, self.seen_slugs).parse()))
                continue

            if LIST_RE.match(line):
                items, i = self._list(i)
                blocks.append(items)
                continue

            paragraph = [line.strip()]
            i += 1
            while i < len(self.lines) and self.lines[i].strip() and not self._is_block_start(i):
                paragraph.append(self.lines[i].strip())
                i += 1
            blocks.append(Paragraph(" ".join(paragraph)))
        return blocks


# ---------------------------------------------------------------------------
# Inline and list rendering
# ---------------------------------------------------------------------------


def render_inline(text: str) -> str:
    tokens: dict[str, str] = {}

    def keep_code(match: re.Match) -> str:
        token = f"\x00C{len(tokens)}\x00"
        tokens[token] = f"<code>{html.escape(match.group(1), quote=False)}</code>"
        return token

    text = CODE_RE.sub(keep_code, text)
    text = html.escape(text, quote=False)

    def link(match: re.Match) -> str:
        label, href = match.group(1), match.group(2)
        if href.startswith("#"):
            href = "#" + quote(unquote(href[1:]), safe="-_.~")
        return f'<a href="{href}">{label}</a>'

    text = LINK_RE.sub(link, text)
    text = BOLD_RE.sub(r"<strong>\1</strong>", text)
    text = ITALIC_RE.sub(r"<em>\1</em>", text)
    for token, value in tokens.items():
        text = text.replace(token, value)
    return text


def render_list(items: list[ListItem]) -> str:
    out: list[str] = []
    i = 0
    while i < len(items):
        part, i = _render_list_level(items, i, items[i].indent)
        out.append(part)
    return "".join(out)


def _render_list_level(items: list[ListItem], i: int, indent: int) -> tuple[str, int]:
    first = items[i]
    ordered = first.ordered
    tag = "ol" if ordered else "ul"
    attrs = f' start="{first.number}"' if ordered and first.number not in (0, 1) else ""
    out = [f"<{tag}{attrs}>"]
    while i < len(items):
        item = items[i]
        if item.indent != indent or item.ordered != ordered:
            break
        out.append("<li>" + render_inline(item.text))
        i += 1
        if i < len(items) and items[i].indent > indent:
            child, i = _render_list_level(items, i, items[i].indent)
            out.append(child)
        out.append("</li>")
    out.append(f"</{tag}>")
    return "".join(out), i
