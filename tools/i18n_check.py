# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Lists texts left untranslated in the English UI: opens every page, tab and operation type with sample data and
prints the visible label / button / title / tooltip texts that contain Turkish characters.

Usage:  python tools/i18n_check.py          (product names in the sample data are Turkish; they are data, not UI)
Exit code 0; --json prints a machine-readable list (used by the test)."""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import wms_loader  # noqa: E402
wms_loader.prefer_pure_sqlalchemy()
TR = re.compile(r"[çğıöşüÇĞİÖŞÜ]")


def main():
    os.environ.setdefault("WMS_NO_ANIM", "1")
    tmp = Path(tempfile.mkdtemp())
    os.environ["WMS_HOME"] = str(tmp)
    from PyQt6.QtWidgets import (QAbstractButton, QApplication, QComboBox, QGroupBox, QLabel, QLineEdit,
                                 QTableWidget, QTabWidget)
    from sqlalchemy import select
    from wms import i18n
    app = QApplication.instance() or QApplication([])
    i18n.install("en")
    from wms.db import init_db, make_engine, session_scope
    from wms.models import Product, User
    from wms.services import auth, demo
    from wms.ui.base import Context
    from wms.ui.main_window import NAV, MainWindow

    eng = make_engine(f"sqlite:///{tmp / 'i18n.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        demo.seed_demo(s)
        user = auth.user_dict(s.scalar(select(User).where(User.username == "admin")))
        from wms.config import AUTHOR
        data = {"Türkçe", AUTHOR}                            # data: product, category, machine, person names etc.
        for p in s.scalars(select(Product)):
            data.update(filter(None, (p.name, p.brand, p.code, p.description or "", p.supplier or "")))
        from wms.models import Machine
        data.update(u.full_name for u in s.scalars(select(User)))
        data.update(m.name for m in s.scalars(select(Machine)))
        import json as _json
        from wms.models import Category                    # category names and their property names are data too
        for c in s.scalars(select(Category)):
            data.add(c.name)
            data.update(f.get("label", "") for f in _json.loads(c.fields_json or "[]"))
    left: dict[str, str] = {}

    def is_data(txt: str) -> bool:
        return any(d and d in txt for d in data if TR.search(d))

    def scan(root, where):
        texts = []
        for w in root.findChildren(QLabel):
            texts.append(w.text())
        for w in root.findChildren(QAbstractButton):
            texts.append(w.text())
        for w in root.findChildren(QGroupBox):
            texts.append(w.title())
        for w in root.findChildren(QLineEdit):
            texts.append(w.placeholderText())
        for w in root.findChildren(QComboBox):
            texts.append(w.placeholderText())
        for w in root.findChildren(QTabWidget):
            texts += [w.tabText(i) for i in range(w.count())]
        for w in root.findChildren(QTableWidget):
            texts += [w.horizontalHeaderItem(i).text() for i in range(w.columnCount()) if w.horizontalHeaderItem(i)]
        for w in root.findChildren(QAbstractButton) + root.findChildren(QLabel):
            texts.append(w.toolTip())
        for txt in texts:
            plain = re.sub(r"<[^>]+>", " ", txt or "")
            for line in plain.split("\n"):
                line = line.strip()
                # contains Turkish letters, or is in the dictionary but not translated (e.g. "Tema", "Marka")
                if line and (TR.search(line) or i18n.t(line) != line) and not is_data(line):
                    left.setdefault(line, where)

    w = MainWindow(Context(eng, user), app)
    w.show()
    for item in NAV:
        w.go(item[0])
        app.processEvents()
        page = w.stack.currentWidget()
        scan(page, item[0])
        ops = __import__("wms.ui.pages.operations", fromlist=["OPS"]).OPS if hasattr(page, "set_op") else {}
        for op in ops:                                         # every operation type of the Operations page
            try:
                page.set_op(op)
                app.processEvents()
                scan(page, f"{item[0]}:{op}")
            except Exception:                                  # noqa: BLE001 — tool: page structure may differ
                pass
    scan(w, "main")
    w.close()
    if "--json" in sys.argv:
        print(json.dumps(left, ensure_ascii=False))
    else:
        for k, v in sorted(left.items(), key=lambda x: x[1]):
            print(f"{v}\t{k}")
        print(f"# {len(left)} çevrilmemiş metin", file=sys.stderr)


if __name__ == "__main__":
    main()
