"""The log file is in English whatever the UI language; data (names, codes) stays as entered."""
import logging

from wms import i18n, log


def test_turkish_texts_reach_the_log_in_english(tmp_path, monkeypatch):
    assert i18n.LANG == "tr"                                   # UI stays Turkish
    log.setup()
    rec = logging.LogRecord("wms.t", logging.INFO, __file__, 1, "AUDIT %s | %s | %s", (
        "PRODUCT_ACTIVE", "admin", "#5 Ürün pasife alındı — Tedarikçi değişti (web)"), None)
    log._English().filter(rec)
    assert rec.getMessage() == "AUDIT PRODUCT_ACTIVE | admin | #5 Product deactivated — Supplier changed (web)"
    assert i18n.en("Sayım #3 ANA:A1-1: 2 fark işlendi (sayan operator)") == \
        "Count #3 ANA:A1-1: 2 differences applied (counted by operator)"
    line = "#7 ISSUE | 1-02-03 | 2 paket | KUCUK:L1-2 → outside | ref=Hat 1 · M04 Örnek makine"
    assert i18n.en(line) == "#7 ISSUE | 1-02-03 | 2 pack | KUCUK:L1-2 → outside | ref=Hat 1 · M04 Örnek makine"
    assert i18n.t("Ürün kaydedildi") == "Ürün kaydedildi"     # the UI translation is not switched on by the log
