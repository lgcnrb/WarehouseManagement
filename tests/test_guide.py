"""Illustrated user guide: opens inside the app (Markdown + screenshots), readable in every theme, exported as a
single HTML file; every image in the guide really exists and goes into the package."""
import re
from pathlib import Path

from PyQt6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
GUIDES = [ROOT / "docs" / "USER_GUIDE.tr.md", ROOT / "docs" / "USER_GUIDE.en.md"]


def test_every_image_in_guides_exists():
    for g in GUIDES:
        imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", g.read_text(encoding="utf-8"))
        assert len(imgs) >= 15, g.name
        missing = [i for i in imgs if not (g.parent / i).exists()]
        assert missing == [], f"{g.name}: eksik resim {missing}"


def test_guides_are_packaged():
    spec = (ROOT / "wms.spec").read_text(encoding="utf-8")
    for need in ("USER_GUIDE.tr.md", "USER_GUIDE.en.md", "docs/guide/tr", "docs/guide/en",
                 "USER_GUIDE.tr.html", "USER_GUIDE.en.html"):
        assert need in spec


def test_html_guides_match_markdown():
    """The browser guide (docs/*.html) is freshly generated from the Markdown: every section heading present, images
    embedded, language and theme correct. If stale: python tools/guide_html.py"""
    for md, lang in ((GUIDES[0], "tr"), (GUIDES[1], "en")):
        page = md.with_suffix(".html").read_text(encoding="utf-8")
        assert f'<html lang="{lang}"' in page
        assert "prefers-color-scheme: dark" in page and "#3858E9" in page          # system theme + app blue
        assert "#0f766e" not in page.lower()                                        # the old teal theme is gone
        src = md.read_text(encoding="utf-8")
        titles = re.findall(r"^## \d+\.\s+(.+)$", src, re.M)
        assert len(titles) >= 20
        import html as _h
        missing = [t for t in titles if _h.escape(t.replace("**", ""), quote=False) not in page]
        assert missing == [], f"{md.name}: HTML eski — tools/guide_html.py çalıştırın: {missing}"
        assert page.count("data:image/") == len(re.findall(r"!\[[^\]]*\]\(", src))


def test_guide_dialog_and_export():
    QApplication.instance() or QApplication([])
    from wms import help as h
    from wms.ui.base import show_guide
    md = h.guide_file()
    assert md is not None and md.name == "USER_GUIDE.tr.md"
    dlg = show_guide(None, "Kullanım kılavuzu", md, run=False)
    doc = dlg.browser.document()
    text = doc.toPlainText()
    assert "Mal kabul" in text and "Adresleme" in text and len(text) > 5000
    from wms.ui.theme import T
    assert T.c["surface"] in dlg.browser.styleSheet()               # in the app's theme (light / dark)
    names, n_img, b = set(), 0, doc.begin()                          # every table-of-contents link leads to a heading
    while b.isValid():
        it = b.begin()
        while not it.atEnd():
            frag = it.fragment()
            names.update(frag.charFormat().anchorNames())
            if frag.charFormat().isImageFormat():                    # images are fitted to the window
                n_img += 1
                assert 0 < frag.charFormat().toImageFormat().width() <= dlg._width
            it += 1
        b = b.next()
    src = md.read_text(encoding="utf-8")
    links = set(re.findall(r"\]\(#([^)]+)\)", src))
    assert len(links) >= 20 and links <= names, sorted(links - names)
    assert n_img == len(re.findall(r"!\[[^\]]*\]\(", src))
    # left menu: every section once, grouped; search filters
    from PyQt6.QtCore import Qt
    sections = [dlg.nav.item(i) for i in range(dlg.nav.count())
                if dlg.nav.item(i).data(Qt.ItemDataRole.UserRole)]
    assert len(sections) == len(re.findall(r"^## (?:\d+\.|Bu sürümde yeni|New in this version)", src, re.M))
    dlg.search.setText("sayım")
    visible = [i for i in sections if not i.isHidden()]
    assert visible and all("sayım" in i.text().lower() for i in visible)
    dlg.search.setText("")
    html = h.guide_html_standalone(md)
    assert html.count("data:image/png;base64,") >= 15 and "guide/tr/" not in html   # images embedded
    dlg.close()


def test_guide_found_without_module_file(monkeypatch, tmp_path):
    """In the package modules come from app.bin and have no __file__ (bug 1.5.1: 'name __file__ is not defined')."""
    import sys
    from wms import help as hp
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "USER_GUIDE.tr.md").write_text("# x", encoding="utf-8")
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.delitem(hp.__dict__, "__file__")
    from wms import i18n
    monkeypatch.setattr(i18n, "LANG", "tr")
    assert hp.guide_file() == tmp_path / "docs" / "USER_GUIDE.tr.md"


def test_release_notes_open_from_about(monkeypatch, tmp_path):
    from PyQt6.QtWidgets import QPushButton
    from wms import help as hp
    from wms.config import VERSION
    from wms.db import init_db, make_engine
    from wms.ui import base
    from wms.ui.pages.settings import SettingsPage

    engine = make_engine(f"sqlite:///{tmp_path / 'about.db'}")
    init_db(engine)
    opened = []
    monkeypatch.setattr(base, "show_guide", lambda parent, title, path: opened.append(path))
    page = SettingsPage(base.Context(engine, {"username": "test", "full_name": "Test", "role": "ADMIN"}))
    notes = next(b for b in page.findChildren(QPushButton) if b.text() == "Sürüm notları")
    notes.click()
    assert opened == [hp.release_notes_file()]
    assert f"## {VERSION}" in opened[0].read_text(encoding="utf-8")
    versions = hp.release_history()
    assert next(iter(versions)) == VERSION and all(versions.values())
    assert {"1.9.6", "1.8.1", "1.6.0", "1.1.x"} <= versions.keys()
    page.close()
    engine.dispose()


def test_app_code_never_reads_module_file_unguarded():
    """__file__ may only be used in development-only branches (see wms/help.py, wms/autostart.py)."""
    root = Path(__file__).resolve().parents[1] / "wms"
    allowed = {"help.py", "autostart.py", "seal.py",       # seal.py: via globals().get, development only
               "server.py"}                                # web/server.py static_dir: only when there is no _MEIPASS
    hits = [p.name for p in root.rglob("*.py") if "__file__" in p.read_text(encoding="utf-8") and p.name not in allowed]
    assert hits == []

def test_page_help_is_themed_and_every_page_has_real_content(monkeypatch):
    """The (i) button: text in the theme colours (was a white box in the dark theme) and more than one line of help."""
    from PyQt6.QtWidgets import QApplication, QDialog, QWidget
    from wms import help as hp, i18n
    from wms.ui import base
    from wms.ui.theme import T, apply_theme
    app = QApplication.instance() or QApplication([])
    for name, (title, items) in hp.HELP.items():
        assert items and all(t.strip() and x.strip() for t, x in items), name
    assert len(hp.HELP["SettingsPage"][1]) >= 6 and "LocationsPage" in hp.HELP and "MachinesPage" in hp.HELP
    i18n.install("en")
    try:
        for _name, (title, items) in hp.HELP.items():          # every help text has an English version
            for text in [title] + [p for it in items for p in it]:
                if any(ch in text for ch in "çğıöşüÇĞİÖŞÜ"):
                    assert i18n.t(text) != text, text
    finally:
        i18n.install("tr")
    apply_theme(app, "dark")
    try:
        seen = {}

        class Page(QWidget):
            title = "Ayarlar"
        Page.__name__ = "SettingsPage"
        monkeypatch.setattr(QDialog, "exec", lambda self: seen.update(css=self.page_help_browser.styleSheet(),
                                                                        text=self.page_help_browser.toPlainText()))
        base.show_page_help(Page())
        assert f"background:{T.c['surface']}" in seen["css"] and "background:#FFFFFF" not in seen["css"]
        assert "Yedek kopyası" in seen["text"]
    finally:
        apply_theme(app, "light")
