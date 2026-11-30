"""Installer wizard choices (setup.ini): company name and database name (wms/setup_config.py)."""
from pathlib import Path

from wms import setup_config as sc
from wms.db import get_setting, init_db, make_engine, session_scope, set_setting

ROOT = Path(__file__).resolve().parents[1]


def _ini(tmp_path, company="", database=""):
    f = tmp_path / "setup.ini"
    f.write_text(f"[Setup]\nCompany={company}\nDatabase={database}\n", encoding="utf-8-sig")   # as Inno writes it
    return f


def test_database_name_is_a_name_never_a_path():
    assert sc.clean_db_name(" fabrika_1.db ") == "fabrika_1" and sc.clean_db_name("Depo-2") == "Depo-2"
    for bad in ("", "  ", "..\\x", "a/b", "C:\\x", "a b", "çelik", "x" * 41, "con", "NUL", "-x", "a.b"):
        assert sc.clean_db_name(bad) is None, bad


def test_installer_database_name_selects_the_file(tmp_path):
    home = tmp_path / ".wms"
    assert sc.database_file(home, _ini(tmp_path, database="fabrika")) == home / "fabrika.db"
    assert sc.database_file(home, _ini(tmp_path, database="warehouse")) is None        # default: warehouse.db / old depo.db
    assert sc.database_file(home, _ini(tmp_path, database="..\\evil")) is None         # invalid → default, never a path
    assert sc.database_file(home, tmp_path / "missing.ini") is None
    assert sc.read(None) == {"company": "", "database": None, "language": None}        # development: no setup.ini


def test_company_name_seeded_once_and_updated_by_a_new_install(tmp_path):
    eng = make_engine(f"sqlite:///{(tmp_path / 'w.db').as_posix()}")
    init_db(eng)
    ini = _ini(tmp_path, company="  Çağrı   Makina A.Ş. ")
    assert sc.apply_company(eng, ini) == "Çağrı Makina A.Ş."                           # Turkish letters survive (UTF-8)
    with session_scope(eng) as s:
        set_setting(s, "company_name", "Elle Değişen Ad")                               # edited in Settings
    assert sc.apply_company(eng, ini) == "Elle Değişen Ad"                              # same installer value: kept
    assert sc.apply_company(eng, _ini(tmp_path, company="Yeni Firma")) == "Yeni Firma"  # reinstall with another name
    assert sc.apply_company(eng, _ini(tmp_path, company="")) == "Yeni Firma"            # empty in the wizard: kept
    with session_scope(eng) as s:
        assert get_setting(s, "company_name", "") == "Yeni Firma"
    eng.dispose()


def test_installer_language_is_the_default_app_language(tmp_path, monkeypatch):
    from wms import i18n
    f = tmp_path / "setup.ini"
    f.write_text("[Setup]\nCompany=\nDatabase=warehouse\nLanguage=en\n", encoding="utf-8-sig")
    assert sc.read(f)["language"] == "en"
    f.write_text("[Setup]\nLanguage=de\n", encoding="utf-8-sig")
    assert sc.read(f)["language"] is None
    monkeypatch.setattr(sc, "read", lambda path=None: {"company": "", "database": None, "language": "en"})
    assert i18n.saved_lang() == "en"                         # nothing chosen in Settings yet
    i18n.save_lang("tr")
    try:
        assert i18n.saved_lang() == "tr"                     # a choice in Settings wins
    finally:
        from PyQt6.QtCore import QSettings
        from wms.config import APP_ORG
        QSettings(APP_ORG, "WMS").remove(i18n.KEY)


def test_installer_has_the_setup_page_and_cleans_up():
    iss = (ROOT / "installer" / "WarehouseManagement.iss").read_text(encoding="utf-8-sig")
    for need in ("CreateInputQueryPage", "SaveStringsToUTF8File", "{app}\\setup.ini", "{param:COMPANY|}",
                 "{param:DBNAME|}", "WMS_DB", "english.PageTitle", "turkish.PageTitle", "Language=en", 'Type: files; Name: "{app}\\setup.ini"'):
        assert need in iss, need
