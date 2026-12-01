"""UI language: in Turkish the texts stay as they are; in English the dictionary, templates and composite texts are
translated; data (product name, location, lot) is not translated; no untranslated text is left in the English UI."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from wms import i18n

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def en():
    i18n.LANG = "en"
    i18n._load()
    yield i18n.t
    i18n.LANG = "tr"
    i18n._CACHE.clear()


def test_turkish_is_untouched():
    assert i18n.LANG == "tr"
    assert i18n.t("Kaydet") == "Kaydet" and i18n.tc("Açık") == "Açık"


def test_dictionary_entries_are_well_formed():
    from wms import i18n_en, i18n_en_ui
    seen = {}
    for data in (i18n_en.DATA, i18n_en_ui.DATA):
        for line in data.splitlines():
            if " || " not in line:
                continue
            src, dst = (x.strip() for x in line.split(" || ", 1))
            assert src and dst, line
            n_src = src.count("{}")
            idx = [int(x) for x in __import__("re").findall(r"\{(\d+)\}", dst)]
            assert all(i < n_src for i in idx), f"şablon sırası taşıyor: {line}"
            if not idx:
                assert dst.count("{}") == n_src, f"yer tutucu sayısı farklı: {line}"
            assert seen.setdefault(src, dst) == dst, f"aynı metne iki farklı çeviri: {src}"


def test_exact_patterns_and_composites(en):
    t = en
    assert t("Kaydet") == "Save"
    assert t("Parola en az 8 karakter olmalı") == "Password must be at least 8 characters"
    # template with reordered placeholders + unit translation; location / code stay as data
    assert t("ANA:A1-1 adresinde RLM-0001: 3 adet var, 5 isteniyor") == \
        "RLM-0001 at ANA:A1-1: 3 pcs available, 5 requested"
    assert t("9 ürün adreslenmeyi bekliyor") == "9 products awaiting putaway"
    assert t("1  sayım farkı onay bekliyor  ›") == "1  count differences awaiting approval  ›"
    assert t("Gösterge paneli  (Ctrl+1)") == "Dashboard  (Ctrl+1)"
    assert t("admin · Yönetici") == "admin · Administrator"
    assert t("<b>Yönetici:</b> Her şey: kullanıcılar, ayarlar, yedekleme ve mühendisin tüm yetkileri.") == \
        "<b>Administrator:</b> Everything: users, settings, backup and all engineer permissions."
    assert t("Kayıt silinmez; ters yönde 'Geri alma' kaydı yazılır.\nİşlemi iptal et / geri al") == \
        "Nothing is deleted; a 'Reversal' entry is written in the opposite direction.\nCancel / undo operation"
    assert t("Sayım") == "Counting" and t("Sayım:") == "Counting:" and t("No.") == "No."


def test_ifs_banner_is_translated_as_a_whole(en):
    head = "<span style='color:#b42318; font-weight:700'>⛔ IFS {}:</span> "
    for tr, english in (("<b>3</b> üründe yok", "<b>3</b> products have none"),
                        ("<b>2</b> kod onay bekliyor", "<b>2</b> codes wait for approval"),
                        ("<b>3</b> üründe yok · <b>2</b> kod onay bekliyor",
                         "<b>3</b> products have none · <b>2</b> codes wait for approval")):
        assert en(head.format("kodu") + tr) == head.format("code") + english


def test_data_is_not_translated(en):
    t, tc = en, i18n.tc
    for data in ("RLM-0001", "ANA:A1-1", "260717-1026-01", "Pres 3 hidrolik ünite", "Sistem Yöneticisi"):
        assert t(data) == data
    assert tc("Açık") == "Open"                        # status cell: exact match is translated
    assert tc("Rulman 6204 adet") == "Rulman 6204 adet"  # no pattern / partial translation in cells
    assert i18n.tx("tema", "Açık") == "Light"            # contextual: theme name


def test_report_localized_keeps_status_keys(en, tmp_path):
    from datetime import date, timedelta
    from wms.db import init_db, make_engine, session_scope
    from wms.services import demo, report_builder as rb
    from wms.services.report_export import cell_text
    eng = make_engine(f"sqlite:///{tmp_path / 'r.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        demo.seed_demo(s)
        p = rb.Params(date.today() - timedelta(days=30), date.today())
        r = rb.build(s, "reorder", p)
    assert r.title == "Critical stock and order suggestion"
    assert r.columns[0].title == "Status" and r.rows
    assert r.rows[0][0] in ("KRİTİK", "UYARI")         # colour key is kept
    assert cell_text(r.rows[0][0], "status") in ("CRITICAL", "WARNING")


@pytest.mark.skipif(not os.environ.get("QT_QPA_PLATFORM") and sys.platform != "win32", reason="ekran yok")
def test_english_ui_has_no_untranslated_text():
    """All pages and operation types open in English (in a separate process: Qt wrappers must not leak into other tests)."""
    env = dict(os.environ, QT_QPA_PLATFORM="offscreen", PYTHONIOENCODING="utf-8")
    out = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools" / "i18n_check.py"), "--json"],
                         capture_output=True, text=True, encoding="utf-8", env=env, timeout=600)
    assert out.returncode == 0, out.stderr[-3000:]
    left = json.loads(out.stdout.strip().splitlines()[-1])
    assert left == {}, f"çevrilmemiş metinler: {left}"
