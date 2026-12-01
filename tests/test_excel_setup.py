# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Products (without stock) and machines from Excel: check first, nothing lost, stock never touched; the templates."""
from datetime import datetime
from io import BytesIO

import pytest
from openpyxl import Workbook, load_workbook
from sqlalchemy import func, select

from wms import authz
from wms.db import init_db, make_engine, session_scope
from wms.models import Category, Machine, Movement, PickValue, Product
from wms.services import catalog, maintenance, stock
from wms.services import excel_setup as xs

IFS = "1-02-03-00000-0{:04d}"
HEAD = ["Ürün kodu *", "Ürün adı *", "IFS kodu *", "Marka *  ▼", "Kategori *", "Birim *", "Özellik 1", "Değer 1  ▼",
        "Özellik 2", "Değer 2"]
CATS = [["Kategori", "Özellik", "Tür", "Birim"], ["Kayış", "Uzunluk", "Sayı", "mm"], ["Kayış", "Tip", "Metin", ""]]


@pytest.fixture
def s(tmp_path):
    e = make_engine(f"sqlite:///{tmp_path / 't.db'}")
    init_db(e)
    with session_scope(e) as session:
        yield session
    e.dispose()


def book(rows, head=HEAD, sheet="Veri Girişi", cats=CATS) -> bytes:
    wb = Workbook()
    wb.active.title = "Örnek"                     # never read
    wb.active.append(head)
    wb.active.append(["ORNEK", "Örnek"])
    ws = wb.create_sheet(sheet)
    for r in (["Not"], [], head, *rows):
        ws.append(r)
    for r in cats or []:
        (wb["Kategoriler"] if "Kategoriler" in wb.sheetnames else wb.create_sheet("Kategoriler")).append(r)
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def row(n, code=None, **kw):
    d = {"name": f"Kayış {n}", "ifs": IFS.format(n), "brand": "ABC", "cat": "Kayış", "unit": "adet", "v1": 100 + n, "v2": "A", **kw}
    return [code or f"K-{n}", d["name"], d["ifs"], d["brand"], d["cat"], d["unit"], d.get("p1", "Uzunluk (mm)"), d["v1"],
            d.get("p2", "Tip"), d["v2"]]


def approve_all(s):
    assert catalog.decide_ifs_many(s, [(r["id"], r["request"]) for r in catalog.pending_ifs(s)], True)[1] == []


def issue(res):
    return {r["row"]: r["note"] for r in res["issues"]}


def test_check_writes_nothing_and_apply_is_repeatable(s):
    data = book([row(1), row(2, p1=None, p2=None, v1="12,5"), [None] * 10])      # no formula result saved: the n-th property
    res = xs.check(s, "products", data)
    assert (res["new"], res["total"], res["new_names"]) == (2, 2, [["Yeni kategoriler", ["Kayış"]], ["Yeni markalar", ["ABC"]]])
    assert [s.scalar(select(func.count()).select_from(m)) for m in (Product, Category, PickValue)] == [0, 0, 0]
    assert xs.apply(s, "products", data, "admin")["saved"] == 2
    p = s.scalar(select(Product).where(Product.code == "K-2"))
    assert p.specs == {"uzunluk": 12.5, "tip": "A"} and (p.ifs, p.ifs_request) == ("", IFS.format(2)) and p.sku == "KYS-0002" and p.category.name == "Kayış"
    assert [(f["label"], f["type"], f["unit"]) for f in p.category.fields] == [("Uzunluk", "number", "mm"), ("Tip", "text", "")]
    again = xs.check(s, "products", data)
    assert (again["new"], again["update"], again["same"]) == (0, 0, 2)
    assert s.scalar(select(func.count(Movement.id))) == 0


def test_update_keeps_empty_fields_stock_price_and_unit(s):
    xs.apply(s, "products", book([row(1)]), "admin")
    p = s.scalar(select(Product))
    approve_all(s)
    stock.receive(s, p.id, 5, "ANA", user="admin")
    p.price, p.description, p.active = 12.0, "eski", False
    s.flush()
    before = stock.totals(s, p.id)
    head = HEAD + ["Adet", "Fiyat"]
    res = xs.apply(s, "products", book([row(1, code="k-1", name="Yeni ad", ifs="", brand="", unit="", v1=None, v2="B") + [99, 5]],
                                       head), "admin")
    assert res["saved"] == 1 and res["ignored"] == ["Adet", "Fiyat"]
    assert (p.name, p.code, p.brand, p.ifs, p.unit) == ("Yeni ad", "K-1", "ABC", IFS.format(1), "adet")
    assert (p.price, p.description, p.active, p.specs) == (12.0, "eski", False, {"uzunluk": 101, "tip": "B"})
    assert stock.totals(s, p.id) == before and sum(before.values()) == 5 and stock.verify_balances(s) == []
    assert s.scalar(select(func.count(Movement.id))) == 1
    res = xs.check(s, "products", book([row(1, unit="kutu")]))
    assert res["error"] == 1 and "birimi değişemez" in issue(res)[4]
    assert xs.check(s, "products", book([row(1, name="Yeni ad", v2="B")]))["same"] == 1


def test_a_doubtful_ifs_code_is_left_out_but_the_product_is_saved(s):
    xs.apply(s, "products", book([row(1), row(2)]), "admin")
    approve_all(s)
    data = book([
        row(1, ifs=IFS.format(2), name="Yeni ad"),   # K-2's code
        row(9, ifs=IFS.format(1)),                   # a new product with K-1's code: never becomes K-1
        row(2, ifs=IFS.format(77)),                  # K-2 already has another one
        row(5, ifs=IFS.format(50)), row(6, ifs=IFS.format(50)),       # nobody knows which one is right
        row(7, ifs="1-02-03-00000-033"), row(8, ifs="yok")])
    res = xs.check(s, "products", data)
    notes = issue(res)
    assert (res["error"], res["note"], res["new"], res["update"], res["same"]) == (0, 7, 5, 1, 1)
    assert "başka üründe" in notes[4] and "başka üründe" in notes[5] and "başka bir kod" in notes[6]
    assert "7, 8" in notes[7] and "7, 8" in notes[8] and "hatalı" in notes[9] and "hatalı" in notes[10]
    xs.apply(s, "products", data, "admin")
    got = {p.code: p.ifs for p in s.scalars(select(Product))}
    assert got == {"K-1": IFS.format(1), "K-2": IFS.format(2), **{f"K-{n}": "" for n in (5, 6, 7, 8, 9)}}


@pytest.mark.parametrize("role", ["ADMIN", "ENGINEER"])
def test_ifs_codes_from_a_file_wait_for_approval(s, role):
    with authz.acting(role, "kisi"):
        xs.apply(s, "products", book([row(1)]), "kisi")
    p = s.scalar(select(Product))
    assert (p.ifs, p.ifs_request, p.ifs_request_by) == ("", IFS.format(1), "kisi")
    with authz.acting(role, "kisi"):
        assert xs.check(s, "products", book([row(1)]))["same"] == 1
        xs.apply(s, "products", book([row(1, name="Yeni ad")]), "kisi")                 # neither approved nor withdrawn
    assert (p.name, p.ifs, p.ifs_request) == ("Yeni ad", "", IFS.format(1))
    approve_all(s)
    with authz.acting("ENGINEER", "muh"):
        catalog._enter_ifs(s, p, IFS.format(9))
    with authz.acting(role, "kisi"):                                                    # the file has the approved code
        xs.apply(s, "products", book([row(1, name="Son ad")]), "kisi")
    assert (p.name, p.ifs, p.ifs_request) == ("Son ad", IFS.format(1), IFS.format(9))


def test_stock_code_finds_the_product_and_brand_is_completed(s):
    xs.apply(s, "products", book([row(1, ifs="", brand="")]), "admin")
    p = s.scalar(select(Product))
    sku = p.sku
    assert xs.apply(s, "products", book([row(1)]), "admin")["saved"] == 1         # the same product, completed
    assert (p.sku, p.ifs_request, p.brand) == (sku, IFS.format(1), "ABC") and s.scalar(select(func.count(Product.id))) == 1
    q = catalog.save_product(s, None, {"name": "Modelsiz", "category_id": p.category_id})     # no model: only its stock code
    head = HEAD + ["Stok kodu"]
    blank = [None, "Modelsiz yeni", "", "", "", "", None, None, None, None]
    res = xs.apply(s, "products", book([blank + [q.sku], blank + ["YOK-0001"], row(1) + [q.sku]], head), "admin")
    notes = issue(res)
    assert "Stok kodu bulunamadı" in notes[5] and "farklı ürünleri" in notes[6]
    assert res["saved"] == 1 and q.name == "Modelsiz yeni" and q.code == q.sku and catalog.model_of(q) == ""
    assert s.scalar(select(func.count(Product.id))) == 2


@pytest.mark.parametrize("change, text", [
    ({"v1": "uzun"}, "sayı olmalı"), ({"v1": "1.200"}, "belirsiz"), ({"v2": datetime(2026, 2, 1)}, "tarihe"),
    ({"v2": "#N/A"}, "Excel hatası"), ({"cat": "Yok"}, "kategorisi yok"), ({"unit": "düzine"}, "Birim listede yok"),
    ({"p2": "Renk"}, "kategorisinde yok"), ({"p2": "Uzunluk (mm)", "v2": 5}, "iki kez"), ({"name": ""}, "Ürün adı boş"),
    ({"brand": "x" * 61}, "çok uzun"), ({"cat": ""}, "Kategori boş")])
def test_wrong_cells_leave_only_their_row_out(s, change, text):
    res = xs.apply(s, "products", book([row(1, **change), row(2)]), "admin")
    assert res["saved"] == 1 and text in issue(res)[4]
    assert list(s.scalars(select(Product.code))) == ["K-2"]


def test_values_that_differ_only_in_punctuation_are_not_merged(s):
    res = xs.check(s, "products", book([row(1, v2="M1.5"), row(2, v2="M15"), row(3, v2="m 1.5")]))
    assert res["new"] == 2 and "karışıyor" in issue(res)[5]


def test_category_unit_conflict_and_duplicate_rows(s):
    xs.apply(s, "products", book([row(1)]), "admin")
    cm = [CATS[0], ["Kayış", "Uzunluk", "Sayı", "cm"], ["Kayış", "Renk", "Metin", ""]]
    res = xs.check(s, "products", book([row(2, p1="Uzunluk", v2=None)], cats=cm))
    assert "birim farklı" in issue(res)[4]
    res = xs.apply(s, "products", book([row(3, v1=None, p2="Renk", v2="Siyah"), row(4, code="K-3")], cats=cm), "admin")
    assert res["saved"] == 1 and "4. satırda" in issue(res)[5]
    assert [f["key"] for f in s.scalar(select(Category)).fields] == ["uzunluk", "tip", "renk"]    # added, nothing lost


def test_failure_while_saving_cancels_everything(tmp_path, monkeypatch):
    e = make_engine(f"sqlite:///{tmp_path / 'x.db'}")
    init_db(e)
    real = catalog.save_product

    def broken(s, pid, data, actor=""):
        if data["code"] == "K-2":
            raise catalog.CatalogError("deneme")
        return real(s, pid, data, actor=actor)

    monkeypatch.setattr(catalog, "save_product", broken)
    with pytest.raises(xs.ExcelSetupError, match="5. satır"), session_scope(e) as s:
        xs.apply(s, "products", book([row(1), row(2)]), "admin")
    with session_scope(e) as s:
        assert s.scalar(select(func.count(Product.id))) == s.scalar(select(func.count(Category.id))) == 0
    e.dispose()


def picture(color="red", size=(2000, 1000)):
    from openpyxl.drawing.image import Image as XlImage
    from PIL import Image
    buf = BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    buf.seek(0)
    return XlImage(buf)


def with_pictures(rows, places, head=HEAD + ["Ürün görseli", "Ürün etiketi", "Tedarikçi etiket görseli"]):
    wb = load_workbook(BytesIO(book(rows, head=head)))
    for n, cell in enumerate(places):
        wb["Veri Girişi"].add_image(picture(("red", "green", "blue", "white")[n % 4]), cell)
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


@pytest.fixture
def photos(tmp_path, monkeypatch):
    monkeypatch.setattr(maintenance, "PHOTO_DIR", tmp_path / "foto")
    return tmp_path / "foto"


def test_pictures_fill_only_the_empty_photo_places(s, photos):
    from PIL import Image
    data = with_pictures([row(1), row(2)], ["K4", "L4", "M4", "L5"])
    res = xs.check(s, "products", data)
    assert (res["new"], res["photos"], res["ignored"], photos.exists()) == (2, 4, [], False)      # the check writes nothing
    res = xs.apply(s, "products", data, "admin")
    assert (res["saved"], res["photos_saved"], res["photo_errors"]) == (2, 4, [])
    a, b = (s.scalar(select(Product).where(Product.code == c)) for c in ("K-1", "K-2"))
    sizes = [Image.open(maintenance.photo_path(a, n)).size for n in (1, 2, 3)]
    assert sizes == [(1000, 500), (1600, 800), (1600, 800)]                                       # labels stay readable
    red, green, blue = (Image.open(maintenance.photo_path(a, n)).getpixel((5, 5)) for n in (1, 2, 3))
    assert red[0] > 200 and green[1] > 100 and blue[2] > 200                                      # each in its own place
    assert [bool(maintenance.photo_path(b, n)) for n in (1, 2, 3)] == [False, True, False]
    old = a.photo
    again = xs.check(s, "products", with_pictures([row(1), row(2)], ["K4", "K5"]))
    assert (again["same"], again["update"], again["photos"]) == (1, 1, 1)                         # a saved photo is kept
    xs.apply(s, "products", with_pictures([row(1), row(2)], ["K4", "K5"]), "admin")
    assert a.photo == old and maintenance.photo_path(b, 1) and len(list(photos.iterdir())) == 5
    assert stock.verify_balances(s) == [] and s.scalar(select(func.count(Movement.id))) == 0


def test_pictures_that_cannot_be_used_are_reported(s, photos, monkeypatch):
    res = xs.check(s, "products", with_pictures([row(1)], ["K4", "K4", "A4", "K9"]))
    assert res["photos"] == 1 and issue(res)[4].startswith("2 resim alınmadı") and issue(res)[9] == "Ürün adı boş"
    real = maintenance._store_photo
    monkeypatch.setattr(maintenance, "_store_photo", lambda src, stem, size: real(src, stem, size) if stem.endswith("_1")
                        else real(BytesIO(b"broken"), stem, size))
    res = xs.apply(s, "products", with_pictures([row(1)], ["K4", "L4"]), "admin")
    assert (res["saved"], res["photos_saved"], res["photo_errors"]) == (1, 1, [4])


def test_cancelled_or_failed_import_leaves_no_picture_files(s, photos, monkeypatch):
    data = with_pictures([row(1), row(2)], ["K4", "K5"])
    jobs = xs.photo_jobs(s, "products", data)
    with pytest.raises(xs.ExcelSetupError):
        xs.stage_photos(data, jobs, lambda done, total: done < 2)
    assert list(photos.iterdir()) == []
    monkeypatch.setattr(catalog, "save_product", lambda *a, **k: (_ for _ in ()).throw(catalog.CatalogError("dur")))
    with pytest.raises(xs.ExcelSetupError):
        xs.apply(s, "products", data, "admin")
    assert list(photos.iterdir()) == []


def picture_files(folder, *names):
    from PIL import Image
    folder.mkdir(exist_ok=True)
    for n in names:
        Image.new("RGB", (40, 30), "red").save(folder / n, "JPEG")
    return folder


def test_pictures_come_from_the_folder_beside_the_workbook(s, photos, tmp_path):
    folder = picture_files(tmp_path / "Resimler", "k-1.JPG", "K-1_etiket.jpg", "K-1_tedarikci.jpg", "A-B_2.jpg", "depo foto.jpg",
                           "baska.jpg")
    (folder / "not.txt").write_text("x")
    head = HEAD + ["Ürün görseli", "Ürün etiketi"]
    data = book([row(1), row(2, code="A/B"), row(3) + ["Depo Foto"], row(4) + [None, "yok.jpg"]], head=head)
    res = xs.check(s, "products", data, folder)
    assert (res["new"], res["photos"], res["unused_files"]) == (4, 5, ["baska.jpg"])
    assert issue(res) == {7: "Resim dosyası bulunamadı: yok.jpg"}
    res = xs.apply(s, "products", data, "admin", folder=folder)
    assert (res["photos_saved"], res["photo_errors"]) == (5, [])
    got = {p.code: [n for n in (1, 2, 3) if maintenance.photo_path(p, n)] for p in s.scalars(select(Product))}
    assert got == {"K-1": [1, 2, 3], "A/B": [2], "K-3": [1], "K-4": []}
    assert sorted(f.name for f in folder.iterdir())[0] == "A-B_2.jpg" and len(list(folder.iterdir())) == 7       # only read
    assert xs.check(s, "products", data, folder)["photos"] == 0
    assert issue(xs.check(s, "products", data))[7] == "Resim dosyası bulunamadı: yok.jpg"              # the web: no folder


def test_a_picture_file_that_fits_two_places_is_not_used(s, photos, tmp_path):
    folder = picture_files(tmp_path / "Resimler", "K-1_2.jpg", "A-B.jpg", "K-5.jpg", "K-5_urun.jpg", "K-6.jpg")
    rows = [row(1), row(2, code="K-1_2"), row(3, code="A/B"), row(4, code="A:B"), row(5), row(6)]
    data = with_pictures(rows, ["K9"])                                            # K-6 has a picture in its cell too
    res = xs.check(s, "products", data, folder)
    notes = issue(res)
    assert res["photos"] == 1 and res["unused_files"] == []
    assert all("birden çok ürüne uyuyor" in notes[n] for n in (4, 5, 6, 7))
    assert "birden çok dosya" in notes[8] and "hücredeki alındı" in notes[9]
    outside = book([row(7) + ["../gizli.jpg"]], head=HEAD + ["Ürün görseli"])
    picture_files(tmp_path, "gizli.jpg")
    assert xs.check(s, "products", outside, folder)["photos"] == 0               # never outside the folder


def test_pictures_placed_in_cells_are_found():
    """Excel's "place in cell" pictures: cell vm → value metadata → rich value → relation → file."""
    from zipfile import ZipFile

    from wms.services import excel_pictures
    main = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rel = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    rels = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{}</Relationships>').format
    one = '<Relationship Id="{}" Type="http://x/{}" Target="{}"/>'.format
    parts = {
        "xl/workbook.xml": f'<workbook {main} {rel}><sheets><sheet name="S" sheetId="1" r:id="rId1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": rels(one("rId1", "worksheet", "worksheets/sheet1.xml")),
        "xl/worksheets/sheet1.xml": f'<worksheet {main}><sheetData><row r="7"><c r="AB7" t="e" vm="2"><v>#VALUE!</v></c>'
                                    '<c r="C7" t="e" vm="1"><v>#VALUE!</v></c><c r="D7"><v>5</v></c></row></sheetData></worksheet>',
        "xl/metadata.xml": f'<metadata {main}><metadataTypes count="2"><metadataType name="XLDAPR"/>'
                           '<metadataType name="XLRICHVALUE"/></metadataTypes>'
                           '<futureMetadata name="XLRICHVALUE" count="2"><bk><extLst><ext><rvb i="0"/></ext></extLst></bk>'
                           '<bk><extLst><ext><rvb i="1"/></ext></extLst></bk></futureMetadata>'
                           '<valueMetadata count="2"><bk><rc t="2" v="1"/></bk><bk><rc t="2" v="0"/></bk></valueMetadata></metadata>',
        "xl/richData/rdrichvalue.xml": '<rvData xmlns="u"><rv s="0"><v>1</v><v>5</v></rv><rv s="0"><v>0</v><v>5</v></rv></rvData>',
        "xl/richData/rdrichvaluestructure.xml": '<rvStructures xmlns="u"><s t="_localImage"><k n="_rvRel:LocalImageIdentifier" '
                                                't="i"/><k n="CalcOrigin" t="i"/></s></rvStructures>',
        "xl/richData/richValueRel.xml": f'<richValueRels xmlns="u" {rel}><rel r:id="rId1"/><rel r:id="rId2"/></richValueRels>',
        "xl/richData/_rels/richValueRel.xml.rels": rels(one("rId1", "image", "../media/a.png") + one("rId2", "image", "../media/b.png")),
        "xl/media/a.png": "a", "xl/media/b.png": "b"}

    def packed(**change):
        out = BytesIO()
        with ZipFile(out, "w") as z:
            for name, text in {**parts, **change}.items():
                z.writestr(name, text)
        return out.getvalue()
    # vm 1 → block 1 → value 1 → relation 0 (a); vm 2 → block 0 → value 0 → relation 1 (b)
    assert excel_pictures.cells(packed(), "S") == {(7, 2): ["xl/media/a.png"], (7, 27): ["xl/media/b.png"]}
    assert excel_pictures.cells(packed(), "yok") == {}
    with pytest.raises(ValueError):
        excel_pictures.cells(packed(**{"xl/metadata.xml": "<broken"}), "S")


def test_machines_new_update_and_errors(s):
    maintenance.save_machine(s, None, "Pres 1", "Hat 1", "not", station="2", plate={"Frekans": "50 Hz"})
    head = ["Makine adı *", "Hat / bölüm", "İstasyon", "Üretici", "Model", "Seri no", "Not", "Gerilim (AC)", "Nominal güç (kW)", "Renk"]
    data = book([["pres 1", "", "", "SMC", "", 123, "", "400 V", "15 kW", "mavi"], ["Fırın", "hat 1", "1", "", "", "", "", "", 7.5],
                 ["FIRIN 2", "Hat 2", "", "", "", "", "", "", "çok"], ["fırın"], [None, "Hat 3"]], head, "Makineler", None)
    res = xs.check(s, "machines", data)
    assert (res["new"], res["update"], res["error"], res["ignored"]) == (1, 1, 3, ["Renk"])
    assert s.scalar(select(func.count(Machine.id))) == 1
    assert xs.apply(s, "machines", data, "admin")["saved"] == 2
    m = maintenance.get_machine(s, "Pres 1")
    assert (m.name, m.line, m.station, m.note, m.maker, m.serial) == ("Pres 1", "Hat 1", "2", "not", "SMC", "123")
    assert m.plate == {"Frekans": "50 Hz", "Gerilim (AC)": "400 V", "Nominal güç": "15 kW"}
    new = maintenance.get_machine(s, "Fırın")
    assert new.line == "Hat 1" and new.plate == {"Nominal güç": "7,5 kW"}         # the list's spelling of the line
    again = xs.check(s, "machines", data)
    assert (again["new"], again["update"], again["same"]) == (0, 0, 2)


@pytest.mark.parametrize("kind", ["products", "machines"])
def test_template_round_trip(s, tmp_path, kind):
    catalog.save_category(s, None, "Kayış", catalog.parse_fields("Uzunluk|sayı|mm\nTip|metin|"))
    path = str(tmp_path / "t.xlsx")
    xs.template(s, kind, path)
    assert xs.check(s, kind, path)["total"] == 0                                  # empty rows and the example are not data
    other = "machines" if kind == "products" else "products"
    with pytest.raises(xs.ExcelSetupError, match="Başlık satırı"):
        xs.check(s, other, path)
    wb = load_workbook(path)
    ws = wb[xs.SHEET[kind]]
    values = ["K-1", "Kayış 1", IFS.format(1), "ABC", "Kayış", "adet"] if kind == "products" else ["Pres 1", "Hat 1"]
    for i, v in enumerate(values, 1):
        ws.cell(xs.HEADER_ROW + 1, i, v)
    if kind == "products":
        ws.cell(xs.HEADER_ROW + 1, 11, "480")                                     # Değer 1; the name is an uncalculated formula
        assert str(ws.cell(xs.HEADER_ROW + 1, 10).value).startswith("=IF(")
    wb.save(path)
    assert xs.apply(s, kind, path, "admin")["saved"] == 1
    if kind == "products":
        assert s.scalar(select(Product)).specs == {"uzunluk": 480}


def edit(path, change, sheet="Veri Girişi"):
    """Opens the downloaded file, gives {stock code: {column title: cell}} to `change` and saves it."""
    wb = load_workbook(path)
    ws = wb[sheet]
    col = {str(c.value).strip(" *"): c.column for c in ws[xs.HEADER_ROW] if c.value}
    rows = {r[col["Stok kodu"] - 1].value: {t: r[i - 1] for t, i in col.items()} for r in ws.iter_rows(min_row=xs.HEADER_ROW + 1)
            if r[col["Stok kodu"] - 1].value}
    change(rows)
    wb.save(path)
    return rows


def test_products_are_downloaded_corrected_and_imported_again(s, tmp_path):
    xs.apply(s, "products", book([row(1), row(2, v1=12.5), row(3, code="K-1", brand="Diğer")]), "admin")
    cat = s.scalar(select(Category))
    plain = catalog.save_product(s, None, {"name": "=Modelsiz", "category_id": cat.id, "price": 9, "specs": {"tip": "A"}})
    off = catalog.save_product(s, None, {"name": "Pasif", "category_id": cat.id, "active": False})
    a = s.scalar(select(Product).where(Product.code == "K-1", Product.brand == "ABC"))
    stock.receive(s, a.id, 5, "ANA", user="admin")
    path = str(tmp_path / "u.xlsx")
    xs.template(s, "products", path, filled=True)
    res = xs.check(s, "products", path)
    assert (res["same"], res["new"], res["update"], res["issues"], res["changes"]) == (4, 0, 0, [], [])     # nothing is lost
    old_sku = {p.id: p.sku for p in s.scalars(select(Product))}

    def change(rows):
        assert off.sku not in rows and rows[plain.sku]["Ürün kodu"].value is None
        assert rows[plain.sku]["Ürün adı"].value == "=Modelsiz" and rows[plain.sku]["Ürün adı"].data_type == "s"
        rows[a.sku]["Ürün kodu"].value, rows[a.sku]["Marka"].value = "K-100", "Yeni Marka"
        rows[a.sku]["Değer 1"].value = 250
        rows[plain.sku]["Ürün adı"].value, rows[plain.sku]["Ürün kodu"].value = "Modeli belli", "M-5"
    edit(path, change)
    res = xs.check(s, "products", path)
    assert (res["same"], res["new"], res["update"], res["issues"]) == (2, 0, 2, [])
    assert {tuple(x[0] for x in r["fields"]) for r in res["changes"]} == {("Ürün kodu", "Marka", "Uzunluk"), ("Ürün kodu", "Ürün adı")}
    assert ["Uzunluk", "101", "250"] in [f for r in res["changes"] for f in r["fields"]]
    assert xs.apply(s, "products", path, "admin")["saved"] == 2
    assert (a.code, a.brand, a.specs["uzunluk"]) == ("K-100", "Yeni Marka", 250) and (plain.code, plain.price) == ("M-5", 9)
    assert {p.id: p.sku for p in s.scalars(select(Product))} == old_sku                     # no new product, same stock codes
    assert stock.totals(s, a.id) and stock.verify_balances(s) == [] and s.scalar(select(func.count(Movement.id))) == 1
    with pytest.raises(xs.ExcelSetupError):
        xs.template(s, "machines", path, filled=True)


def test_the_download_has_the_ifs_codes(s, tmp_path):
    xs.apply(s, "products", book([row(1), row(2)]), "admin")                            # one approved, one waiting
    p = s.scalar(select(Product).where(Product.code == "K-1"))
    catalog.decide_ifs(s, p.id, p.ifs_request, True)
    for role in ("ADMIN", "ENGINEER"):
        path = str(tmp_path / f"{role}.xlsx")
        with authz.acting(role, "x"):
            xs.template(s, "products", path, filled=True)
            res = xs.check(s, "products", path)
        text = str([c.value for r in load_workbook(path)["Veri Girişi"].iter_rows() for c in r])
        assert IFS.format(1) in text and IFS.format(2) in text and res["same"] == 2
    with authz.acting("OPERATOR", "op"), pytest.raises(xs.ExcelSetupError):
        xs.template(s, "products", str(tmp_path / "op.xlsx"), filled=True)


def test_codes_that_would_clash_are_refused(s, tmp_path):
    xs.apply(s, "products", book([row(1), row(2), row(3)]), "admin")
    path, sku = str(tmp_path / "u.xlsx"), {p.code: p.sku for p in s.scalars(select(Product))}
    xs.template(s, "products", path, filled=True)

    def change(rows):
        rows[sku["K-1"]]["Ürün kodu"].value = "K-2"                                   # another product's code
        rows[sku["K-3"]]["Ürün kodu"].value = "YENI-1"
    edit(path, change)
    res = xs.apply(s, "products", path, "admin")
    assert res["saved"] == 1 and "farklı ürünleri" in next(iter(issue(res).values()))
    head = HEAD + ["Stok kodu"]
    res = xs.check(s, "products", book([row(1, code="AYNI") + [sku["K-1"]], row(2, code="AYNI") + [sku["K-2"]]], head))
    assert (res["update"], res["error"]) == (1, 1) and "Aynı marka ve ürün kodu 4. satırda" in issue(res)[5]


def test_a_product_code_is_not_needed(s):
    data = book([row(1, code=" ", brand="", ifs="", name="Rekor 6-10"), row(2, code=" ", brand="", ifs="", name="Rekor 610")])
    data_again = book([row(1, code=" ", brand="", ifs="", name="REKOR  6-10", v1=999)])
    assert xs.apply(s, "products", data, "admin")["saved"] == 2                       # punctuation matters: two products
    assert all(p.code == p.sku for p in s.scalars(select(Product)))
    assert xs.check(s, "products", data)["same"] == 2
    res = xs.check(s, "products", data_again)
    assert (res["new"], res["update"]) == (0, 1)                                      # found by its name, not added twice
    twice = row(1, code=" ", brand="", ifs="", name="Yeni")
    assert "satırda da var" in issue(xs.check(s, "products", book([twice, twice])))[5]
    xs.apply(s, "products", book([row(5, name="Aynı ad")]), "admin")
    res = xs.check(s, "products", book([row(6, code=" ", ifs="", name="Aynı ad")]))
    assert res["new"] == 1 and "yeni ürün olarak eklenir" in issue(res)[4]           # the other one has a model
    cat = s.scalar(select(Category))
    for _ in range(2):
        catalog.save_product(s, None, {"name": "İkiz", "category_id": cat.id})
    res = xs.check(s, "products", book([row(7, code=" ", brand="", ifs="", name="İkiz")]))
    assert "stok kodunu yazın" in issue(res)[4]


def test_all_problems_of_a_row_are_shown_and_saved_as_a_list(s, tmp_path):
    xs.apply(s, "products", book([row(1)]), "admin")
    res = xs.check(s, "products", book([row(1, v1=500), row(2, unit="düzine", v1="uzun", v2="#N/A"), row(3, ifs="yok")]))
    assert all(x in issue(res)[5] for x in ("Birim listede yok", "sayı olmalı", "Excel hatası"))
    path = xs.save_report(res, str(tmp_path / "liste.xlsx"))
    rows = [r for r in load_workbook(path).active.iter_rows(values_only=True) if isinstance(r[0], int)]
    assert [(r[0], r[1]) for r in rows] == [(5, "Hatalı"), (6, "Uyarı"), (4, "Güncellenecek")]
    assert rows[2][3] == "Uzunluk: 101 → 500"


def test_permission_and_wrong_files(s):
    with pytest.raises(xs.ExcelSetupError, match="xlsx"):
        xs.check(s, "products", b"not an excel file")
    with pytest.raises(xs.ExcelSetupError):
        xs.check(s, "users", book([row(1)]))
    with authz.acting("OPERATOR", "op"):
        for call in (lambda: xs.check(s, "products", book([row(1)])), lambda: xs.apply(s, "products", book([row(1)]), "op")):
            with pytest.raises(xs.ExcelSetupError):
                call()
    assert s.scalar(select(func.count(Product.id))) == 0


def test_desktop_check_dialog_and_backup(tmp_path, monkeypatch):
    from PyQt6.QtWidgets import QApplication, QFileDialog
    QApplication.instance() or QApplication([])
    from wms.services import auth
    from wms.ui import excel_import as ui
    from wms.ui.base import Context
    e = make_engine(f"sqlite:///{tmp_path / 'ui.db'}")
    init_db(e)
    with session_scope(e) as s:
        user = auth.user_dict(auth.create_user(s, "yonetici", "Y", "ADMIN", "parola1234", actor="test"))
    ctx = Context(e, user)
    messages, backups, answer = [], [], []
    monkeypatch.setattr(ctx, "ok", lambda *a: messages.append(("ok", a[0])))
    monkeypatch.setattr(ctx, "fail", lambda *a: messages.append(("fail", a[0])))
    monkeypatch.setattr(xs, "backup_before", lambda _e: backups.append(1))
    path = tmp_path / "urunler.xlsx"
    path.write_bytes(book([row(1), row(2, ifs="yok")]))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(path), "")))

    def fake_exec(dlg):
        assert dlg.ok.text() == "2 kaydı aktar" and dlg.table.rowCount() == 1 and not backups
        return answer[-1]

    monkeypatch.setattr(ui.ImportDialog, "exec", fake_exec)
    for accepted, count in ((ui.QDialog.DialogCode.Rejected, 0), (ui.QDialog.DialogCode.Accepted, 2)):
        answer.append(accepted)
        ui.run_import(None, ctx, "products")
        with session_scope(e) as s:
            assert s.scalar(select(func.count(Product.id))) == count and len(backups) == bool(count)
    assert messages == [("ok", "2 kayıt aktarıldı")]
    path.write_bytes(b"x")
    ui.run_import(None, ctx, "products")
    assert messages[-1][0] == "fail" and len(backups) == 1
    e.dispose()


def test_web_actions_use_the_same_service(tmp_path, monkeypatch):
    import base64

    from wms.services import web_pages
    e = make_engine(f"sqlite:///{tmp_path / 'w.db'}")
    init_db(e)
    backups = []
    monkeypatch.setattr(xs, "backup_before", lambda _e: backups.append(1))
    admin, operator = {"username": "admin", "role": "ADMIN"}, {"username": "op", "role": "OPERATOR"}
    body = {"kind": "products", "data": "data:x;base64," + base64.b64encode(book([row(1), row(2, ifs="yok")])).decode()}
    with session_scope(e) as s:
        res = web_pages.call(s, admin, "excel_setup", "w", body)
        assert (res["new"], res["note"]) == (2, 1) and s.scalar(select(func.count(Product.id))) == 0 and not backups
        assert web_pages.call(s, admin, "excel_setup", "w", {**body, "apply": True})["saved"] == 2
        assert len(backups) == 1
        for name in ("template_products", "template_machines", "template_filled"):
            fname, data = web_pages.export_file(s, name, {}, admin)
            assert fname.endswith(".xlsx") and data[:2] == b"PK"
            with pytest.raises(web_pages.PageError):
                web_pages.export_file(s, name, {}, operator)
        for bad in ({**body, "data": ""}, {**body, "data": "!!"}):
            with pytest.raises(web_pages.PageError):
                web_pages.call(s, admin, "excel_setup", "w", bad)
        with pytest.raises(web_pages.PageError):
            web_pages.call(s, operator, "excel_setup", "w", body)
    e.dispose()


def test_standard_dialog_buttons_are_turkish():
    from PyQt6.QtWidgets import QApplication, QDialogButtonBox
    app = QApplication.instance() or QApplication([])
    from PyQt6.QtCore import QTranslator

    from wms import i18n
    had = app.findChild(QTranslator, "qtbase_tr") is not None
    assert i18n._qt_turkish() and i18n._qt_turkish()                       # installed once
    b = QDialogButtonBox.StandardButton
    box = QDialogButtonBox(b.Ok | b.Cancel | b.Yes | b.No)
    texts = {x.text().replace("&", "") for x in box.buttons()}
    if not had:                                                            # the other tests keep Qt's default texts
        tr = app.findChild(QTranslator, "qtbase_tr")
        app.removeTranslator(tr)
        tr.setParent(None)
    assert texts == {"Tamam", "İptal", "Evet", "Hayır"}
