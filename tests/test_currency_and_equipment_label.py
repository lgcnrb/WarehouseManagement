"""Currency of costs (a setting, never converted) and the small equipment label."""
from datetime import date

from wms import money
from wms.db import init_db, make_engine, session_scope


def test_currency_setting_formats_every_amount(tmp_path):
    from wms.services import report_builder as rb
    eng = make_engine(f"sqlite:///{tmp_path / 'c.db'}")
    init_db(eng)
    try:
        assert money.code() == "TRY" and rb.money(1234.5) == "₺1.234,50"
        with session_scope(eng) as s:
            assert money.save(s, "USD") == "TRY"
        assert rb.money(1234.5) == "$1.234,50" and money.short(2_500_000) == "$2,50 Mn"
        assert '"$"' in money.excel_format() and money.fmt(-0.001) == "$0,00"
        money._code = "TRY"                                       # a restart reads the stored setting again
        init_db(eng)
        assert money.code() == "USD"
        from wms.services import report_export
        report_export._xl()
        assert report_export.FMT["money"] == money.excel_format()  # Excel cells in the same currency
    finally:
        with session_scope(eng) as s:
            money.save(s, "TRY")
    assert money.symbol() == "₺"


def test_equipment_label_is_small_and_simple():
    from wms.services import label_templates as lt, zpl
    from wms.services.label_content import barcode_text, equipment_label, label_lines
    d = equipment_label({"code": "EKP-0007", "name": "Tork anahtarı", "cal_next": date(2027, 1, 5)})
    small = next(p for p in lt.PRESETS if p.sheet == "roll" and p.w_mm == 50)
    assert barcode_text(d) == "EKP-0007" and d["payload"] == "EKP-0007"
    assert [x[0] for x in label_lines(small, d)] == ["EKP-0007", "Tork anahtarı", "Kalibrasyon 05.01.2027"]
    assert len(label_lines(small, equipment_label({"code": "EKP-1", "name": "Falçata"}))) == 2   # no calibration line
    out = zpl.render(small, [d])
    assert "^FDMA,EKP-0007^FS" in out and "^FDKalibrasyon 05.01.2027^FS" in out
