# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Theme system: light / dark colour palettes and the global QSS."""
import re
import sys
import tempfile
from functools import lru_cache
from pathlib import Path
from PyQt6.QtCore import QObject, QSettings, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFontDatabase, QGuiApplication, QPalette

# Windows themes use a selectable accent on stable window surfaces.
# Sidebar tokens: sidebar (pane background), sidebar_hover, nav_active (selected item background), nav_active_text,
# nav_indicator (accent bar of the selected item), sidebar_text (items), sidebar_strong (brand / user name),
# sidebar_section (section headings).
LIGHT = dict(
    name="light", bg="#F0F2F5", surface="#FFFFFF", surface2="#F7F8FA", border="#D4DCE5", border2="#ADB9C7",
    chrome="#FCFDFE", text="#192332", muted="#46576B", faint="#5B6B7F",
    primary="#005FB8", primary_hover="#196EBF", primary_soft="#DCEBF8",
    success="#176B39", success_soft="#E5F3E9", warning="#815014", warning_soft="#FFF2D7",
    danger="#C42B1C", danger_soft="#FDE7E9", sidebar="#F6F8FB", sidebar_hover="#E8EDF4", sidebar_text="#33445A",
    sidebar_strong="#192332", sidebar_section="#50627A", nav_active="#DCEBF8", nav_active_text="#192332",
    nav_indicator="#005FB8", on_primary="#FFFFFF",
    grid="#E0E6ED", shadow="#152438",
    chart=["#2465A6", "#087C72", "#A56713", "#8156A9", "#A8475C", "#527B39", "#5A6A7D"],
)
DARK = dict(
    name="dark",
    bg="#1B1B1B", surface="#282828", surface2="#303030", border="#414141", border2="#595959",
    chrome="#242424", text="#F4F4F4", muted="#CCCCCC", faint="#ABABAB",
    primary="#DADADA", primary_hover="#EEEEEE", primary_soft="#3E3E3E",
    success="#95D5A4", success_soft="#24372B", warning="#FFD27A", warning_soft="#3B2E1D",
    danger="#FFA1AB", danger_soft="#3D2629", sidebar="#212121", sidebar_hover="#303030", sidebar_text="#DBDBDB",
    sidebar_strong="#F5F5F5", sidebar_section="#AAAAAA", nav_active="#393939", nav_active_text="#F5F5F5",
    nav_indicator="#DADADA", on_primary="#000000",
    grid="#3B3B3B", shadow="#000000",
    chart=["#83B6F2", "#69C3B5", "#E1B46E", "#C0A1E7", "#E497AA", "#A6C785", "#A6AFBF"],
)
LIGHT["dark"], DARK["dark"] = False, True

# Preset themes use their own color schemes.
PRESETS = {
    "office": dict(
        name="office", dark=False, fixed_accent=True,
        bg="#F3F2F1", surface="#FFFFFF", surface2="#FAF9F8", border="#E1DFDD", border2="#C8C6C4",
        text="#201F1E", muted="#605E5C", faint="#A19F9D", primary="#2B579A", primary_hover="#1E3F73",
        primary_soft="#DEE9F7", success="#107C10", success_soft="#DFF6DD", warning="#8A5A00", warning_soft="#FFF4CE",
        danger="#A4262C", danger_soft="#FDE7E9", sidebar="#2B579A", sidebar_hover="#3A68AD", sidebar_text="#E3ECF8",
        sidebar_strong="#FFFFFF", sidebar_section="#B5CBEA", nav_active="#FFFFFF", nav_active_text="#2B579A",
        nav_indicator="#2B579A", grid="#EDEBE9", shadow="#000000",
        chart=["#2B579A", "#217346", "#C43E1C", "#7719AA", "#0078D4", "#CA5010", "#038387"]),
    "vs_light": dict(
        name="vs_light", dark=False, fixed_accent=True,
        bg="#EEEEF2", surface="#FFFFFF", surface2="#F5F5F5", border="#CCCEDB", border2="#B7B9C5",
        text="#1E1E1E", muted="#5F6168", faint="#9A9CA5", primary="#007ACC", primary_hover="#0062A3",
        primary_soft="#E3F1FB", success="#388A34", success_soft="#E3F2E1", warning="#8F6600", warning_soft="#FFF5D9",
        danger="#C51100", danger_soft="#FDE4E1", sidebar="#2D2D30", sidebar_hover="#3F3F46", sidebar_text="#C8C8C8",
        sidebar_strong="#FFFFFF", sidebar_section="#8A8A8F", nav_active="#3F3F46", nav_active_text="#FFFFFF",
        nav_indicator="#007ACC", grid="#EEEEF2", shadow="#000000",
        chart=["#007ACC", "#388A34", "#BF8803", "#E51400", "#68217A", "#1BA1E2", "#00B294"]),
    "vs_dark": dict(
        name="vs_dark", dark=True, fixed_accent=True,
        bg="#1E1E1E", surface="#252526", surface2="#2D2D30", border="#3F3F46", border2="#4B4B52",
        text="#F1F1F1", muted="#A0A0A0", faint="#6E6E6E", primary="#3794FF", primary_hover="#5AA9FF",
        primary_soft="#0B3756", success="#4EC9B0", success_soft="#14332E", warning="#E2C08D", warning_soft="#3A3222",
        danger="#F48771", danger_soft="#4B1818", sidebar="#333337", sidebar_hover="#3E3E42", sidebar_text="#C5C5C5",
        sidebar_strong="#FFFFFF", sidebar_section="#8C8C8C", nav_active="#094771", nav_active_text="#FFFFFF",
        nav_indicator="#3794FF", grid="#2D2D30", shadow="#000000",
        chart=["#569CD6", "#4EC9B0", "#DCDCAA", "#CE9178", "#C586C0", "#9CDCFE", "#B5CEA8"]),
}
THEMES = [("light", "Windows Açık"), ("dark", "Windows Koyu"), ("office", "Office"),
          ("vs_light", "Visual Studio Açık"), ("vs_dark", "Visual Studio Koyu")]
THEME_CHOICES = [("system", "Sistem teması"), *THEMES]
COUNTERPART = {"light": "dark", "dark": "light", "vs_light": "vs_dark", "vs_dark": "vs_light", "office": "vs_dark"}

# Keys are stored in user settings — do not rename them.
# Each entry has a label and the primary colors for light and dark surfaces.
ACCENTS = {
    "neutral": ("Nötr gri", "#545454", "#DADADA"),
    "mavi": ("Mavi", "#005FB8", "#73C6FF"),
    "turkuaz": ("Turkuaz", "#00787A", "#51D2CF"),
    "mor": ("Mor", "#744DA9", "#C9AFFF"),
    "yesil": ("Yeşil", "#0F7B0F", "#8BD978"),
    "turuncu": ("Turuncu", "#C04F00", "#FFAC75"),
}
DEFAULT_ACCENTS = {"light": "mavi", "dark": "neutral"}

# Preserve the light theme's existing hover and selection colours.
LIGHT_ACCENT_STATES = {
    "neutral": ("#646464", "#E9E9E9"),
    "mavi": ("#196EBF", "#DCEBF8"),
    "turkuaz": ("#0E8587", "#D9F0F0"),
    "mor": ("#8158B8", "#EEE7F7"),
    "yesil": ("#1E8A1E", "#DFF6DD"),
    "turuncu": ("#CC5F12", "#FCEADB"),
}
DESIGN_SIZES = {"control_radius": "8px", "card_radius": "14px", "popup_radius": "12px", "toolbar_radius": "10px"}

QSS = """
QWidget { color: @text; }
QMainWindow, QDialog { background: @bg; }
QWidget#page, QWidget#scrollBody { background: @bg; }
QScrollArea { border: none; background: @bg; }
QToolTip { background: @surface; color: @text; border: 1px solid @border2; padding: 6px 8px; border-radius: @control_radius; }

#sidebar { background: @sidebar; border-right: 1px solid @border; }
#sidebar QLabel { color: @sidebar_text; background: transparent; }
#brandTitle { color: @sidebar_strong; font-size: 15px; font-weight: 700; }
#brandSub { color: @sidebar_section; font-size: 11px; }
QPushButton[nav="true"] { text-align: left; padding: 3px 12px; min-height: 22px; border: none; border-left: 3px solid transparent; border-radius: @control_radius; color: @sidebar_text; background: transparent; font-weight: 500; }
QPushButton[nav="true"]:hover { background: @sidebar_hover; color: @sidebar_strong; }
QPushButton[nav="true"][active="true"] { background: @nav_active; color: @nav_active_text; font-weight: 600; border-left: 3px solid @nav_indicator; }
#navScroll, #navBody { background: transparent; border: none; }
#navScroll QScrollBar:vertical { width: 6px; }
#sidebar QToolButton#navSection { color: @sidebar_section; background: transparent; border: 1px solid transparent; border-radius: 5px;
    font-size: 10px; font-weight: 700; letter-spacing: 1px; padding: 5px 10px; text-align: left; }
#sidebar QToolButton#navSection:hover { background: @sidebar_hover; color: @sidebar_strong; }
#sidebar QToolButton#navSection:focus { border: 1px solid @focus; }
#sidebar QLabel#navBadge { background: @primary; color: @on_primary; border-radius: 10px; font-size: 11px; font-weight: 700; padding: 0px 4px; }
#userChip { background: @sidebar_hover; border-radius: @popup_radius; }
#userChip QLabel { color: @sidebar_strong; background: transparent; }
#userRole { color: @sidebar_section; font-size: 11px; }

#topbar { background: @chrome; border-bottom: 1px solid @border; }
#pageHeader { border-bottom: 1px solid @border; }
#card { background: @surface; border: 1px solid @border; border-radius: @card_radius; }
#chatBubble { background: @surface2; border: 1px solid @border; border-radius: @card_radius; }
#chatBubble[own="true"] { background: @primary_soft; }
#chatBubble QLabel { background: transparent; border: 0; }
QPushButton[chatChannel="true"] { text-align: left; }
QListWidget#chatPeople { background: transparent; border: 0; }
QListWidget#chatPeople::item { padding: 3px 6px; }
#partQuantity { background: @surface2; border-radius: 6px; }
#partQuantity[inStock="true"] { background: @primary_soft; }
#card[alertTone="danger"] { border-top: 2px solid @danger; }
#card[alertTone="warning"] { border-top: 2px solid @warning; }
#card[clickable="true"]:hover { background: @surface2; border-color: @primary; }
#card[clickable="true"]:focus { border-color: @focus; }
#dashRow { background: @surface2; border: 1px solid @border; border-radius: 8px; }
#dashRow[clickable="true"]:hover { background: @primary_soft; border-color: @primary; }
#dashEmpty { background: @surface2; border: 1px dashed @border2; border-radius: 8px; }
#cardTitle { font-size: 15px; font-weight: 600; background: transparent; }
QLabel { background: transparent; }
QLabel[muted="true"] { color: @muted; }
QLabel[h1="true"] { font-size: 25px; font-weight: 700; }
QLabel[h2="true"] { font-size: 15px; font-weight: 600; }
QLabel[kpi="true"] { font-size: 26px; font-weight: 600; }
QLabel[error="true"] { color: @danger; }
QLabel#loginErr { background: @danger_soft; color: @danger; border: 1px solid @danger; border-left: 3px solid @danger; border-radius: 6px; padding: 8px 12px; font-weight: 500; }
QLabel#reportTotals { background: @surface2; border: 1px solid @border2; border-radius: 6px; padding: 8px 12px; font-weight: 600; color: @text; }
#reportGuide { background: @surface2; border: 1px solid @border2; border-left: 3px solid @primary; border-radius: 8px; }

QPushButton { background: @surface; border: 1px solid @border2; border-radius: @control_radius; padding: 7px 14px; font-weight: 500; }
QPushButton:hover { background: @control_hover; border-color: @faint; }
QPushButton:focus { border-color: @focus; }
QPushButton:pressed { background: @grid; color: @muted; }
QPushButton:disabled { color: @faint; background: @surface2; border-color: @border; }
QPushButton[variant="primary"] { background: @primary; color: @on_primary; border: 1px solid @primary; font-weight: 600; }
QPushButton[variant="primary"]:hover { background: @primary_hover; border-color: @primary_hover; }
QPushButton[variant="primary"]:pressed { background: @primary_hover; color: @on_primary; }
QPushButton[variant="primary"]:disabled { background: @surface2; border-color: @border2; color: @disabled_text; }
QPushButton[variant="danger"] { background: @danger_soft; color: @danger; border: 1px solid @danger_soft; font-weight: 600; }
QPushButton[variant="danger"]:hover { background: @danger_soft; border-color: @danger; }
QPushButton[variant="ghost"] { background: transparent; border: none; color: @muted; }
QPushButton[variant="ghost"]:hover { background: @grid; color: @text; }
QPushButton[variant="link"] { background: transparent; border: none; color: @primary; padding: 2px 4px; font-weight: 600; }
QPushButton[variant="link"]:hover { color: @primary_hover; text-decoration: underline; }
QPushButton[seg="true"] { background: @surface; border: 1px solid @border2; border-radius: @control_radius; padding: 7px 14px; color: @muted; font-weight: 500; }
QPushButton[seg="true"]:hover { background: @surface2; color: @text; }
QPushButton[seg="true"]:checked { background: @primary_soft; border: 1px solid @primary; color: @text; font-weight: 600; }
QPushButton[seg="true"][group="true"] { padding: 8px 18px; font-weight: 600; }
QPushButton[seg="true"][group="true"]:checked { background: @primary; border: 1px solid @primary; color: @on_primary; }
QPushButton[variant="primary"]:focus:enabled, QPushButton[seg="true"][group="true"]:checked:focus {
    border: 2px solid @on_primary; padding: 6px 13px; }
QPushButton[nav="true"]:focus { border-bottom: 1px solid @focus; }
QPushButton[variant="ghost"]:focus, QPushButton[variant="link"]:focus { background: @primary_soft; }
QPushButton[variant="danger"]:focus, QPushButton[seg="true"]:focus { border-color: @focus; }

QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QPlainTextEdit, QTextEdit {
    background: @surface; border: 1px solid @border2; border-bottom: 1px solid @faint; border-radius: @control_radius; padding: 7px 10px; selection-background-color: @primary; selection-color: @on_primary; }
QLineEdit:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover, QDateEdit:hover, QPlainTextEdit:hover { background: @control_hover; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QPlainTextEdit:focus, QTextEdit:focus {
    background: @surface; border: 1px solid @border2; border-bottom: 2px solid @primary; padding-bottom: 6px; }
QSpinBox QLineEdit, QDoubleSpinBox QLineEdit, QComboBox QLineEdit, QDateEdit QLineEdit { border: none; background: transparent; padding: 0px 0px 0px 4px; }
QSpinBox QLineEdit, QDoubleSpinBox QLineEdit { padding-left: 8px; }      /* the box's own padding does not reach its editor */
QDateEdit { padding-right: 4px; min-width: 118px; }      /* the whole date stays visible (24.10.2026) */
QDateEdit::drop-down { border: none; width: 26px; subcontrol-origin: padding; subcontrol-position: center right; }
QDateEdit::down-arrow { image: url(@chevron); width: 12px; height: 12px; }
QSpinBox, QDoubleSpinBox { color: @text; padding-right: 10px; }
QDoubleSpinBox[countBox="true"][editing="false"],
QDoubleSpinBox[countBox="true"][editing="false"]:hover { background: @surface; }
QDoubleSpinBox[countBox="true"][counted="true"][editing="false"],
QDoubleSpinBox[countBox="true"][counted="true"][editing="false"]:hover { background: @surface; border-color: @success; border-bottom: 2px solid @success; font-weight: 600; }
QDoubleSpinBox[countBox="true"][counted="false"][editing="false"],
QDoubleSpinBox[countBox="true"][counted="false"][editing="false"]:hover { background: @surface; color: @muted; }
QDoubleSpinBox[countBox="true"][editing="true"],
QDoubleSpinBox[countBox="true"][editing="true"]:focus { background: @surface; color: @text; border: 1px solid @primary; border-bottom: 2px solid @primary; padding-bottom: 6px; font-weight: 600; }
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button { width: 0px; border: none; }
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QDateEdit:disabled,
QPlainTextEdit:disabled, QTextEdit:disabled { background: @surface2; color: @disabled_text; border-bottom: 1px solid @border2; }
QLineEdit[search="true"] { padding-left: 34px; background-position: left center; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { image: url(@chevron); width: 12px; height: 12px; }
QComboBox QAbstractItemView { background: @surface; border: 1px solid @border2; border-radius: @popup_radius; selection-background-color: @primary_soft; selection-color: @text; padding: 4px; outline: 0; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 4px; border: 1px solid @faint; background: @surface; }
QCheckBox::indicator:hover { background: @surface2; }
QCheckBox::indicator:checked { background: @primary; border: 1px solid @primary; image: url(@check); }
QCheckBox:focus { background: @primary_soft; border-radius: 4px; }

QTableWidget, QListWidget { background: @surface; border: 1px solid @border; border-radius: @toolbar_radius; gridline-color: transparent;
    alternate-background-color: @surface2; selection-background-color: @primary_soft; selection-color: @text; outline: 0; }
QTableWidget::item { padding: 4px 10px; border-bottom: 1px solid @grid; }
QLabel#partCardPhoto { background: @surface2; border-radius: 6px; }
QTableWidget::item:hover { background: @surface2; }
QTableWidget#countTable::item:hover { background: transparent; }
QTableWidget::item:selected { background: @selection; color: @text; border-bottom: 1px solid @selection_edge; }
QListWidget::item { padding: 8px 10px; border-radius: 6px; }
QListWidget::item:hover { background: @surface2; }
QListWidget::item:selected { background: @selection; color: @text; }
QTableWidget:focus, QListWidget:focus { border-color: @focus; }
QHeaderView { background: transparent; }
QHeaderView::section { background: @surface2; color: @text; border: none; border-bottom: 1px solid @border2; padding: 10px 12px; font-weight: 700; font-size: 12px; }
QHeaderView::section:hover { background: @grid; }
QTableCornerButton::section { background: @surface; border: none; }

QScrollBar:vertical { background: @bg; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: @border2; border-radius: 4px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: @faint; }
QScrollBar:horizontal { background: @bg; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: @border2; border-radius: 4px; min-width: 30px; }
QScrollBar::handle:horizontal:hover { background: @faint; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QProgressBar { background: @grid; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; text-align: center; color: transparent; }
QProgressBar::chunk { border-radius: 3px; background: @primary; }
QMenu { background: @surface; border: 1px solid @border2; border-radius: @popup_radius; padding: 4px; }
QMenu::item { padding: 7px 18px; border-radius: 4px; }
QMenu::item:selected { background: @grid; color: @text; }
QMenu::separator { height: 1px; background: @border; margin: 4px 6px; }
QTabWidget::pane { border: none; }
QTabBar::tab { background: transparent; color: @muted; padding: 8px 16px; border: none; border-bottom: 2px solid transparent; font-weight: 600; border-radius: 6px 6px 0 0; }
QTabBar::tab:hover { color: @text; background: @surface2; }
QTabBar::tab:selected { color: @text; border-bottom: 3px solid @primary; }
QListWidget#settingsNav { background: @surface; border: 1px solid @border; padding: 5px; }
QListWidget#settingsNav[flat="true"] { background: transparent; border: none; padding: 0px; }
QListWidget#settingsNav::item { padding: 8px 12px; margin: 1px 0px; border-radius: 6px; border-left: 3px solid transparent; color: @text; }
QListWidget#settingsNav::item:hover { background: @grid; color: @text; }
QListWidget#settingsNav::item:selected { background: @grid; color: @text; font-weight: 700; border-left: 3px solid @primary; }
#aboutHero, #productHero { background: @surface; border: 1px solid @border; border-radius: @card_radius; }
#photoSlot { background: @surface2; border: 1px dashed @border2; border-radius: 8px; }
#photoSlot[filled="true"] { background: @surface2; border: 1px solid @border2; }
#photoSlot[filled="true"]:hover { border-color: @primary; }
#heroThumb { background: @surface2; border: 1px solid @border2; border-radius: 10px; }
#heroThumb[filled="true"]:hover { border-color: @primary; }
QFrame#divider { background: @grid; border: none; }
QLabel#appName { font-size: 24px; font-weight: 700; }
QLabel#chip { background: @primary_soft; color: @text; border-radius: 6px; padding: 3px 10px; font-weight: 600; font-size: 12px; }
QDialog QLabel[muted="true"] { color: @muted; }
QGroupBox { border: 1px solid @border; border-radius: 8px; margin-top: 14px; padding: 16px 12px 12px 12px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 6px; color: @muted; }
"""

BASE_FONT_FAMILIES = ["Segoe UI Variable Text", "Segoe UI", "Inter", "SF Pro Text", "Noto Sans", "Helvetica Neue",
                      "DejaVu Sans"]


class _Theme(QObject):
    changed = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.c = dict(LIGHT)
        self.preference = "light"

    @property
    def name(self) -> str:
        return self.c["name"]

    @property
    def is_dark(self) -> bool:
        return bool(self.c.get("dark", self.c["name"] == "dark"))

    def tone(self, tone: str) -> tuple[str, str]:
        """(text colour, background colour)"""
        c = self.c
        return {"success": (c["success"], c["success_soft"]), "warning": (c["warning"], c["warning_soft"]),
                "danger": (c["danger"], c["danger_soft"]), "primary": (c["primary"], c["primary_soft"]),
                "muted": (c["muted"], c["grid"])}.get(tone, (c["text"], c["surface2"]))


T = _Theme()


@lru_cache(maxsize=32)
def _asset(name: str, svg: str) -> str:
    d = Path(tempfile.gettempdir()) / "wms_assets"
    d.mkdir(exist_ok=True)
    p = d / name
    p.write_text(svg, encoding="utf-8")
    return p.as_posix()


def build_qss(c: dict, body_points: float = 10.5) -> str:
    chevron = _asset(f"chevron_{c['name']}.svg",
                     f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{c["muted"]}" '
                     'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>')
    ink = c["on_primary"]
    check = _asset(f"check_{ink[1:]}.svg", f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{ink}" '
                                'stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>')
    tokens = {**DESIGN_SIZES, **{k: v for k, v in c.items() if isinstance(v, str) and k not in ("accent", "name")}, "chevron": chevron,
              "check": check}
    # Typography uses the same body-size preference across navigation, headings and tables.
    out = re.sub(r"font-size: (\d+)px", lambda m: f"font-size: {int(m[1]) * body_points / 14:.2f}pt", QSS)
    for k in sorted(tokens, key=len, reverse=True):
        out = out.replace("@" + k, tokens[k])
    return out


def _polish_style(app):
    """Wraps the platform style once: small fixes the style sheet cannot do (a spin box's padding never reaches its
    editor, so the number would touch the left border)."""
    from PyQt6.QtWidgets import QAbstractSpinBox, QProxyStyle, QStyleFactory

    class _Polish(QProxyStyle):
        def polish(self, obj):
            if isinstance(obj, QAbstractSpinBox) and obj.lineEdit() is not None:
                obj.lineEdit().setTextMargins(8, 0, 0, 0)
            return super().polish(obj)

    if not getattr(app, "_wms_polish", False):
        base = QStyleFactory.create(app.style().name())
        app.setStyle(_Polish(base) if base is not None else _Polish())
        app._wms_polish = True


def apply_theme(app, name: str = "light", accent: str | None = None):
    """Resolve the theme and use the saved accent for its light or dark palette."""
    _polish_style(app)
    name = name if name in dict(THEME_CHOICES) else "light"
    hints = app.styleHints()
    T.preference = name
    if hasattr(hints, "colorSchemeChanged") and not getattr(app, "_wms_system_theme", False):
        hints.colorSchemeChanged.connect(lambda _: apply_theme(app, "system")
                                         if T.preference == "system" else None)
        app._wms_system_theme = True
    if name == "system":
        scheme = getattr(hints, "colorScheme", None)
        name = "dark" if scheme is not None and scheme() == Qt.ColorScheme.Dark else "light"
    if accent is None and name in DEFAULT_ACCENTS:
        from ..config import APP_ORG
        accent = str(QSettings(APP_ORG, "WMS").value(accent_setting(name), DEFAULT_ACCENTS[name]))
    T.c = palette_for(name, accent)
    f = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    f.setFamilies(BASE_FONT_FAMILIES)
    f.setPointSizeF(max(10.5, f.pointSizeF()))
    app.setFont(f)
    app.setPalette(_qt_palette(T.c))
    app.setStyleSheet(build_qss(T.c, f.pointSizeF()))
    T.changed.emit()


def apply_window_frame(window, palette: dict):
    """Match a native Windows 11 caption to the app chrome."""
    if (sys.platform != "win32" or sys.getwindowsversion().build < 22000
            or QGuiApplication.platformName() != "windows" or window.windowHandle() is None):
        return

    from ctypes import POINTER, byref, sizeof, windll
    from ctypes.wintypes import DWORD, HWND, LONG

    def color_ref(name):
        color = QColor(name)
        return color.red() | (color.green() << 8) | (color.blue() << 16)

    try:
        set_attribute = windll.dwmapi.DwmSetWindowAttribute
    except (AttributeError, OSError):
        return
    set_attribute.argtypes = (HWND, DWORD, POINTER(DWORD), DWORD)
    set_attribute.restype = LONG
    handle = int(window.winId())
    immersive_dark_mode, caption_color, text_color = 20, 35, 36  # DWMWINDOWATTRIBUTE
    value = DWORD(bool(palette["dark"]))
    set_attribute(handle, immersive_dark_mode, byref(value), sizeof(value))
    value = DWORD(color_ref(palette["chrome"]))
    if set_attribute(handle, caption_color, byref(value), sizeof(value)) == 0:
        value = DWORD(color_ref(palette["text"]))
        set_attribute(handle, text_color, byref(value), sizeof(value))


def accent_setting(name: str) -> str:
    return "accent_dark" if name == "dark" else "accent"


def palette_for(name: str, accent: str | None = None) -> dict:
    """Shared accessible palette for native and web controls."""
    c = dict(PRESETS[name] if name in PRESETS else DARK if name == "dark" else LIGHT)
    accent = accent if accent in ACCENTS else DEFAULT_ACCENTS.get(name, DEFAULT_ACCENTS["light"])
    if name == "light":
        c["primary"] = ACCENTS[accent][1]
        c["primary_hover"], c["primary_soft"] = LIGHT_ACCENT_STATES[accent]
    elif name == "dark" and accent != "neutral":
        c["primary"] = ACCENTS[accent][2]
        c["primary_hover"] = _mix(c["primary"], "#FFFFFF", 0.25)
        c["primary_soft"] = _mix(c["surface2"], c["primary"], 0.15)
    c["accent"] = accent
    _desktop_colors(c)
    c.setdefault("nav_active", c["primary"])
    c.setdefault("nav_active_text", on_color(c["nav_active"]))
    c["nav_indicator"] = c["primary"] if name in ("light", "dark") else c.get("nav_indicator", c["primary"])
    if name in ("light", "dark"):
        c["nav_active"] = _mix(c["sidebar"], c["primary"], 0.15 if c["dark"] else 0.12)
        c["nav_active_text"] = _readable(c["text"], on_color(c["nav_active"]), (c["nav_active"],), 4.5)
    c.setdefault("sidebar_section", c["sidebar_text"])
    c.setdefault("sidebar_strong", "#FFFFFF")
    return c


def _luminance(hex_: str) -> float:
    c = QColor(hex_)

    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(c.red()) + 0.7152 * lin(c.green()) + 0.0722 * lin(c.blue())


def contrast(a: str, b: str) -> float:
    low, high = sorted((_luminance(a), _luminance(b)))
    return (high + 0.05) / (low + 0.05)


def on_color(hex_: str) -> str:
    """Default foreground for the generated web palette."""
    return "#0B1220" if _luminance(hex_) > 0.35 else "#FFFFFF"


def _mix(a: str, b: str, fraction: float) -> str:
    start, end = QColor(a), QColor(b)
    return QColor(*(round(x + (y - x) * fraction) for x, y in zip(start.getRgb()[:3], end.getRgb()[:3]))).name()


def _readable(color: str, toward: str, backgrounds: tuple[str, ...], minimum: float) -> str:
    for percent in range(0, 101, 2):
        candidate = _mix(color, toward, percent / 100)
        if all(contrast(candidate, background) >= minimum for background in backgrounds):
            return candidate
    return toward


def _desktop_colors(c: dict):
    surfaces = (c["bg"], c["surface"], c["surface2"])
    for key in ("muted", "faint", "primary"):
        c[key] = _readable(c[key], c["text"], surfaces, 4.5)
    c["on_primary"] = max(("#000000", "#FFFFFF"), key=lambda ink: contrast(ink, c["primary"]))
    c["primary_hover"] = _readable(c["primary_hover"], c["primary"], (c["on_primary"],), 4.5)
    for key in ("success", "warning", "danger"):
        c[key] = _readable(c[key], c["text"], (*surfaces, c[key + "_soft"]), 4.5)
    c["focus"] = c["primary"]
    c["selection"] = _mix(c["surface"], c["primary"], 0.21)
    c["selection_edge"] = _mix(c["surface"], c["primary"], 0.50)
    c["disabled_text"] = _readable(c["faint"], c["text"], (c["surface2"],), 4.5)
    c.setdefault("chrome", _mix(c["surface2"], c["surface"], 0.45))
    c["control_hover"] = _mix(c["surface"], c["primary"], 0.07)
    c["on_danger"] = max(("#000000", "#FFFFFF"), key=lambda ink: contrast(ink, c["danger"]))


def _qt_palette(c: dict) -> QPalette:
    """Native controls and scroll viewports follow the same colours as the styled widgets."""
    roles = QPalette.ColorRole
    palette = QPalette()
    for role, key in (
        (roles.Window, "bg"), (roles.WindowText, "text"), (roles.Base, "surface"),
        (roles.AlternateBase, "surface2"), (roles.Text, "text"), (roles.Button, "surface"),
        (roles.ButtonText, "text"), (roles.PlaceholderText, "faint"), (roles.Link, "primary"),
        (roles.Highlight, "selection"), (roles.HighlightedText, "text"),
        (roles.ToolTipBase, "surface"), (roles.ToolTipText, "text"),
    ):
        palette.setColor(role, QColor(c[key]))
    for role in (roles.WindowText, roles.Text, roles.ButtonText, roles.PlaceholderText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(c["disabled_text"]))
    return palette


def scale_font(f, k: float):
    """Scales the font by a factor k. When the style sheet gives a pixel size, pointSizeF() returns -1; then the pixel
    size is scaled (no negative point-size warning / invisible text). Returns the modified copy."""
    from PyQt6.QtGui import QFont
    f = QFont(f)
    if f.pointSizeF() > 0:
        f.setPointSizeF(max(1.0, f.pointSizeF() * k))
    elif f.pixelSize() > 0:
        f.setPixelSize(max(1, round(f.pixelSize() * k)))
    return f


def qcolor(hex_: str, alpha: int = 255) -> QColor:
    c = QColor(hex_)
    c.setAlpha(alpha)
    return c
