# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""In-app user-guide window.

The Markdown (docs/USER_GUIDE.tr.md / USER_GUIDE.en.md) is read with the shared parser (wms/guide_md.py) and drawn
as Qt-supported HTML in the app's theme (light / dark, theme.py colours):
- section menu on the left + search (filters section names; Enter searches the text); the section being read is
  highlighted in the menu;
- cover, numbered section headings, coloured info / tip / warning boxes, striped tables, framed screenshots;
- images are fitted to the window width (redrawn when the window size changes);
- 'Open in browser' opens the single-file HTML guide (docs/*.html), 'Save as HTML…' makes a copy with embedded images.
No browser engine (QtWebEngine) needed.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices, QImageReader
from PyQt6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                             QTextBrowser, QVBoxLayout)

from .. import guide_md as gm
from .theme import T, qcolor
from .widgets import button

# fixed texts in the guide's language (the Markdown decides the content language; buttons follow the app language)
_TXT = {
    "tr": dict(figure="Görsel", tip="İPUCU", warn="DİKKAT", info="NOT", sections="{} bölüm", shots="{} ekran görüntüsü",
               app="Depo Yönetimi", guide="Kullanım kılavuzu", zoom="büyütmek için tıklayın"),
    "en": dict(figure="Figure", tip="TIP", warn="IMPORTANT", info="NOTE", sections="{} sections",
               shots="{} screenshots", app="Warehouse Management", guide="User guide", zoom="click to enlarge"),
}
_TOC_TITLES = {"içindekiler", "contents"}


def _fold(s: str) -> str:
    s = gm.tr_lower(s)
    for a, b in (("ı", "i"), ("ş", "s"), ("ğ", "g"), ("ü", "u"), ("ö", "o"), ("ç", "c"), ("â", "a"), ("î", "i")):
        s = s.replace(a, b)
    return s


class _Browser(QTextBrowser):
    """Serves the pre-scaled (sharp) screenshots; everything else is loaded as usual."""
    sharp: dict = {}

    def loadResource(self, kind, url):
        img = self.sharp.get(url.toString())
        return img if img is not None else super().loadResource(kind, url)


class GuideRenderer:
    """Markdown blocks → Qt rich-text HTML (in the app's colours)."""

    def __init__(self, md_path: Path, colors: dict, dark: bool, img_width: int):
        self.base = md_path.parent
        self.c = colors
        self.dark = dark
        self.img_w = max(320, img_width)
        self.text = md_path.read_text(encoding="utf-8")
        self.lang = "en" if md_path.name.lower().endswith(".en.md") else "tr"     # USER_GUIDE.tr.md / USER_GUIDE.en.md
        self.L = _TXT[self.lang]
        self.blocks = gm.MarkdownParser(self.text.splitlines()).parse()
        self.sections: list[tuple[str, str, str]] = []     # (group, numbered title, slug)
        self.n_img = 0
        self.images: dict[str, tuple[int, int]] = {}       # src → displayed size (pre-scaled smoothly by the window)

    # -- helpers ------------------------------------------------------------
    def _inline(self, s: str) -> str:
        c = self.c
        out = gm.render_inline(s)
        out = out.replace("<code>", f"<code style=\"font-family:'Cascadia Mono',Consolas,monospace; "
                                    f"color:{c['primary']}; background-color:{c['surface2']};\">&nbsp;")
        out = out.replace("</code>", "&nbsp;</code>")
        return out.replace("<strong>", f"<b style=\"color:{c['text']};\">").replace("</strong>", "</b>")

    def _img_size(self, src: str) -> tuple[int, int]:
        size = QImageReader(str(self.base / src)).size()
        w, h = size.width(), size.height()
        if w <= 0:
            return self.img_w, 0
        if w > self.img_w:
            h, w = round(h * self.img_w / w), self.img_w
        self.images[src] = (w, h)
        return w, h

    # -- blocks -------------------------------------------------------------
    def heading(self, b: gm.Heading) -> str:
        c = self.c
        # the anchor name wraps the heading text (Qt does not keep an empty <a name> in the document)
        name = html.escape(b.slug)
        if b.level == 2:
            m = re.match(r"^(\d+)\.\s+(.*)$", b.text)
            num = (f'<span style="color:{c["primary"]}; background-color:{c["primary_soft"]};">'
                   f'&nbsp;{int(m.group(1)):02d}&nbsp;</span>&nbsp;&nbsp;') if m else ""
            title = f'<a name="{name}">{self._inline(m.group(2) if m else b.text)}</a>'
            return (f'<h2 style="color:{c["text"]}; font-size:20pt; font-weight:700; margin-top:40px; '
                    f'margin-bottom:12px;">{num}{title}</h2>')
        if b.level == 3:
            m = re.match(r"^(\d+)\s*·\s*(.*)$", b.text)
            num = (f'<span style="color:{c.get("on_primary", "#FFFFFF")}; '
                   f'background-color:{c["primary"]};">&nbsp;{m.group(1)}&nbsp;</span>&nbsp;&nbsp;') if m else \
                f'<span style="color:{c["primary"]};">▍</span>'
            title = f'<a name="{name}">{self._inline(m.group(2) if m else b.text)}</a>'
            return (f'<h3 style="color:{c["text"]}; font-size:14pt; font-weight:700; margin-top:22px; '
                    f'margin-bottom:6px;">{num}{title}</h3>')
        return f'<h4 style="color:{c["text"]};"><a name="{name}">{self._inline(b.text)}</a></h4>'

    def image(self, b: gm.Image) -> str:
        c = self.c
        self.n_img += 1
        w, h = self._img_size(b.src)
        size = f' width="{w}"' + (f' height="{h}"' if h else "")
        return (f'<table width="100%" cellspacing="0" cellpadding="0" style="margin-top:14px; margin-bottom:4px;">'
                f'<tr><td align="center"><table cellspacing="0" cellpadding="1" bgcolor="{c["border2"]}"><tr><td>'
                f'<a href="zoom:{html.escape(b.src)}"><img src="{html.escape(b.src)}"{size}></a>'
                f'</td></tr></table></td></tr>'
                f'<tr><td align="center" style="color:{c["muted"]}; font-size:9pt; padding-top:6px;">'
                f'<span style="color:{c["primary"]}; font-weight:700;">{self.L["figure"]} {self.n_img}</span>'
                f'&nbsp;&nbsp;{html.escape(b.alt)}&nbsp;&nbsp;·&nbsp;&nbsp;{self.L["zoom"]}</td></tr></table>')

    def table(self, b: gm.Table) -> str:
        c = self.c
        head = "".join(f'<th align="{b.aligns[i] if i < len(b.aligns) else "left"}" bgcolor="{c["surface2"]}" '
                       f'style="color:{c["text"]}; font-size:9pt; font-weight:700; padding:8px 10px; '
                       f'border-bottom:1px solid {c["border2"]};">{self._inline(h)}</th>'
                       for i, h in enumerate(b.header))
        rows = []
        for r, row in enumerate(b.rows):
            bg = f' bgcolor="{c["surface2"]}"' if r % 2 else ""
            cells = []
            for i, cell in enumerate(row):
                al = b.aligns[i] if i < len(b.aligns) else "left"
                inner = (f'<span style="color:{c["success"]}; font-weight:700;">✔</span>' if cell.strip() == "✔"
                         else self._inline(cell))
                cells.append(f'<td align="{al}"{bg} style="color:{c["text"]}; padding:7px 10px; '
                             f'border-bottom:1px solid {c["border"]};">{inner}</td>')
            rows.append("<tr>" + "".join(cells) + "</tr>")
        return (f'<table width="100%" cellspacing="0" cellpadding="0" style="margin-top:10px; margin-bottom:14px; '
                f'border-collapse:collapse; border:1px solid {c["border2"]};">'
                f'<tr>{head}</tr>{"".join(rows)}</table>')

    def quote(self, b: gm.Quote) -> str:
        c = self.c
        text = " ".join(x.text for x in b.blocks if isinstance(x, gm.Paragraph))
        if not text:
            text = " ".join(i.text for x in b.blocks if isinstance(x, gm.BulletList) for i in x.items)
        kind = gm.callout_kind(text)
        fg, bg = {"tip": (c["success"], c["success_soft"]), "warn": (c["warning"], c["warning_soft"])}.get(
            kind, (c["primary"], c["primary_soft"]))
        inner = "".join(self.block(x) for x in b.blocks)
        return (f'<table width="100%" cellspacing="0" cellpadding="0" style="margin-top:12px; margin-bottom:14px;">'
                f'<tr><td width="4" bgcolor="{fg}"></td>'
                f'<td bgcolor="{bg}" style="padding:10px 14px; color:{c["text"]};">'
                f'<p style="margin:0 0 4px 0; color:{fg}; font-size:8pt; font-weight:800;">{self.L[kind]}</p>'
                f'{inner}</td></tr></table>')

    def block(self, b) -> str:
        c = self.c
        if isinstance(b, gm.Heading):
            return self.heading(b)
        if isinstance(b, gm.Paragraph):
            return f'<p style="color:{c["text"]}; margin-top:0; margin-bottom:10px;">{self._inline(b.text)}</p>'
        if isinstance(b, gm.Image):
            return self.image(b)
        if isinstance(b, gm.Table):
            return self.table(b)
        if isinstance(b, gm.Quote):
            return self.quote(b)
        if isinstance(b, gm.BulletList):
            out = gm.render_list(b.items)
            out = re.sub(r"<(ul|ol)([^>]*)>", rf'<\1\2 style="color:{c["text"]}; margin-top:2px; margin-bottom:10px;">',
                         out)
            return re.sub(r"<li>(.*?)(?=</li>|<ul|<ol)", lambda m: "<li>" + self._fix_inline(m.group(1)), out,
                          flags=re.S)
        if isinstance(b, gm.Rule):
            return ""
        return ""

    def _fix_inline(self, s: str) -> str:
        """render_list has already converted the inline content: only bring code / bold to the app's colours."""
        c = self.c
        s = s.replace("<code>", f"<code style=\"font-family:'Cascadia Mono',Consolas,monospace; "
                                f"color:{c['primary']}; background-color:{c['surface2']};\">&nbsp;")
        s = s.replace("</code>", "&nbsp;</code>")
        return s.replace("<strong>", f"<b style=\"color:{c['text']};\">").replace("</strong>", "</b>")

    # -- cover and body -----------------------------------------------------
    def hero(self, title: str, sub: str, note: gm.Quote | None, n_sec: int) -> str:
        self.c
        eyebrow, main = ([p.strip() for p in title.split("—", 1)] if "—" in title else (self.L["app"], title))
        m = re.match(r"\*\*([^*]+)\*\*\s*·\s*(.*)", sub.strip())
        version, lead = (m.group(1), m.group(2)) if m else ("", gm.plain_text(sub))
        chips = " &nbsp;·&nbsp; ".join(html.escape(x) for x in (version, self.L["sections"].format(n_sec),
                                                                self.L["shots"].format(self.n_img_total)) if x)
        note_html = ""
        if note is not None:
            nt = " ".join(x.text for x in note.blocks if isinstance(x, gm.Paragraph))
            body = gm.render_inline(nt).replace("<strong>", '<b style="color:#FFFFFF;">').replace("</strong>", "</b>")
            note_html = f'<p style="color:#C3CCE0; font-size:9pt; margin-top:14px;">{body}</p>'
        bg = "#0B2440" if self.dark else "#062A4F"              # cover is always dark blue (white text on it)
        return (f'<a name="top"></a><table width="100%" cellspacing="0" cellpadding="0" bgcolor="{bg}" '
                f'style="margin-bottom:8px;"><tr><td style="padding:26px 30px 24px 30px;">'
                f'<p style="color:#AFC0FF; font-size:8pt; font-weight:800; margin:0;">● {html.escape(eyebrow.upper())}</p>'
                f'<p style="color:#FFFFFF; font-size:26pt; font-weight:800; margin:6px 0 4px 0;">'
                f'{html.escape(main)}</p>'
                f'<p style="color:#C3CCE0; font-size:11pt; margin:0;">{gm.render_inline(lead)}</p>'
                f'<p style="color:#DCE3FF; font-size:9pt; font-weight:600; margin-top:12px;">{chips}</p>'
                f'{note_html}</td></tr></table>')

    def render(self) -> str:
        bl = self.blocks
        self.n_img_total = sum(isinstance(b, gm.Image) for b in bl)
        h1 = next(i for i, b in enumerate(bl) if isinstance(b, gm.Heading) and b.level == 1)
        sub_i = h1 + 1 if h1 + 1 < len(bl) and isinstance(bl[h1 + 1], gm.Paragraph) else None
        note_i = sub_i + 1 if sub_i is not None and isinstance(bl[sub_i + 1], gm.Quote) else None
        skip = {h1, sub_i, note_i}
        # group names from the table of contents (the left menu shows them); the section itself is not drawn (menu exists)
        group_of: dict[int, str] = {}
        toc = next((i for i, b in enumerate(bl) if isinstance(b, gm.Heading) and b.level == 2
                    and gm.tr_lower(gm.plain_text(b.text)) in _TOC_TITLES), None)
        if toc is not None:
            end = next((i for i in range(toc + 1, len(bl)) if isinstance(bl[i], gm.Heading) and bl[i].level == 2),
                       len(bl))
            group = ""
            for i in range(toc, end):
                skip.add(i)
                b = bl[i]
                if isinstance(b, gm.Paragraph) and re.fullmatch(r"\*\*(.+?)\*\*", b.text.strip()):
                    group = b.text.strip().strip("*")
                elif isinstance(b, gm.BulletList):
                    for it in b.items:
                        if it.number:
                            group_of[it.number] = group
        parts = []
        for i, b in enumerate(bl):
            if i in skip:
                continue
            if isinstance(b, gm.Paragraph) and "guide_screenshots.py" in b.text:     # developer note
                continue
            if isinstance(b, gm.Heading) and b.level == 2:
                m = re.match(r"^(\d+)\.\s+(.*)$", b.text)
                num = int(m.group(1)) if m else 0
                label = f"{num:02d}  {gm.plain_text(m.group(2))}" if m else gm.plain_text(b.text)
                self.sections.append((group_of.get(num, ""), label, b.slug))
            parts.append(self.block(b))
        n_sec = len(self.sections)
        hero = self.hero(bl[h1].text, bl[sub_i].text if sub_i is not None else "",
                         bl[note_i] if note_i is not None else None, n_sec)
        c = self.c
        return (f'<html><body style="font-family:\'Segoe UI\',Arial,sans-serif; font-size:10.5pt; '
                f'color:{c["text"]}; background-color:{c["surface"]};">{hero}'
                f'<div style="margin-left:26px; margin-right:26px;">{"".join(parts)}</div></body></html>')


class GuideDialog(QDialog):
    def __init__(self, parent, title: str, md_path, html_path=None):
        super().__init__(parent)
        self.md_path = Path(md_path)
        self.html_path = Path(html_path) if html_path else None
        self.setWindowTitle(title)
        self.setWindowFlag(Qt.WindowType.WindowMaximizeButtonHint, True)   # opens maximised (show_guide); can be restored
        scr = parent.screen() if parent is not None else None
        geo = scr.availableGeometry() if scr else None
        self.resize(min(1320, int(geo.width() * 0.9)) if geo else 1240, max(640, int(geo.height() * 0.88)) if geo else 820)
        c = T.c
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---- left menu
        nav = QFrame()
        nav.setObjectName("guideNav")
        nav.setFixedWidth(290)
        nav.setStyleSheet(
            f"#guideNav {{ background:{c['sidebar']}; border-right:1px solid {c['border']}; }}"
            f"#guideNav QLabel {{ color:{c['sidebar_text']}; background:transparent; }}"
            f"#guideNav QLabel#guideBrand {{ color:{c['sidebar_strong']}; font-size:14px; font-weight:700; }}"
            f"#guideNav QLineEdit {{ background:{c['surface']}; color:{c['text']}; border:1px solid {c['border2']}; "
            f"border-radius:6px; padding:7px 10px; }}"
            f"#guideNav QLineEdit:focus {{ border-bottom:2px solid {c['primary']}; }}"
            f"#guideNav QListWidget {{ background:transparent; border:none; color:{c['sidebar_text']}; outline:0; }}"
            f"#guideNav QListWidget::item {{ padding:4px 8px; border-radius:6px; border-left:3px solid transparent; }}"
            f"#guideNav QListWidget::item:hover {{ background:{c['sidebar_hover']}; color:{c['sidebar_strong']}; }}"
            f"#guideNav QListWidget::item:selected {{ background:{c['nav_active']}; color:{c['nav_active_text']}; "
            f"border-left:3px solid {c['nav_indicator']}; }}")
        nl = QVBoxLayout(nav)
        nl.setContentsMargins(14, 16, 10, 12)
        nl.setSpacing(10)
        brand = QLabel()
        brand.setObjectName("guideBrand")
        nl.addWidget(brand)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Bölüm ara…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        self.search.returnPressed.connect(self._find_text)
        nl.addWidget(self.search)
        self.nav = QListWidget()
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav.setWordWrap(True)
        self.nav.itemClicked.connect(self._go)
        nl.addWidget(self.nav, 1)
        self.empty = QLabel("Eşleşen bölüm yok — Enter ile metinde arayın")
        self.empty.setWordWrap(True)
        self.empty.hide()
        nl.addWidget(self.empty)
        root.addWidget(nav)

        # ---- content
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 10)
        right.setSpacing(8)
        self.browser = _Browser()
        self.browser.setOpenLinks(False)
        self.browser.anchorClicked.connect(self._link)
        self.browser.setStyleSheet(f"QTextBrowser {{ background:{c['surface']}; border:none; }}")
        self.browser.document().setDocumentMargin(0)
        self.browser.verticalScrollBar().valueChanged.connect(self._track)
        right.addWidget(self.browser, 1)
        row = QHBoxLayout()
        row.setContentsMargins(12, 0, 12, 0)
        top = button("Başa dön")
        top.clicked.connect(lambda: self.browser.verticalScrollBar().setValue(0))
        row.addWidget(top)
        row.addStretch(1)
        if self.md_path.name.startswith("USER_GUIDE."):
            lang = "en" if self.md_path.name.endswith(".en.md") else "tr"
            release_notes = self.md_path.with_name(f"RELEASE_NOTES.{lang}.md")
            if release_notes.is_file():
                title = "Sürüm notları" if lang == "tr" else "Release notes"
                notes = button(title)
                notes.clicked.connect(lambda: GuideDialog(self, title, release_notes).exec())
                row.addWidget(notes)
        if self.html_path is not None and self.html_path.exists():
            web = button("Tarayıcıda aç", "upload", tip="Tek dosyalık HTML kılavuz: yazdırma / PDF için")
            web.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.html_path))))
            row.addWidget(web)
        sv = button("HTML olarak kaydet…", "archive")
        sv.clicked.connect(self._save)
        row.addWidget(sv)
        close = button("Kapat", variant="primary")
        close.clicked.connect(self.accept)
        row.addWidget(close)
        right.addLayout(row)
        root.addLayout(right, 1)

        self._anchor_pos: list[tuple[int, str]] = []
        self._items: dict[str, QListWidgetItem] = {}
        self._width = 0
        self._resize_timer = QTimer(self, singleShot=True, interval=180)
        self._resize_timer.timeout.connect(self._rerender)
        self.render(980)
        brand.setText(f"{self.r.L['app']}<br><span style='color:{c['sidebar_text']}; font-size:11px; "
                      f"font-weight:400;'>{self.r.L['guide']}</span>")
        self._fill_nav()

    # ---- rendering
    def render(self, content_width: int):
        self._width = content_width
        self.r = GuideRenderer(self.md_path, T.c, T.is_dark, content_width - 2 * 26 - 40)
        doc = self.browser.document()
        doc.setBaseUrl(QUrl.fromLocalFile(str(self.md_path.parent) + "/"))
        self.browser.setSearchPaths([str(self.md_path.parent)])
        page = self.r.render()
        self.browser.sharp = self._sharp_images()
        self.browser.setHtml(page)
        self._index_anchors()

    def _sharp_images(self) -> dict:
        """Qt draws an <img width=…> by scaling the full-size screenshot fast (blurry text). Each image is scaled once
        with smooth filtering to the exact displayed size × the screen's scale factor (served by _Browser)."""
        from PyQt6.QtGui import QImage
        dpr = self.devicePixelRatioF() or 1.0
        out = {}
        for src, (w, h) in self.r.images.items():
            img = QImage(str(self.md_path.parent / src))
            if img.isNull() or w <= 0:
                continue
            px = max(1, round(w * dpr))
            if img.width() > px:
                img = img.scaledToWidth(px, Qt.TransformationMode.SmoothTransformation)
            img.setDevicePixelRatio(img.width() / w)
            out[src] = img
        return out

    def _index_anchors(self):
        """Positions of the section anchors in the document (to highlight the section being read in the menu)."""
        slugs = {s for _, _, s in self.r.sections}
        pos, b = [], self.browser.document().begin()
        while b.isValid():
            it = b.begin()
            while not it.atEnd():
                for name in it.fragment().charFormat().anchorNames():
                    if name in slugs:
                        pos.append((b.position(), name))
                it += 1
            b = b.next()
        self._anchor_pos = pos

    def _rerender(self):
        w = self.browser.viewport().width()
        if abs(w - self._width) < 40:
            return
        bar = self.browser.verticalScrollBar()
        frac = bar.value() / max(1, bar.maximum())
        self.render(w)
        QTimer.singleShot(0, lambda: bar.setValue(int(frac * bar.maximum())))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._resize_timer.start()

    def showEvent(self, e):
        super().showEvent(e)
        self._resize_timer.start()

    # ---- menu
    def _fill_nav(self):
        self.nav.clear()
        self._items.clear()
        last = None
        for group, label_, slug in self.r.sections:
            if group and group != last:
                h = QListWidgetItem(group.upper())
                h.setFlags(Qt.ItemFlag.NoItemFlags)
                f = h.font()
                f.setPointSizeF(max(6.5, f.pointSizeF() - 1.5))
                f.setBold(True)
                h.setFont(f)
                h.setForeground(qcolor(T.c.get("sidebar_section", T.c["sidebar_text"])))
                h.setData(Qt.ItemDataRole.UserRole, None)
                self.nav.addItem(h)
                last = group
            it = QListWidgetItem(label_)
            it.setData(Qt.ItemDataRole.UserRole, slug)
            self.nav.addItem(it)
            self._items[slug] = it

    def _filter(self, text: str):
        q = _fold(text.strip())
        shown = 0
        for i in range(self.nav.count()):
            it = self.nav.item(i)
            slug = it.data(Qt.ItemDataRole.UserRole)
            if slug is None:
                it.setHidden(bool(q))
                continue
            hide = bool(q) and q not in _fold(it.text())
            it.setHidden(hide)
            shown += not hide
        self.empty.setVisible(bool(q) and shown == 0)

    def _find_text(self):
        """Enter: search in the text (wraps around from the end)."""
        q = self.search.text().strip()
        if not q:
            return
        if not self.browser.find(q):
            cur = self.browser.textCursor()
            cur.movePosition(cur.MoveOperation.Start)
            self.browser.setTextCursor(cur)
            self.browser.find(q)

    def _go(self, item: QListWidgetItem):
        slug = item.data(Qt.ItemDataRole.UserRole)
        if slug:
            self.browser.scrollToAnchor(slug)

    def _link(self, url: QUrl):
        if url.scheme() == "zoom":                     # a screenshot was clicked: show it at full size
            return self._zoom(url.path())
        if url.scheme() in ("", "file") and url.hasFragment() and not url.path().lower().endswith((".md", ".html")):
            self.browser.scrollToAnchor(url.fragment())
        elif url.hasFragment() and not url.scheme():
            self.browser.scrollToAnchor(url.fragment())
        else:
            QDesktopServices.openUrl(url)

    def _zoom(self, src: str):
        """Full-size view of a screenshot (1:1 pixels, scrollable): the text is as sharp as on the real screen."""
        from PyQt6.QtGui import QPixmap
        from PyQt6.QtWidgets import QScrollArea
        pm = QPixmap(str(self.md_path.parent / src))
        if pm.isNull():
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(src.rsplit("/", 1)[-1])
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(0, 0, 0, 0)
        area = QScrollArea()
        lab = QLabel()
        lab.setPixmap(pm)
        lab.setCursor(Qt.CursorShape.PointingHandCursor)
        lab.mousePressEvent = lambda _e: dlg.accept()      # click again to close
        area.setWidget(lab)
        area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(area)
        scr = self.screen().availableGeometry()
        dlg.resize(min(pm.width() + 24, scr.width() - 40), min(pm.height() + 24, scr.height() - 60))
        dlg.exec()

    def _track(self, value: int):
        if not self._anchor_pos:
            return
        layout = self.browser.document().documentLayout()
        doc = self.browser.document()
        current = self._anchor_pos[0][1]
        for pos, slug in self._anchor_pos:
            y = layout.blockBoundingRect(doc.findBlock(pos)).top()
            if y <= value + 40:
                current = slug
            else:
                break
        it = self._items.get(current)
        if it is not None and self.nav.currentItem() is not it:
            self.nav.blockSignals(True)
            self.nav.setCurrentItem(it)
            self.nav.scrollToItem(it)
            self.nav.blockSignals(False)

    def _save(self):
        from PyQt6.QtWidgets import QFileDialog
        if self.html_path is not None and self.html_path.exists():
            src, name = self.html_path.read_text(encoding="utf-8"), self.html_path.name
        else:
            from ..help import guide_html_standalone
            from .. import i18n
            name = "User_Guide.html" if i18n.LANG == "en" else "Kullanim_Kilavuzu.html"    # user-facing file name
            src = guide_html_standalone(self.md_path)
        path, _ = QFileDialog.getSaveFileName(self, "Kılavuzu kaydet", name, "HTML (*.html)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(src)
