# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
import base64

import pytest

from wms.db import session_scope
from wms.services import catalog, receiving_document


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
        assert base64.b64decode(found["pages"][0]["image"]).startswith(b"\xff\xd8")
        assert "UNKNOWN-X" in found["pages"][0]["text"]
    with pytest.raises(receiving_document.DocumentError):
        receiving_document.read_document(b"invalid document")
