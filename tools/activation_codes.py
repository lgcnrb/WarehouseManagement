# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Activation code tool (VENDOR side — never given to customers).

    python tools/activation_codes.py                              window: device code + customer name → activation code
    python tools/activation_codes.py 7KQ4M-2XHTA "Company Name"   command line: prints the code
    (or tools\\Cihaz Kodu.bat, or the packaged "License Generator.exe" in the vendor folder)

    python tools/activation_codes.py --keygen                     creates the private license key (only once; never
                                                                  touches an existing one)

The customer sees the device code in the window shown at first start (or Settings → About → Device lock) and sends
it to you; you copy the generated code (WMS3-…) and send it back, the customer pastes it into the same window. The
customer name is inside the code and signed: the app shows it as 'Licensed to'. Issued codes are written to
<vendor folder>\\devices.json (old records are never deleted; see tools/vendor_paths.py).

The code is signed with the private license key (Ed25519): <vendor folder>\\license_signing.key.
BACK THIS FILE UP and never share it. If it is lost no codes can be made for new computers (issued codes keep
working); if it leaks, someone else can make codes. The public key is in wms/license.py (LICENSE_PUBKEY)."""
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    import wms_loader
    wms_loader.prefer_pure_sqlalchemy()
except ImportError:
    pass
from wms import ed25519  # noqa: E402
from wms import license as lic  # noqa: E402

import vendor_paths  # noqa: E402  (tools/ is on sys.path when run as a script; tests insert it)

# One vendor folder next to the project (outside the repository); WMS_LISANS_DIR still overrides the folder.
if os.environ.get("WMS_LISANS_DIR"):
    DIR = Path(os.environ["WMS_LISANS_DIR"])
    LOG_FILE, KEY_FILE = DIR / "devices.json", DIR / "license_signing.key"
else:
    LOG_FILE, KEY_FILE = vendor_paths.find("devices.json"), vendor_paths.find("license_signing.key")
    DIR = KEY_FILE.parent


def load_seed() -> bytes:
    """Private key; error if it does not match the public key in the app (a code made with a wrong key would not open)."""
    if not KEY_FILE.is_file():
        raise ValueError(f"Private licence key not found: {KEY_FILE}\n"
                         "Keep this program in the vendor folder next to license_signing.key "
                         "(to create a key: python tools/activation_codes.py --keygen)")
    try:
        seed = bytes.fromhex(KEY_FILE.read_text(encoding="ascii").strip())
    except ValueError:
        seed = b""
    if len(seed) != 32:
        raise ValueError(f"Private licence key is damaged: {KEY_FILE}")
    if ed25519.public_key(seed).hex() != lic.LICENSE_PUBKEY:
        raise ValueError("The private licence key does not match the public key in the app (wms/license.py "
                         "LICENSE_PUBKEY).\nA code made with this key would NOT open the app; use the right key file.")
    return seed


def keygen() -> str:
    """Creates the key if missing (never overwrites); returns the public key."""
    if not KEY_FILE.exists():
        DIR.mkdir(parents=True, exist_ok=True)
        with open(KEY_FILE, "x", encoding="ascii") as f:          # 'x': an existing file is never overwritten
            f.write(os.urandom(32).hex())
    return ed25519.public_key(bytes.fromhex(KEY_FILE.read_text(encoding="ascii").strip())).hex()


def activation_code(device: str, customer: str) -> str:
    """Vendor side: signed activation code for a device + customer name (WMS3-…). ValueError on wrong input."""
    customer = lic.norm_customer(customer)
    code = lic.format_code(ed25519.sign(load_seed(), lic.message(device, customer)), customer)
    found = lic.verify(code, device)                               # self-check (exactly what the app does)
    if found is None or found["customer"] != customer:
        raise ValueError("The generated code could not be verified")
    return code


def records() -> list[dict]:
    try:
        rows = json.loads(LOG_FILE.read_text(encoding="utf-8"))
        return rows if isinstance(rows, list) else []
    except (OSError, ValueError):
        return []


def customer_of(rec: dict) -> str:
    """In old records the customer name was in the 'note' field."""
    return rec.get("customer") or rec.get("note", "")


def issue(device: str, customer: str, note: str = "") -> dict:
    """Generates the code and records it. Asking again for the same device + customer adds no new row (the code is the
    same); old records (v1 / WMS2 / another customer) are never deleted or changed."""
    dev = lic.norm_device(device)                                  # ValueError for a wrong device code
    customer = lic.norm_customer(customer)
    code = activation_code(dev, customer)
    rows = records()
    rec = next((r for r in rows if r.get("device") == dev and r.get("code") == code), None)
    if rec is None:
        rec = {"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "device": dev, "customer": customer,
               "code": code, "note": note.strip()}
        rows.append(rec)
    elif note.strip():
        rec["note"] = note.strip()
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = LOG_FILE.with_name(LOG_FILE.name + ".tmp")               # no half-written record file
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, LOG_FILE)
    return rec


def email_text(rec: dict) -> str:
    """Ready-made text to send to the customer (the button names are given in both UI languages)."""
    return (f"Hello,\n\nYour Warehouse Management (Depo Yönetimi) activation code is below.\n\n"
            f"Licensed to : {customer_of(rec)}\nDevice code : {rec['device']}\n\n{rec['code']}\n\n"
            "Open the application. In the 'Device activation' window that appears (or Settings → About → Device lock "
            "→ Enter activation code…) click 'Paste' (Yapıştır), then 'Activate' (Etkinleştir).\n"
            "The code is valid only on the computer with this device code.\n")


_LIB_EN = [                                        # messages of the shared licence module (wms/license.py, Turkish)
    (r"^Cihaz kodu hatalı: (.*) \(ör\. (.*)\)$", r"Invalid device code: \1 (e.g. \2)"),
    (r"^Müşteri / firma adı gerekli.*$", "Customer / company name is required (it is written into the licence)"),
    (r"^Müşteri adı çok uzun \(en çok (\d+) bayt\); kısaltın$", r"Customer name is too long (at most \1 bytes); shorten it"),
    (r"^Müşteri adında görünmeyen karakter var$", "The customer name contains an invisible character"),
]


def english(msg: str) -> str:
    """The shared licence module's Turkish error messages in English (this tool is English only)."""
    for pat, rep_ in _LIB_EN:
        if re.match(pat, msg):
            return re.sub(pat, rep_, msg)
    return msg


# ------------------------------------------------------------------ window
_C = dict(bg="#F4F6FA", surface="#FFFFFF", text="#101828", muted="#5D6779", border="#D0D7E2", primary="#3858E9",
          primary_soft="#EAEEFE", ok="#067647", ok_soft="#DCF5E9", err="#B42318", err_soft="#FDE5E3")


def gui():
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QPalette
    from PyQt6.QtWidgets import (QAbstractItemView, QApplication, QFrame, QGridLayout, QHBoxLayout, QHeaderView,
                                 QLabel, QLineEdit, QPlainTextEdit, QTableWidget, QTableWidgetItem, QVBoxLayout,
                                 QWidget)
    from wms.ui.theme import apply_theme
    from wms.ui.widgets import button

    app = QApplication.instance() or QApplication(sys.argv)
    # readable in Windows dark mode too: the app's light theme + a fixed light palette (system colours not used)
    app.setStyle("Fusion")
    apply_theme(app, "light")
    pal = QPalette()
    for role, col in ((QPalette.ColorRole.Window, _C["bg"]), (QPalette.ColorRole.WindowText, _C["text"]),
                      (QPalette.ColorRole.Base, _C["surface"]), (QPalette.ColorRole.AlternateBase, "#F7F9FC"),
                      (QPalette.ColorRole.Text, _C["text"]), (QPalette.ColorRole.Button, _C["surface"]),
                      (QPalette.ColorRole.ButtonText, _C["text"]), (QPalette.ColorRole.PlaceholderText, "#98A2B3"),
                      (QPalette.ColorRole.Highlight, _C["primary"]), (QPalette.ColorRole.HighlightedText, "#FFFFFF"),
                      (QPalette.ColorRole.ToolTipBase, _C["surface"]), (QPalette.ColorRole.ToolTipText, _C["text"])):
        pal.setColor(role, QColor(col))
    app.setPalette(pal)

    class Win(QWidget):
        def __init__(self):
            super().__init__()
            self.setObjectName("vendorWin")
            self.setWindowTitle("Warehouse Management — License Generator")
            self.resize(900, 640)
            self.setStyleSheet(
                f"#vendorWin {{ background:{_C['bg']}; }}"
                f"#vendorWin QLabel {{ color:{_C['text']}; background:transparent; }}"
                f"#vendorWin QLabel[muted='true'] {{ color:{_C['muted']}; }}"
                f"#vendorWin QLabel#title {{ font-size:18px; font-weight:800; }}"
                f"#card {{ background:{_C['surface']}; border:1px solid {_C['border']}; border-radius:12px; }}"
                f"#vendorWin QLineEdit, #vendorWin QPlainTextEdit {{ background:{_C['surface']}; color:{_C['text']};"
                f" border:1px solid {_C['border']}; border-radius:8px; padding:6px 8px; }}"
                f"#vendorWin QLineEdit:focus {{ border:1px solid {_C['primary']}; }}"
                f"#codeBox {{ font-family:Consolas,'Cascadia Mono',monospace; font-size:14px; font-weight:600;"
                f" background:{_C['primary_soft']}; border:1px solid {_C['primary']}; }}"
                f"#vendorWin QTableWidget {{ background:{_C['surface']}; color:{_C['text']}; gridline-color:#EEF1F6;"
                f" border:1px solid {_C['border']}; border-radius:8px; }}"
                f"#vendorWin QHeaderView::section {{ background:#EEF1F6; color:{_C['text']}; font-weight:700;"
                f" border:none; border-bottom:1px solid {_C['border']}; padding:6px 8px; }}")
            v = QVBoxLayout(self)
            v.setContentsMargins(20, 16, 20, 14)
            v.setSpacing(10)

            title = QLabel("Generate an activation code")
            title.setObjectName("title")
            v.addWidget(title)
            hint = QLabel("Enter the customer's device code and the licence holder's name. The name is signed into "
                          "the code and shown in the app under Settings → About → Device lock as the licence holder.")
            hint.setProperty("muted", True)
            hint.setWordWrap(True)
            v.addWidget(hint)

            card = QFrame()
            card.setObjectName("card")
            g = QGridLayout(card)
            g.setContentsMargins(14, 12, 14, 12)
            g.setHorizontalSpacing(10)
            g.setVerticalSpacing(6)
            g.addWidget(QLabel("Device code"), 0, 0)
            g.addWidget(QLabel("Customer / company name (licence holder)"), 0, 1)
            g.addWidget(QLabel("Note (your record only)"), 0, 2)
            self.dev = QLineEdit()
            self.dev.setPlaceholderText("e.g. 7KQ4M-2XHTA")
            self.dev.setStyleSheet("font-size:15px; font-weight:700; letter-spacing:1px;")
            self.cust = QLineEdit()
            self.cust.setPlaceholderText("Customer's company name")
            self.cust.setMaxLength(lic.MAX_CUSTOMER)
            self.note = QLineEdit()
            self.note.setPlaceholderText("optional")
            for i, w in enumerate((self.dev, self.cust, self.note)):
                w.returnPressed.connect(self.make)
                g.addWidget(w, 1, i)
            go = button("Generate", "check", variant="primary")
            go.clicked.connect(self.make)
            g.addWidget(go, 1, 3)
            g.setColumnStretch(0, 2)
            g.setColumnStretch(1, 3)
            g.setColumnStretch(2, 2)
            v.addWidget(card)

            self.msg = QLabel("")
            self.msg.setWordWrap(True)
            self.msg.hide()
            v.addWidget(self.msg)
            self.code = QPlainTextEdit()
            self.code.setObjectName("codeBox")
            self.code.setReadOnly(True)
            self.code.setFixedHeight(76)
            self.code.setPlaceholderText("The generated code appears here")
            v.addWidget(self.code)
            row = QHBoxLayout()
            self.cp = button("Copy code", "copy", variant="primary")
            self.cp.clicked.connect(lambda: self._copy(self.code.toPlainText(), "Code copied to the clipboard"))
            self.mail = button("Copy email text", "copy")
            self.mail.clicked.connect(lambda: self._copy(email_text(self.rec), "Email text copied to the clipboard "
                                                         "(with the code and paste instructions)"))
            for b in (self.cp, self.mail):
                b.setEnabled(False)
                row.addWidget(b)
            row.addStretch(1)
            v.addLayout(row)

            hl = QHBoxLayout()
            lt = QLabel("Issued codes")
            lt.setStyleSheet("font-weight:700;")
            hl.addWidget(lt)
            hl.addStretch(1)
            self.find = QLineEdit()
            self.find.setPlaceholderText("Search: customer, device code, note…")
            self.find.setClearButtonEnabled(True)
            self.find.setFixedWidth(280)
            self.find.textChanged.connect(self.fill)
            hl.addWidget(self.find)
            v.addLayout(hl)
            self.table = QTableWidget(0, 5)
            self.table.setHorizontalHeaderLabels(["Date", "Device code", "Licence holder", "Note", "Code"])
            self.table.verticalHeader().setVisible(False)
            self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
            self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
            self.table.setAlternatingRowColors(True)
            self.table.setWordWrap(False)
            h = self.table.horizontalHeader()
            for c in (0, 1):
                h.setSectionResizeMode(c, QHeaderView.ResizeMode.ResizeToContents)
            h.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
            h.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
            h.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
            self.table.setColumnWidth(3, 160)
            self.table.setColumnWidth(4, 200)
            self.table.cellDoubleClicked.connect(self._copy_row)
            v.addWidget(self.table, 1)
            foot = QLabel("Double-click a row to copy its full code · Records: " + str(LOG_FILE))
            foot.setProperty("muted", True)
            v.addWidget(foot)
            self.rec = {}
            self._rows: list[dict] = []
            self.fill()

        def _say(self, text: str, ok: bool = True):
            fg, bg = (_C["ok"], _C["ok_soft"]) if ok else (_C["err"], _C["err_soft"])
            self.msg.setStyleSheet(f"color:{fg}; background:{bg}; border-radius:8px; padding:7px 10px; "
                                   "font-weight:600;")
            self.msg.setText(text)
            self.msg.show()

        def _copy(self, text: str, said: str):
            if text:
                QApplication.clipboard().setText(text)
                self._say(said)

        def _copy_row(self, r: int, _c: int = 0):
            code = self.table.item(r, 4).data(Qt.ItemDataRole.UserRole)
            self._copy(code, f"Code of {self.table.item(r, 2).text() or self.table.item(r, 1).text()} copied to the clipboard")

        def fill(self, *_):
            q = self.find.text().strip().lower() if hasattr(self, "find") else ""
            rows = [r for r in reversed(records())
                    if not q or q in " ".join((r.get("device", ""), customer_of(r), r.get("note", ""),
                                               r.get("date", ""))).lower()]
            self._rows = rows
            self.table.setRowCount(len(rows))
            for i, r in enumerate(rows):
                code = r.get("code", "")
                if code[:4] in (lic.PREFIX, lic.PREFIX_V2):
                    shown = f"{code[:4]} · {code[5:13]}…"
                else:
                    shown = f"{code} (old)"
                note = r.get("note", "") if r.get("customer") else ""
                vals = (r.get("date", ""), r.get("device", ""), customer_of(r), note, shown)
                for j, val in enumerate(vals):
                    it = QTableWidgetItem(val)
                    if j == 4:
                        it.setData(Qt.ItemDataRole.UserRole, code)
                        it.setToolTip(code)
                    self.table.setItem(i, j, it)

        def make(self):
            try:
                self.rec = issue(self.dev.text(), self.cust.text(), self.note.text())
            except ValueError as e:
                self.code.setPlainText("")
                for b in (self.cp, self.mail):
                    b.setEnabled(False)
                self._say(english(str(e)), ok=False)
                return
            self.code.setPlainText(self.rec["code"])
            for b in (self.cp, self.mail):
                b.setEnabled(True)
            self._say(f"Code ready for {self.rec['device']} · {customer_of(self.rec)} — copy it and send it to the customer")
            self.find.clear()
            self.fill()

    w = Win()
    w.show()
    return w, app


def main():
    if sys.argv[1:] == ["--keygen"]:
        existed = KEY_FILE.exists()
        pub = keygen()
        print(("Key already exists (not touched): " if existed else "Private key created (BACK IT UP): ") + str(KEY_FILE))
        print("Public key (wms/license.py → LICENSE_PUBKEY):", pub)
        return 0
    if len(sys.argv) > 1:
        if len(sys.argv) < 3:
            raise SystemExit('Usage: python tools/activation_codes.py <device code> "<customer name>" [note]')
        try:
            print(issue(sys.argv[1], sys.argv[2], " ".join(sys.argv[3:]))["code"])
        except ValueError as e:
            raise SystemExit(english(str(e))) from None
        return 0
    w, app = gui()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
