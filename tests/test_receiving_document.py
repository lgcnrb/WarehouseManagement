# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
import base64
import io

import openpyxl
import pytest

from wms.db import session_scope
from wms.services import catalog, field_ops, receiving_document, stock


def example_pdf(code: str) -> bytes:
    # A small text PDF fixture with quantity and price in separate columns.
    labels = [(35, 760, "PACKING LIST"), (35, 710, "Part code"), (310, 710, "Qty"), (440, 710, "Price"),
              (35, 680, code), (310, 680, "24"), (440, 680, "190"), (35, 655, "UNKNOWN-X"),
              (310, 655, "11"), (440, 655, "280")]
    stream = "\n".join(f"BT /F1 12 Tf {x} {y} Td ({value}) Tj ET" for x, y, value in labels).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 800] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    content, offsets = bytearray(b"%PDF-1.4\n"), [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(content))
        content.extend(f"{i} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(content)
    content.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        content.extend(f"{offset:010} 00000 n \n".encode())
    content.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(content)


def test_receiving_document_preview_matches_exact_model_and_quantity(engine):
    pages = receiving_document.read_document(example_pdf("AX-2026"))
    with session_scope(engine) as s:
        product = catalog.save_product(s, None, {"name": "Example part", "code": "AX-2026", "unit": "adet"})
        found = receiving_document.review_document(s, pages)
        assert [(row["id"], row["qty"]) for row in found["rows"]] == [(product.id, 24)]
        assert [(row["doc_code"], row["qty"]) for row in found["unmatched"]] == [("UNKNOWN-X", 11)]
        assert base64.b64decode(found["pages"][0]["image"]).startswith(b"\xff\xd8")
        assert "UNKNOWN-X" in found["pages"][0]["text"]
    with pytest.raises(receiving_document.DocumentError):
        receiving_document.read_document(b"invalid document")


def test_photo_packing_list_with_split_quantity_and_weight(engine):
    from types import SimpleNamespace

    def cell(x, y, value):
        return SimpleNamespace(x=x, y=y, width=len(value) * 9, height=16), value

    # The count is offset from the QTY header and WinRT can split it off as its own line.
    words = [cell(490, 82, "12"), cell(565, 81, "KGS"), cell(640, 80, "0.18"),
             cell(90, 80, "Sensor"), cell(240, 78, "AX-4268"), cell(401, 81, "EA"),
             cell(90, 20, "Description"), cell(245, 20, "Model"), cell(410, 20, "QTY"),
             cell(610, 20, "N.W."),
             cell(90, 117, "Cylinder"), cell(240, 116, "UNKNOWN-77"), cell(405, 120, "EA"),
             cell(490, 118, "1"), cell(565, 119, "KGS"), cell(640, 119, "0.23"),
             cell(90, 156, "Sensor"), cell(240, 155, "AX-4268"), cell(407, 155, "EA"),
             cell(565, 156, "KGS"), cell(640, 155, "0.35"),
             cell(240, 194, "TOTAL"), cell(490, 194, "13"), cell(640, 194, "0.76")]
    lines = receiving_document._ocr_rows(words)
    assert len(lines) == 5
    with session_scope(engine) as s:
        product = catalog.save_product(s, None, {"name": "Sensor", "code": "AX-4268", "unit": "adet"})
        result = receiving_document.review_document(s, [{"number": 1, "lines": lines}])
        assert [(row["id"], row["qty"]) for row in result["rows"]] == [(product.id, 12), (product.id, None)]
        assert [(row["doc_code"], row["qty"]) for row in result["unmatched"]] == [("UNKNOWN-77", 1)]
        assert stock.balance(s, product.id, stock.get_location(s, "ANA:GIRIS").id) == 0


def test_pdf_layout_preserves_unmatched_wrapped_ifs_without_a_repeated_header(engine):
    lines = [
        [(60, 55, "1-03-15-")],
        [(140, 90, "Quartz tube"), (300, 12, "40"), (325, 14, "PC"), (390, 32, "15.432")],
        [(61, 90, "00000-01350")],
        [(62, 55, "1-03-15-"), (140, 95, "Quartz tube"), (300, 12, "10"), (325, 14, "PC")],
        [(61, 90, "00000-01341"), (140, 65, "YL-011061")],
    ]
    with session_scope(engine) as s:
        product = catalog.save_product(s, None, {
            "name": "Quartz tube", "code": "ABC11", "unit": "adet", "ifs": "1-03-15-00000-01350",
        })
        result = receiving_document.review_document(s, [{"number": 3, "lines": lines}])
        assert [(row["id"], row["qty"], row["page"]) for row in result["rows"]] == [(product.id, 40, 3)]
        assert [(row["doc_ifs"], row["doc_name"], row["qty"]) for row in result["unmatched"]] == [
            ("1-03-15-00000-01341", "Quartz tube", 10),
        ]


def test_document_new_product_requires_saving_and_does_not_change_stock(engine, monkeypatch):
    from sqlalchemy import select

    from wms.models import Product
    from wms.ui.base import Context
    from wms.ui.dialogs import ProductDialog
    from wms.ui.receiving_document import ReceiveDocumentDialog

    ctx = Context(engine, {"username": "admin", "role": "ADMIN"})
    dialog = ReceiveDocumentDialog(ctx, None)
    with ctx.scope() as s:
        category_id = catalog.save_category(s, None, "Quartz parts", [], "QRT").id
        dialog.review = receiving_document.match_structured_rows(s, [{
            "name": "Quartz rod example", "code": "QR-920", "ifs": "1-03-15-00000-01341",
            "qty": 10, "unit": "adet",
        }])
    dialog._loaded_review(dialog.review)
    assert not dialog.unmatched_notice.isHidden()
    dialog.table.selectRow(0)

    def cancel_form(form):
        assert form.name.text() == "Quartz rod example"
        assert form.code.text() == "QR-920"
        assert form.ifs.text() == "1-03-15-00000-01341"
        form.reject()
        return False

    monkeypatch.setattr(ProductDialog, "exec", cancel_form)
    dialog.new_btn.click()
    assert not dialog._items[0]["id"]
    with ctx.scope() as s:
        assert s.scalar(select(Product).where(Product.code == "QR-920")) is None

    def save_form(form):
        form.category.setCurrentIndex(form.category.findData(category_id))
        form.save()
        return bool(form.saved_id)

    monkeypatch.setattr(ProductDialog, "exec", save_form)
    dialog.new_btn.click()
    with ctx.scope() as s:
        created = s.scalar(select(Product).where(Product.code == "QR-920"))
        assert created is not None
        assert dialog._items[0]["id"] == created.id
        assert stock.balance(s, created.id, stock.get_location(s, "ANA:GIRIS").id) == 0
    assert dialog.unmatched_notice.isHidden()


def test_document_missing_quantity_navigation_preserves_other_row_selection(engine):
    from PyQt6.QtCore import Qt

    from wms.ui.base import Context
    from wms.ui.receiving_document import ReceiveDocumentDialog

    ctx = Context(engine, {"username": "admin", "role": "ADMIN"})
    with ctx.scope() as s:
        p = catalog.save_product(s, None, {"name": "Test cylinder", "code": "CY-123", "unit": "adet"})
        review = receiving_document.match_structured_rows(s, [
            {"code": "CY-123", "qty": 1, "unit": "adet"},
            {"code": "CY-123", "qty": None, "unit": "adet"},
            {"code": "CY-NEW", "qty": 3, "unit": "adet"},
        ])
        product_id = p.id
    dialog = ReceiveDocumentDialog(ctx, review)
    assert not dialog.qty_notice.isHidden()
    dialog.qty_review_btn.click()
    assert dialog.table.currentRow() == 1
    assert not dialog.transfer.isEnabled()

    dialog.table.item(0, 0).setCheckState(Qt.CheckState.Unchecked)
    dialog._link_product(2, product_id, "Elle")
    assert dialog.table.item(0, 0).checkState() == Qt.CheckState.Unchecked
    assert [item["qty"] for item in dialog._checked_items()] == [3]

    dialog._spins[1].setValue(2)
    assert dialog.qty_notice.isHidden()
    assert [item["qty"] for item in dialog._checked_items()] == [2, 3]
    dialog.table.selectRow(1)
    assert dialog.transfer.isEnabled()


def test_document_conflicting_ifs_and_model_require_review(engine):
    with session_scope(engine) as s:
        p1 = catalog.save_product(s, None, {"name": "Cylinder A", "code": "CY-411",
                                            "ifs": "1-03-15-00000-01911", "unit": "adet"})
        catalog.save_product(s, None, {"name": "Cylinder B", "code": "CY-412", "unit": "adet"})
        review = receiving_document.match_structured_rows(s, [
            {"code": "CY-412", "ifs": "1-03-15-00000-01911", "qty": 3, "unit": "EA"},
            {"code": "CY-411", "ifs": "1-03-15-00000-01911", "qty": 5, "unit": "EA"},
        ])
        assert [(r["id"], r["qty"]) for r in review["rows"]] == [(p1.id, 5)]
        assert [r["match_issue"] for r in review["unmatched"]] == ["Belgedeki ürün kodları çelişiyor"]


def test_receiving_edit_add_and_remove_only_change_the_draft(engine, monkeypatch):
    from PyQt6.QtWidgets import QDialog, QLineEdit, QPushButton

    from wms.ui.base import Context
    from wms.ui.receiving_document import ReceiveDocumentDialog

    ctx = Context(engine, {"username": "admin", "role": "ADMIN"})
    with ctx.scope() as s:
        product = catalog.save_product(s, None, {"name": "Test cylinder", "code": "CY-123", "unit": "adet"})
        pid = product.id
        review = receiving_document.match_structured_rows(s, [{
            "name": "Cylinder", "code": "CY-128", "qty": 12, "unit": "adet", "page": 2, "line": "CY-128 EA 12",
        }], doc_hash="abcdabcdabcdabcd")
    dialog = ReceiveDocumentDialog(ctx, review)
    dialog.table.selectRow(0)

    def save_editor(editor):
        name, code, _, qty = editor.findChildren(QLineEdit)
        name.setText("Corrected cylinder")
        code.setText("CY-123")
        qty.setText("10")
        next(b for b in editor.findChildren(QPushButton) if b.text() == "Taslağa uygula").click()
        return editor.result()

    monkeypatch.setattr(QDialog, "exec", save_editor)
    dialog.edit_row_btn.click()
    dialog.add_row_btn.click()
    restored = ReceiveDocumentDialog(ctx, dialog.snapshot_review())
    assert [(r["id"], r["qty"]) for r in restored._items] == [(pid, 10), (pid, 10)]
    assert restored._items[0]["line"] == "CY-128 EA 12"
    assert restored._items[0]["page"] == 2 and restored.review["doc_hash"] == "abcdabcdabcdabcd"
    assert not restored._checked_items()

    def remove_editor(editor):
        next(b for b in editor.findChildren(QPushButton) if b.text() == "Taslak satırını çıkar").click()
        return editor.result()

    monkeypatch.setattr(QDialog, "exec", remove_editor)
    restored.table.selectRow(1)
    restored.edit_row_btn.click()
    assert len(restored._items) == 1
    with ctx.scope() as s:
        assert stock.balance(s, pid, stock.get_location(s, "ANA:GIRIS").id) == 0


def test_partial_document_receipt_cancellation_does_not_change_stock(engine, monkeypatch):
    from PyQt6.QtWidgets import QMessageBox

    from wms.ui.base import Context
    from wms.ui.receiving_document import ReceiveDocumentDialog

    ctx = Context(engine, {"username": "admin", "role": "ADMIN"})
    with ctx.scope() as s:
        part = catalog.save_product(s, None, {"name": "Test valve", "code": "VLV-721", "unit": "adet"})
        pid = part.id
        review = receiving_document.match_structured_rows(s, [
            {"code": "VLV-721", "qty": 5}, {"code": "UNKNOWN-721", "qty": 2},
        ], doc_hash="aaaaaaaaaaaaaaaa")
    dialog = ReceiveDocumentDialog(ctx, review)
    prompts = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: prompts.append(box.text()))
    dialog._commit_batch()
    assert len(prompts) == 1
    assert dialog.batch_result is None
    with ctx.scope() as s:
        assert stock.balance(s, pid, stock.get_location(s, "ANA:GIRIS").id) == 0


def _build_xlsx(rows: list[list]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    for row in rows:
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_excel_packing_list_multilingual_headers_skips_totals_and_tracks_unmatched(engine):
    xlsx = _build_xlsx([
        ["PACKING LIST", "", "", "", "", "", ""],
        ["ITEM", "Description", "Description", "Model", "Unit", "Q'TY", "N.W."],
        [1, "电磁阀", "Solenoid Valve", "VALVE-10-A", "EA", 4, 0.25],
        [2, "微动开关", "Micro Switch", "SW-990", "PC", 12, 0.05],
        [3, "新零件", "Unknown Sensor", "UNLISTED-77", "EA", 5, 0.10],
        ["", "", "", "TOTAL", "", 21, 0.40],
    ])
    pages = receiving_document.read_document(xlsx, filename="shipment_packing_list.xlsx")
    with session_scope(engine) as s:
        p1 = catalog.save_product(s, None, {"name": "Solenoid Valve", "code": "VALVE 10 A", "unit": "adet"})
        p2 = catalog.save_product(s, None, {"name": "Micro Switch", "code": "SW-990", "unit": "adet"})
        res = receiving_document.review_document(s, pages)
        assert [(r["id"], r["qty"]) for r in res["rows"]] == [(p1.id, 4.0), (p2.id, 12.0)]
        assert len(res["unmatched"]) == 1
        assert res["unmatched"][0]["doc_code"] == "UNLISTED-77"
        assert res["unmatched"][0]["doc_name"] == "Unknown Sensor"
        assert res["unmatched"][0]["qty"] == 5.0


def test_csv_turkish_irsaliye_combined_qty_unit_and_ifs_matching(engine):
    csv_text = "\n".join([
        "Sıra No;Malzeme Kodu;IFS Kodu;Malzeme Açıklaması;Satır Açıklaması;Miktar",
        "1;BELT-500;1-01-02-00000-00101;ZAMAN KAYIŞI;15MM;30 Adet",
        "2;BELT-OPEN;;AÇIK UÇLU KAYIŞ;;25,5 m",
        "Toplam;;;;;55,5",
    ]).encode("utf-8")
    pages = receiving_document.read_document(csv_text, filename="irsaliye.csv")
    with session_scope(engine) as s:
        p_ifs = catalog.save_product(s, None, {
            "name": "Timing Belt 15mm", "code": "DIFF-CODE", "ifs": "1-01-02-00000-00101", "unit": "adet",
        })
        p_meter = catalog.save_product(s, None, {
            "name": "Open Timing Belt", "code": "BELT-OPEN", "unit": "m",
        })
        res = receiving_document.review_document(s, pages)
        assert [(r["id"], r["qty"], r["match_kind"]) for r in res["rows"]] == [
            (p_ifs.id, 30.0, "IFS"),
            (p_meter.id, 25.5, "Model"),
        ]
        assert res["rows"][0]["doc_name"] == "ZAMAN KAYIŞI · 15MM"
        assert res["unmatched"] == []


def test_parse_pasted_json_and_markdown_table(engine):
    with session_scope(engine) as s:
        p1 = catalog.save_product(s, None, {"name": "Quartz Tube", "code": "QT-15", "ifs": "1-03-15-00000-09901", "unit": "adet"})
        json_reply = (
            '```json\n'
            '{"doc_ref": "INV-2026-88", "items": ['
            '{"code": "QT-15", "ifs": "1-03-15-00000-09901", "name": "Quartz Tube", "qty": 40, "unit": "PC", "page": 1},'
            '{"code": "NEW-99", "ifs": "", "name": "New Roller", "qty": 3, "unit": "EA", "page": 1}'
            ']}\n```'
        )
        res = receiving_document.parse_pasted_document(s, json_reply)
        assert res["doc_ref"] == "INV-2026-88"
        assert [(r["id"], r["qty"]) for r in res["rows"]] == [(p1.id, 40.0)]
        assert len(res["unmatched"]) == 1 and res["unmatched"][0]["doc_code"] == "NEW-99"

        md_table = "| Model | Description | Qty |\n| --- | --- | --- |\n| QT-15 | Quartz Tube | 12 EA |"
        res_md = receiving_document.parse_pasted_document(s, md_table)
        assert [(r["id"], r["qty"]) for r in res_md["rows"]] == [(p1.id, 12.0)]


def test_extract_with_ai_mocked_gemini_vision(engine, monkeypatch):
    from PIL import Image
    from wms.db import set_setting

    buf = io.BytesIO()
    Image.new("RGB", (60, 40), "white").save(buf, format="JPEG")
    pages = receiving_document.read_document(buf.getvalue(), filename="packing.jpg")
    captured = {}

    def fake_post(api_key, model, payload, timeout=60):
        captured["parts"] = payload["contents"][0]["parts"]
        return {
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": '{"doc_ref":"PL-77","items":[{"code":"AI-PART-1","ifs":"","name":"Cylinder","qty":8,"unit":"EA","page":1}]}'
                    }]
                }
            }]
        }

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.setattr(receiving_document, "_gemini_vision_post", fake_post)
    with session_scope(engine) as s:
        set_setting(s, "ai_api_key", "fake-key")
        p = catalog.save_product(s, None, {"name": "Cylinder", "code": "AI-PART-1", "unit": "adet"})
        res = receiving_document.extract_with_ai(s, pages)
        assert res["doc_ref"] == "PL-77"
        assert [(r["id"], r["qty"]) for r in res["rows"]] == [(p.id, 8.0)]
        assert any("inline_data" in part for part in captured["parts"])


def test_document_gemini_browser_fallback_when_no_key(engine, monkeypatch):
    from PyQt6.QtGui import QDesktopServices

    from wms.ui.base import Context
    from wms.ui.receiving_document import ReceiveDocumentDialog, _PasteTableDialog

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    ctx = Context(engine, {"username": "admin", "role": "ADMIN"})
    dialog = ReceiveDocumentDialog(ctx, None)
    dialog.review["pages"] = [{"number": 1, "image": "not sent"}]
    opened = []
    monkeypatch.setattr(dialog, "_paste_table", lambda *, browser_mode: opened.append(browser_mode))
    dialog._run_ai()
    assert opened == [True]
    assert dialog.reader is None

    urls = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: urls.append(url.toString()) or True)
    _PasteTableDialog()._open_gemini()
    assert urls == [receiving_document.AI_DOCUMENT_BROWSER_URL]
    with ctx.scope() as s:
        assert receiving_document.vision_config(s) == ("", "gemini-2.5-flash")
        with pytest.raises(receiving_document.DocumentError, match="API anahtarı"):
            receiving_document.extract_with_ai(s, dialog.review["pages"])


def test_commit_batch_receives_atomically_and_supports_single_undo(engine):
    with session_scope(engine) as s:
        p1 = catalog.save_product(s, None, {"name": "Fuse 16A", "code": "FUSE-16", "unit": "adet"})
        p2 = catalog.save_product(s, None, {"name": "Open Belt", "code": "BELT-M", "unit": "m"})
        giris = stock.get_location(s, "ANA:GIRIS").id

        # Fractional quantity on count unit must reject upfront without partial commit
        with pytest.raises(receiving_document.DocumentError):
            receiving_document.commit_batch(s, [
                {"product_id": p1.id, "qty": 2.5},
                {"product_id": p2.id, "qty": 10},
            ], wh="ANA", user="ali", doc_ref="IRS-ERR")
        assert stock.balance(s, p1.id, giris) == 0
        assert stock.balance(s, p2.id, giris) == 0

        res = receiving_document.commit_batch(s, [
            {"product_id": p1.id, "qty": 10},
            {"product_id": p2.id, "qty": 12.5},
        ], wh="ANA", user="ali", doc_ref="IRS-2026-01")
        assert res["count"] == 2
        assert res["total_qty"] == 22.5
        assert len(res["lots"]) == 2
        assert stock.balance(s, p1.id, giris) == 10
        assert stock.balance(s, p2.id, giris) == 12.5

        # Single undo rolls back the entire batch sharing the same op_id
        field_ops.undo(s, {"username": "ali", "role": "ADMIN"}, res["movement_id"])
        assert stock.balance(s, p1.id, giris) == 0
        assert stock.balance(s, p2.id, giris) == 0


def test_batch_rolls_back_if_later_row_fails_and_rejects_nonfinite_quantity(engine, monkeypatch):
    with session_scope(engine) as s:
        part = catalog.save_product(s, None, {"name": "Test valve", "code": "VLV-721", "unit": "adet"})
        pid = part.id
        location = stock.get_location(s, "ANA:GIRIS").id
        for invalid in ("inf", "nan", "10000001", "1.0004"):
            with pytest.raises(receiving_document.DocumentError):
                receiving_document.commit_batch(s, [{"product_id": pid, "qty": invalid}])
        original = stock.receive

        def fail_second(session, product_id, qty, *args, **kwargs):
            if qty == 2:
                raise stock.StockError("Test: second item failed")
            return original(session, product_id, qty, *args, **kwargs)

        monkeypatch.setattr(stock, "receive", fail_second)
        with pytest.raises(stock.StockError):
            receiving_document.commit_batch(s, [{"product_id": pid, "qty": 1}, {"product_id": pid, "qty": 2}])
        assert stock.balance(s, pid, location) == 0


def test_duplicate_file_hash_is_blocked_until_undone(engine):
    xlsx = _build_xlsx([
        ["Model", "Description", "Q'TY", "Unit"],
        ["DUP-01", "Part One", 6, "EA"],
    ])
    with session_scope(engine) as s:
        p = catalog.save_product(s, None, {"name": "Part One", "code": "DUP-01", "unit": "adet"})
        giris = stock.get_location(s, "ANA:GIRIS").id

        preview1 = receiving_document.review_document(s, receiving_document.read_document(xlsx, "inv.xlsx"))
        assert preview1["duplicate"] is None
        assert len(preview1["doc_hash"]) == 16

        res = receiving_document.commit_batch(
            s, [{"product_id": p.id, "qty": 6}], wh="ANA", user="ali", doc_hash=preview1["doc_hash"],
        )
        assert stock.balance(s, p.id, giris) == 6

        # Re-uploading exact same file flags duplicate immediately on preview and blocks commit
        preview2 = receiving_document.review_document(s, receiving_document.read_document(xlsx, "inv_copy.xlsx"))
        assert preview2["duplicate"] is not None
        assert preview2["duplicate"]["reason"] == "file"
        with pytest.raises(receiving_document.DocumentError, match="daha önce mal kabul edilmiş"):
            receiving_document.commit_batch(
                s, [{"product_id": p.id, "qty": 6}], wh="ANA", user="ali", doc_hash=preview2["doc_hash"],
            )
        assert stock.balance(s, p.id, giris) == 6

        # After undo, the same document can be received again cleanly
        field_ops.undo(s, {"username": "ali", "role": "ADMIN"}, res["movement_id"])
        assert stock.balance(s, p.id, giris) == 0
        preview3 = receiving_document.review_document(s, receiving_document.read_document(xlsx, "inv.xlsx"))
        assert preview3["duplicate"] is None
        receiving_document.commit_batch(
            s, [{"product_id": p.id, "qty": 6}], wh="ANA", user="ali", doc_hash=preview3["doc_hash"],
        )
        assert stock.balance(s, p.id, giris) == 6


def test_duplicate_doc_ref_and_same_day_multi_item_guards(engine):
    with session_scope(engine) as s:
        p1 = catalog.save_product(s, None, {"name": "Bolt M8", "code": "BOLT-M8", "unit": "adet"})
        p2 = catalog.save_product(s, None, {"name": "Nut M8", "code": "NUT-M8", "unit": "adet"})

        # 1. Duplicate doc_ref blocks even with a different file hash
        receiving_document.commit_batch(
            s, [{"product_id": p1.id, "qty": 10}], wh="ANA", user="ali",
            doc_ref="IRS-2026-55", doc_hash="aaaa1111bbbb2222",
        )
        with pytest.raises(receiving_document.DocumentError, match="belge numarasıyla daha önce"):
            receiving_document.commit_batch(
                s, [{"product_id": p1.id, "qty": 10}], wh="ANA", user="veli",
                doc_ref="irs 2026-55", doc_hash="cccc3333dddd4444",
            )

        # 2. Same-day identical multi-item list without doc_ref blocks a second photo of same paper
        receiving_document.commit_batch(
            s, [{"product_id": p1.id, "qty": 5}, {"product_id": p2.id, "qty": 15}],
            wh="ANA", user="ali", doc_ref="", doc_hash="1111222233334444",
        )
        with pytest.raises(receiving_document.DocumentError, match="son 24 saatte zaten"):
            receiving_document.commit_batch(
                s, [{"product_id": p2.id, "qty": 15}, {"product_id": p1.id, "qty": 5}],
                wh="ANA", user="ali", doc_ref="", doc_hash="5555666677778888",
            )

        # 3. Supplying a new distinct doc_ref lets a genuinely separate identical shipment through
        res = receiving_document.commit_batch(
            s, [{"product_id": p1.id, "qty": 5}, {"product_id": p2.id, "qty": 15}],
            wh="ANA", user="ali", doc_ref="IRS-SECOND-BOX", doc_hash="5555666677778888",
        )
        assert res["count"] == 2
