# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""UI language (Turkish / English).

Source texts are Turkish. When English is selected, install() wraps Qt's text-taking functions (QLabel, buttons,
titles, tooltips, message boxes, table headers, tabs…): every text is translated from the dictionary (i18n_en*.py).
So the page code works in both languages unchanged; nothing is wrapped in Turkish. A change applies after restart.

Data (product name, machine, unit record, value text of drop-downs) is not translated: in a drop-down only rows whose
value is held separately (userData) are translated; in table cells only exactly matching status words."""
import re
import threading

LANGS = {"tr": "Türkçe", "en": "English"}
KEY = "lang"
LANG = "tr"

_EXACT: dict[str, str] = {}
_DATA_WORDS = {"Kaynak"}             # a cell mostly holds data (e.g. the department name "Kaynak" = welding, not "Source")
_PATTERNS: list[tuple[str, re.Pattern, str]] = []      # (pre-filter, pattern, English template)
_CACHE: dict[str, str] = {}
_MARKS = ("• ", "⚠ ", "✓ ", "✕ ", "· ", "— ", "→ ")
_SENT = re.compile(r"(?<=[.!?;])\s+")
_SEG = re.compile(r"(\s{2,}|\s+·\s+|\s+›|\s+→\s+|(?:<br>)+)")
_BR = re.compile(r"((?:<br>)+)")
_TAG = re.compile(r"(<[^>]+>|(?:&nbsp;)+)")
_NUM = re.compile(r"^([\d.,%+−-]+\s+)(\D.*)$", re.S)
_UNIT = re.compile(r"^([\d.,+−-]+\s+)(\S+)(\s.*)?$", re.S)
UNIT_WORDS = {"adet", "metre", "rulo", "kutu", "takım", "kg", "litre", "gram", "paket", "çift", "ay"}


def saved_lang() -> str:
    try:
        from PyQt6.QtCore import QSettings
        from .config import APP_ORG
        from . import setup_config
        default = setup_config.read()["language"] or "tr"      # the installer's language until one is chosen in Settings
        v = str(QSettings(APP_ORG, "WMS").value(KEY, default) or default)
    except Exception:                                      # noqa: BLE001 — Turkish if the setting cannot be read
        v = "tr"
    return v if v in LANGS else "tr"


def save_lang(lang: str):
    from PyQt6.QtCore import QSettings
    from .config import APP_ORG
    QSettings(APP_ORG, "WMS").setValue(KEY, lang if lang in LANGS else "tr")


def _load():
    from . import i18n_en, i18n_en_ui
    _EXACT.clear()
    _PATTERNS.clear()
    _CACHE.clear()
    for data in (i18n_en.DATA, i18n_en_ui.DATA):
        for line in data.splitlines():
            if " || " not in line:
                continue
            src, dst = (x.strip() for x in line.split(" || ", 1))
            if "{}" not in src:
                _EXACT[src] = dst
                continue
            parts = src.split("{}")
            lit = max(parts, key=len)
            if len(re.sub(r"[^A-Za-zçğıöşüÇĞİÖŞÜ]", "", "".join(parts))) < 3:
                continue                                    # almost-empty patterns like "{} · {}" match everything
            rx = re.compile("^" + "(.*?)".join(re.escape(p) for p in parts) + "$", re.S)
            _PATTERNS.append((lit, rx, dst))
    _PATTERNS.sort(key=lambda p: -len(p[0]))                # the most specific pattern first


def _fill(tpl: str, args: list[str]) -> str:
    seq = iter(range(len(args)))

    def rep(m):
        k = int(m.group(1)) if m.group(1) else next(seq, len(args))
        return args[k] if k < len(args) else ""
    return re.sub(r"\{(\d*)\}", rep, tpl)


def _pattern(s: str, depth: int) -> str | None:
    for lit, rx, dst in _PATTERNS:
        if lit and lit not in s:
            continue
        m = rx.match(s)
        if m and "<br>" not in rx.pattern and any("<br>" in g for g in m.groups()):
            continue                     # a one-line pattern must not swallow the next lines: those are translated line by line
        if m:
            args = [_tr(a, depth + 1) for a in m.groups()]
            return _fill(dst, args)
    return None


_FORCE = threading.local()                  # en(): English whatever the UI language (log file)
_EN_CACHE: dict[str, str] = {}
_EN_SPLIT = re.compile(r"(\s+—\s+|\s+·\s+|:\s+)")
_EN_TAIL = re.compile(r"^(.*\S)(\s+)\(([^()]*)\)$", re.S)
_TR_CH = re.compile("[çğıöşüÇĞİÖŞÜ]")
_EN_HEAD = re.compile(r"^(#\d+\s+)(.+)$", re.S)


def en(s):
    """English text for the log file, whatever the UI language: each part between " | " / " — " is looked up in the
    UI dictionary; names, codes and notes typed by users stay as they are."""
    if not isinstance(s, str) or not s.strip():
        return s
    r = _EN_CACHE.get(s)
    if r is not None:
        return r
    if not _EXACT:
        _load()
    _FORCE.on = True
    try:
        r = " | ".join(_en_part(x) for x in s.split(" | "))      # log fields first: a sentence never spans a " | "
    finally:
        _FORCE.on = False
    if len(_EN_CACHE) > 5000:
        _EN_CACHE.clear()
    _EN_CACHE[s] = r
    return r


def _en_part(s: str) -> str:
    r = _tr(s)
    m = _EN_TAIL.match(s)                                    # "… (web)", "… (sayan operator)"
    if m:                                                    # whole sentence vs. sentence + "(…)": less Turkish wins
        alt = _en_part(m.group(1)) + m.group(2) + "(" + _en_part(m.group(3)) + ")"
        if len(_TR_CH.findall(alt)) < len(_TR_CH.findall(r)) or (r == s and alt != s):
            return alt
    if r != s or not s.strip():
        return r
    m = _EN_HEAD.match(s)                                    # "#5 …"
    if m:
        return m.group(1) + _en_part(m.group(2))
    parts = _EN_SPLIT.split(s)                               # not a known sentence: its pieces ("Marka", "Sayım #3")
    if len(parts) == 1:
        return s
    return "".join(x if i % 2 else _en_part(x) for i, x in enumerate(parts))


def _tr(s: str, depth: int = 0, cells: bool = False) -> str:
    if not s or (LANG == "tr" and not getattr(_FORCE, "on", False)) or depth > 6:
        return s
    hit = _EXACT.get(s)
    if hit is not None:
        return hit
    core = s.strip()
    if not core or not re.search(r"[A-Za-zçğıöşüÇĞİÖŞÜ]", core):
        return s
    lead, trail = s[:len(s) - len(s.lstrip())], s[len(s.rstrip()):]
    hit = _EXACT.get(core)
    if hit is None and core[-1] in ".:…" and core[:-1] in _EXACT:
        hit = _EXACT[core[:-1]]
        hit += "" if hit.endswith(core[-1]) else core[-1]
    if hit is None:
        for mk in _MARKS:
            if core.startswith(mk) and len(core) > len(mk):
                rest = _tr(core[len(mk):], depth + 1, cells)
                if rest != core[len(mk):]:
                    hit = mk + rest
                break
    if hit is None:                                         # "9 products awaiting putaway" (Turkish source) → number + text
        m = _NUM.match(core)
        if m and m.group(2) in _EXACT:
            hit = m.group(1) + _EXACT[m.group(2)]
    if hit is None:                                         # "4 pcs <product name>" → unit only
        m = _UNIT.match(core)
        if m and m.group(2) in UNIT_WORDS and m.group(2) in _EXACT and (cells or m.group(3) is None):
            hit = m.group(1) + _EXACT[m.group(2)] + (m.group(3) or "")
    if hit is None and len(core) > 2 and core[0] == "(" and core[-1] == ")":
        inner = _tr(core[1:-1], depth + 1, cells)
        if inner != core[1:-1]:
            hit = f"({inner})"
    if hit is not None:
        return lead + hit + trail
    if cells:                                               # cell / value: exact match only
        return s
    hit = _pattern(core, depth)
    if hit is not None:
        return lead + hit + trail
    if "<br>" in core:                                      # lines first (the whole sentence may be in the dictionary)
        parts = _BR.split(core)
        new = [p if i % 2 or not p.strip() else _tr(p, depth + 1) for i, p in enumerate(parts)]
        if new != parts:
            return lead + "".join(new) + trail
    if "<" in core and ">" in core or "&nbsp;" in core:      # HTML: each text between tags is translated separately
        parts = _TAG.split(core)
        if len(parts) > 1:
            new = [p if i % 2 or not p.strip() else _tr(p, depth + 1) for i, p in enumerate(parts)]
            if new != parts:
                return lead + "".join(new) + trail
    parts = _SEG.split(core)                                # "Title  (Ctrl+1)", "admin · Administrator", "3  text  ›"
    if len(parts) > 1:
        new = [p if i % 2 else _tr(p, depth + 1) for i, p in enumerate(parts)]
        if new != parts:
            return lead + "".join(new) + trail
    if "\n" in s:
        lines = s.split("\n")
        new = [_tr(x, depth + 1) for x in lines]
        if new != lines:
            return "\n".join(new)
    parts = _SENT.split(core)
    if len(parts) > 1:
        new = [_tr(x, depth + 1) for x in parts]
        if new != parts:
            return lead + " ".join(new) + trail
    m = _UNIT.match(core)                                   # last resort: "4 <unit> <product name>" → "4 pcs <product name>"
    if m and m.group(2) in UNIT_WORDS and m.group(2) in _EXACT:
        return lead + m.group(1) + _EXACT[m.group(2)] + (m.group(3) or "") + trail
    return s


def t(s):
    """Translates the text into the selected language (returned unchanged in Turkish)."""
    if LANG == "tr" or not isinstance(s, str) or not s:
        return s
    r = _CACHE.get(s)
    if r is None:
        r = _tr(s)
        if len(_CACHE) > 20000:
            _CACHE.clear()
        _CACHE[s] = r
    return r


def tc(s):
    """Cell / value text: only exactly matching words (e.g. status) are translated."""
    if LANG == "tr" or not isinstance(s, str) or not s or s in _DATA_WORDS:
        return s
    return _tr(s, cells=True)


def tx(ctx: str, s: str) -> str:
    """Contextual translation: for different meanings of the same Turkish word (e.g. 'tema|Acik' → Light, 'Acik' → Open)."""
    if LANG == "tr":
        return s
    return _EXACT.get(f"{ctx}|{s}") or t(s)


# ---------------------------------------------------------------- Qt wrappers
def _wrap(cls, name, idx=(0,), fn=None, static=False):
    orig = getattr(cls, name, None)
    if orig is None or getattr(orig, "_i18n", False):
        return
    f = fn or t

    def conv(a, k):
        a = list(a)
        for i in (range(len(a)) if idx is None else idx):
            if i < len(a) and isinstance(a[i], str):
                a[i] = f(a[i])
        return a, k

    if static:
        def w(*a, **k):
            a, k = conv(a, k)
            for key in ("caption", "title", "text", "label", "filter"):
                if isinstance(k.get(key), str):
                    k[key] = f(k[key])
            return orig(*a, **k)
        w._i18n = True
        setattr(cls, name, staticmethod(w))
    else:
        def w(self, *a, **k):
            a, k = conv(a, k)
            return orig(self, *a, **k)
        w._i18n = True
        setattr(cls, name, w)


def _combo_add(orig):
    def w(self, *a, **k):
        a = list(a)
        # addItem(text, userData) / addItem(icon, text, userData): the text of a row whose value is held separately is translated
        if len(a) >= 2 and isinstance(a[0], str):
            a[0] = t(a[0])
        elif len(a) >= 3 and isinstance(a[1], str):
            a[1] = t(a[1])
        return orig(self, *a, **k)
    w._i18n = True
    return w


def _qt_turkish() -> bool:
    """Qt's own texts in Turkish: the buttons of the standard dialogs (Tamam / İptal, Evet / Hayır)."""
    from PyQt6.QtCore import QCoreApplication, QLibraryInfo, QTranslator
    app = QCoreApplication.instance()
    if app is None:
        return False
    if app.findChild(QTranslator, "qtbase_tr") is not None:
        return True
    tr = QTranslator(app)
    tr.setObjectName("qtbase_tr")
    if not tr.load("qtbase_tr", QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        tr.setParent(None)
        return False
    return app.installTranslator(tr)


def install(lang: str | None = None):
    """Sets the language; in English wraps Qt's text functions. Called once at app start."""
    global LANG
    LANG = lang or saved_lang()
    if LANG == "tr":
        _qt_turkish()
        return
    _load()
    from PyQt6 import QtGui, QtWidgets as W

    for cls in (W.QLabel, W.QPushButton, W.QCheckBox, W.QRadioButton, W.QGroupBox, W.QMenu, QtGui.QAction,
                W.QMessageBox):
        _wrap(cls, "__init__", idx=None)
    _wrap(W.QTableWidgetItem, "__init__", idx=None, fn=tc)
    _wrap(W.QListWidgetItem, "__init__", idx=None, fn=tc)
    for cls, name in ((W.QLabel, "setText"), (W.QAbstractButton, "setText"), (QtGui.QAction, "setText"),
                      (QtGui.QAction, "setToolTip"), (W.QGroupBox, "setTitle"), (W.QMenu, "setTitle"),
                      (W.QWidget, "setToolTip"), (W.QWidget, "setWindowTitle"), (W.QWidget, "setStatusTip"),
                      (W.QLineEdit, "setPlaceholderText"), (W.QTextEdit, "setPlaceholderText"),
                      (W.QPlainTextEdit, "setPlaceholderText"), (W.QComboBox, "setPlaceholderText"),
                      (W.QMessageBox, "setText"), (W.QMessageBox, "setInformativeText"),
                      (W.QMessageBox, "setDetailedText"), (W.QSystemTrayIcon, "setToolTip"),
                      (W.QProgressDialog, "setLabelText"), (W.QDialogButtonBox, "addButton")):
        _wrap(cls, name)
    _wrap(W.QMessageBox, "addButton")
    _wrap(W.QFormLayout, "addRow")                          # addRow("Label", field): Qt creates the label itself
    _wrap(W.QFormLayout, "insertRow", idx=(1,))
    for cls in (W.QSpinBox, W.QDoubleSpinBox):              # unit suffixes such as " pcs", " days without movement"
        _wrap(cls, "setSuffix")
        _wrap(cls, "setPrefix")
        _wrap(cls, "setSpecialValueText")
    _wrap(W.QDateEdit, "setSpecialValueText")               # "no expiry"
    _wrap(W.QTabWidget, "setTabText", idx=(1,))
    _wrap(W.QTabWidget, "setTabToolTip", idx=(1,))
    _wrap(W.QTabWidget, "addTab", idx=(1, 2))
    _wrap(W.QTabWidget, "insertTab", idx=(2, 3))
    _wrap(W.QTabBar, "addTab", idx=(0, 1))
    _wrap(W.QTabBar, "setTabText", idx=(1,))
    _wrap(W.QMenu, "addAction", idx=(0, 1))
    _wrap(W.QMenu, "addMenu", idx=(0, 1))
    _wrap(W.QMenu, "addSection", idx=(0, 1))
    _wrap(W.QToolBar, "addAction", idx=(0, 1))
    _wrap(W.QSystemTrayIcon, "showMessage", idx=(0, 1))
    _wrap(W.QListWidget, "addItem", fn=tc)
    for name in ("setHorizontalHeaderLabels", "setVerticalHeaderLabels"):
        orig = getattr(W.QTableWidget, name)

        def hdr(self, labels, _o=orig):
            return _o(self, [t(x) for x in labels])
        hdr._i18n = True
        setattr(W.QTableWidget, name, hdr)
    orig_tree = W.QTreeWidget.setHeaderLabels
    setattr(W.QTreeWidget, "setHeaderLabels", lambda self, labels, _o=orig_tree: _o(self, [t(x) for x in labels]))
    W.QComboBox.addItem = _combo_add(W.QComboBox.addItem)
    for name in ("information", "warning", "critical", "question", "about"):
        _wrap(W.QMessageBox, name, idx=(1, 2), static=True)
    for name in ("getText", "getItem", "getInt", "getDouble", "getMultiLineText"):
        _wrap(W.QInputDialog, name, idx=(1, 2), static=True)
    for name in ("getSaveFileName", "getOpenFileName", "getOpenFileNames"):
        _wrap(W.QFileDialog, name, idx=(1, 3), static=True)
    _wrap(W.QFileDialog, "getExistingDirectory", idx=(1,), static=True)
    _wrap(QtGui.QPainter, "drawText", idx=None)
