# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""The legal texts in the application are the ones the installer shows, complete and in the right language."""
import re
import sys
from pathlib import Path

from wms import about

ROOT = Path(__file__).resolve().parents[1]


def test_licence_text_contains_the_whole_mit_licence():
    mit = (ROOT / "LICENSE").read_text(encoding="utf-8").strip()
    tr, en = about.legal_text("terms", "tr"), about.legal_text("terms", "en")
    for text in (tr, en):
        assert mit in text and "WMS3-" in text.split(mit)[1]
    assert "lisans şartı değildir" in tr and "not a licence condition" in en       # the notes add no condition
    assert "MIT" in about.copyright_line()


def test_privacy_text_is_the_installer_file():
    for lang, name in (("tr", "ACIK_RIZA.tr.txt"), ("en", "CONSENT.en.txt")):
        assert about.legal_text("privacy", lang) == (ROOT / "docs" / "legal" / name).read_text(encoding="utf-8-sig").strip()


def test_package_contains_the_texts(tmp_path, monkeypatch):
    spec = (ROOT / "wms.spec").read_text(encoding="utf-8")
    assert re.search(r'\("LICENSE", "docs/legal"\), \("docs/legal", "docs/legal"\)', spec)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert about.legal_text("terms") == about.legal_text("privacy") == ""       # a missing file is not an error
    folder = tmp_path / "docs" / "legal"                                        # the folders of the package
    folder.mkdir(parents=True)
    for f in (ROOT / "LICENSE", *(ROOT / "docs" / "legal").iterdir()):
        (folder / f.name).write_bytes(f.read_bytes())
    assert "MIT License" in about.legal_text("terms") and "KVKK" in about.legal_text("privacy", "en")
