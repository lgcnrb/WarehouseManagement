# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Installation check: `WarehouseManagement.exe --selftest` (or `python run.py --selftest`).

Runs the main parts of the app on a temporary database: database + guards, a stock movement, label PDF, ZPL,
Excel report, SVG icon, printer list, main window. Does not touch real data.
The result is written to `selftest.txt` (and to the console if there is one); exit code 0 = success.
"""
import sys
import tempfile
import traceback
from pathlib import Path



def _need(ok, msg="") -> None:
    """Instead of assert: asserts are stripped when the package is compiled with -OO; the self-test must still check."""
    if not ok:
        raise AssertionError(msg or "denetim başarısız")


def _receipt_pdf(code: str) -> bytes:
    """One searchable PDF page using a standard font, including on headless runners."""
    text = f"BT /F1 18 Tf 36 180 Td ({code} 24 pcs) Tj ET".encode("ascii")
    objects = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 400 240] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(text)} >>\nstream\n".encode("ascii") + text + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    )
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{i} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets:
        pdf.extend(f"{offset:010} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    return bytes(pdf)


def run(report: str | None = None) -> int:
    lines, ok = [], True

    def step(name, fn):
        nonlocal ok
        try:
            r = fn()
            lines.append(f"[ OK ] {name}" + (f" — {r}" if r else ""))
        except Exception as e:
            ok = False
            lines.append(f"[HATA] {name} — {e}\n{traceback.format_exc()}")

    tmp = Path(tempfile.mkdtemp(prefix="wms_selftest_"))
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv[:1])
    from .config import VERSION
    from .db import health_check, init_db, make_engine, session_scope
    eng = make_engine(f"sqlite:///{tmp / 'test.db'}")
    st = {}

    def db():
        init_db(eng)
        problems = health_check(eng)
        _need(not problems, problems)
        from . import seal
        if getattr(sys, "frozen", False):           # a package must carry the real seal keys (not the dev keys)
            _need(seal.KEY_SOURCE == "build", f"mühür anahtarları pakette değil ({seal.KEY_SOURCE})")
        return f"şema + korumalar · mühür anahtarı: {seal.KEY_SOURCE}"

    def stock_flow():
        from .services import auth, catalog, stock
        with session_scope(eng) as s:
            auth.create_user(s, "selftest", "Self Test", "ADMIN", "Selftest123!")
            p = catalog.save_product(s, None, {"brand": "TEST", "code": "VLV-2784", "name": "Deneme"})
            stock.receive(s, p.id, 5, user="selftest")
            st["sku"] = p.sku
            st["manufacturer_code"] = p.code
            return f"{p.sku} +5"

    def label_pdf():
        from .services import label_templates as lt, zpl
        from .ui import label_render as lr
        from .services import labels
        payload = labels.item_payload(st["sku"], "", 5, maker="T1")
        _need(labels.parse_scan(payload)[1] == {"sku": st["sku"], "maker": "T1", "batch": None, "qty": 5.0})
        items = [{"kind": "item", "payload": payload, "sku": st["sku"], "name": "Deneme",
                  "batch": None, "qty_text": "5 adet", "maker": "TEST T1"}]
        pages = lr.save_pdf(str(tmp / "etiket.pdf"), lt.PRESETS[0], items)
        roll = next(t for t in lt.PRESETS if t.sheet == "roll")
        _need("^XA" in zpl.render(roll, items))
        return f"{pages} sayfa PDF + ZPL"

    def excel():
        from .services import report_builder as rb, report_export as rx
        from datetime import date, timedelta
        with session_scope(eng) as s:
            key = next(iter(rb.REPORTS))
            r = rb.build(s, key, rb.Params(date.today() - timedelta(days=30), date.today()))
        rx.to_excel(r, str(tmp / "rapor.xlsx"))
        return key

    def receipt_document():
        from .services import receiving_document, stock

        paper = tmp / "receipt.pdf"
        paper.write_bytes(_receipt_pdf(st["sku"]))

        def verify_document(path):
            pages = receiving_document.read_document(path.read_bytes())
            with session_scope(eng) as s:
                prior = stock.stock_rows(s)
                result = receiving_document.review_document(s, pages)
                _need([(row["sku"], row["qty"]) for row in result["rows"]] == [(st["sku"], 24)],
                      "belge ürün ve miktar eşleşmesi başarısız")
                _need(stock.stock_rows(s) == prior, "belge önizlemesi stoğu değiştirdi")

        verify_document(paper)
        if sys.platform == "win32":
            from winrt.windows.media.ocr import OcrEngine

            if OcrEngine.try_create_from_user_profile_languages() is not None:
                from PIL import Image, ImageDraw, ImageFont

                photo = tmp / "receipt.png"
                image = Image.new("RGB", (1100, 260), "white")
                ImageDraw.Draw(image).text((35, 42), st["manufacturer_code"] + "   24 pcs",
                                           font=ImageFont.load_default(size=55), fill="black")
                image.save(photo, "PNG")
                verify_document(photo)
                return "PDF + fotoğraf OCR · stok değişmedi"
        return "PDF · stok değişmedi"

    def maint():
        from datetime import date
        from .services import mailer, maintenance as mt, report_builder as rb, stock
        from .models import Product
        from sqlalchemy import select
        with session_scope(eng) as s:
            pid = s.scalar(select(Product.id).where(Product.sku == st["sku"]))
            mt.save_machine(s, None, "Test makinesi")
            no = mt.create_order(s, [(pid, 2)], "Test").no
            stock.receive(s, pid, 2, batch="", order_no=no, user="selftest")
            stock.issue(s, pid, 1, "ANA:GIRIS", ref="Test makinesi", receiver="Test", user="selftest")
            mt.learn_part(s, "Test makinesi", pid)
            _need(mt.orders(s)[0]["status"] == "TAMAM" and pid in mt.parts_of(s, "Test makinesi"))
            rb.build(s, "replacement_interval", rb.Params(date.today(), date.today()))
            mailer.build_summary(s)
        return "makine · sipariş · rapor · e-posta özeti"

    def ui():
        from .ui.app_icon import app_icon
        from .ui.theme import apply_theme
        from .services import rawprint
        _need(not app_icon().isNull())
        from .ui import icons                      # are icons really drawn (is the SVG image plug-in in the package)
        img = icons.pixmap("box", "#FF0000", 24).toImage()
        _need(any(img.pixelColor(x, y).alpha() > 0 for x in range(img.width()) for y in range(img.height())))
        apply_theme(app, "light")
        from .ui.base import Context
        from .ui.main_window import MainWindow
        from .services import auth
        from .models import User
        from sqlalchemy import select
        with session_scope(eng) as s:
            user = auth.user_dict(s.scalar(select(User).where(User.username == "selftest")))
        w = MainWindow(Context(eng, user), app)
        w.grab()
        w.close()
        from . import help as hp                    # the guide must be found in the package (docs/ next to the exe)
        g = hp.guide_file()
        _need(g is not None or not getattr(sys, "frozen", False), "kullanım kılavuzu pakette yok")
        hp.guide_html_file()
        return f"ana pencere · kılavuz · {len(rawprint.printers())} yazıcı"

    def web():
        """Built-in web UI in the package: TLS certificate, HTTPS server, the page files (wms/web/static)."""
        import ssl
        import urllib.request
        from .web.server import WebServer
        srv = WebServer(eng, tmp / "data", port=0, host="127.0.0.1")
        srv.start()
        try:
            ctx = ssl.create_default_context(cafile=str(tmp / "data" / "web" / "cert.pem"))
            ctx.check_hostname = False                  # 127.0.0.1 is in the certificate; the chain itself is verified
            with urllib.request.urlopen(f"https://127.0.0.1:{srv.port}/", context=ctx, timeout=15) as r:
                page = r.read()
            _need(b"app.js" in page, "web sayfası pakette yok")
        finally:
            srv.stop()
        return f"https · sertifika {srv.fingerprint[:12]}"

    lines.append(f"Depo Yönetimi {VERSION} öz denetim · {sys.version.split()[0]}"
                 + (" · paket" if getattr(sys, "frozen", False) else ""))
    for name, fn in (("Veritabanı", db), ("Stok hareketi", stock_flow), ("Etiket", label_pdf),
                     ("Mal kabul belgesi", receipt_document), ("Excel raporu", excel), ("Bakım modülü", maint),
                     ("Arayüz", ui), ("Web arayüzü", web)):
        step(name, fn)
    lines.append("SONUÇ: " + ("BAŞARILI" if ok else "BAŞARISIZ"))
    text = "\n".join(lines)
    eng.dispose()
    out = Path(report) if report else tmp / "selftest.txt"
    try:
        out.write_text(text, encoding="utf-8")
    except OSError:
        pass
    try:
        if sys.stdout is not None:
            print(text, flush=True)
    except (OSError, ValueError):                        # closed output or a letter it cannot write: the report file
        pass                                             # has the text, the result must not change
    return 0 if ok else 1
