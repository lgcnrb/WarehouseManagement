# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# SPDX-License-Identifier: MIT
"""Tests for product research prompts, offline extraction, paste review and batch enrichment."""
import json

import pytest

from wms.db import init_db, make_engine, session_scope
from wms.models import AuditLog, Category, Product
from wms.services import catalog, product_ai as pai, product_guide


@pytest.fixture
def db(tmp_path):
    eng = make_engine(f"sqlite:///{tmp_path / 'ai.db'}")
    init_db(eng)
    with session_scope(eng) as s:
        catalog.save_category(s, None, "Rulmanlar", catalog.parse_fields(
            "İç çap|sayı|mm\nDış çap|sayı|mm\nGenişlik|sayı|mm\nSızdırmazlık|metin|"
        ), "RLM")
        catalog.save_category(s, None, "Bağlantı elemanları", catalog.parse_fields(
            "Parça türü|metin|\nDiş ölçüsü|metin|\nUzunluk|sayı|mm"
        ), "BGL")
        catalog.save_category(s, None, "06.1.03 Senkron Triger Kayışları", catalog.parse_fields(
            "Profil|metin|\nHatve|sayı|mm\nGenişlik|sayı|mm\nUzunluk|sayı|mm"
        ), "06.1.03")
        catalog.save_category(s, None, "03.1.02 Kapasitif ve İndüktif Sensörler", catalog.parse_fields(
            "Algılama tipi|metin|\nBesleme gerilimi|sayı|V\nKoruma sınıfı|metin|"
        ), "03.1.02")
    yield eng
    eng.dispose()


def test_local_analyzer_extracts_iso_bearing_and_suggests_new_fields(db):
    with session_scope(db) as s:
        cats = catalog.list_categories(s)
        res = pai.analyze_local({"name": "SKF 6204-2RS/C3 bilyalı rulman", "brand": "", "code": "6204-2RS"}, cats)
    assert res["source"] == "local"
    assert res["brand"] == "SKF"
    assert res["category_name"] == "Rulmanlar"
    assert res["specs"][catalog.slug("İç çap")] == "20"
    assert res["specs"][catalog.slug("Dış çap")] == "47"
    assert res["specs"][catalog.slug("Genişlik")] == "14"
    assert res["specs"][catalog.slug("Sızdırmazlık")] == "2RS"
    # İç boşluk (C3) is not defined on Rulmanlar yet -> suggested as new_category_fields
    assert any(f["label"] == "İç boşluk" and f["value"] == "C3" for f in res["new_category_fields"])


def test_local_analyzer_extracts_fastener_belt_and_sensor(db):
    with session_scope(db) as s:
        cats = catalog.list_categories(s)
        f = pai.analyze_local({"name": "Allen başlı M6x20 DIN 912 imbus civata 8.8", "code": ""}, cats)
        b = pai.analyze_local({"name": "Triger kayış 30-5M-4650 PU", "code": "30-5M-4650"}, cats)
        sn = pai.analyze_local({"name": "IFM endüktif sensör M12 24V DC PNP NO IP67", "code": "II5436"}, cats)
    assert f["specs"][catalog.slug("Diş ölçüsü")] == "M6" and f["specs"][catalog.slug("Uzunluk")] == "20" and f["specs"][catalog.slug("Parça türü")] == "Civata"
    assert b["category_name"] == "06.1.03 Senkron Triger Kayışları"
    assert b["specs"][catalog.slug("Profil")] == "5M" and b["specs"][catalog.slug("Hatve")] == "5" and b["specs"][catalog.slug("Genişlik")] == "30" and b["specs"][catalog.slug("Uzunluk")] == "4650"
    assert sn["brand"] == "IFM"
    assert sn["category_name"] == "03.1.02 Kapasitif ve İndüktif Sensörler"
    assert sn["specs"][catalog.slug("Besleme gerilimi")] == "24" and sn["specs"][catalog.slug("Koruma sınıfı")] == "IP67"


def test_paste_parser_handles_fenced_json_and_plain_datasheet_text(db):
    with session_scope(db) as s:
        cats = catalog.list_categories(s)
        fenced = 'İşte sonuç:\n```json\n{"name":"Endüktif Sensör","brand":"IFM","category":"03.1.02 Kapasitif ve İndüktif Sensörler","specs":{"Besleme gerilimi":"24 V","Koruma sınıfı":"IP68"},"new_category_fields":[{"label":"Anahtarlama frekansı","type":"number","unit":"Hz","value":"500"}]}\n```'
        r1 = pai.parse_ai_response(fenced, {"name": "", "code": "II5436"}, cats)
        plain = "Marka: SKF\nİç çap: 25 mm\nDış çap: 52 mm\nGenişlik: 15 mm\nSızdırmazlık: ZZ"
        r2 = pai.parse_ai_response(plain, {"name": "Rulman", "code": "6205-ZZ"}, cats)
    assert r1["brand"] == "IFM" and r1["specs"][catalog.slug("Besleme gerilimi")] == "24" and r1["specs"][catalog.slug("Koruma sınıfı")] == "IP68"
    assert any(f["label"] == "Anahtarlama frekansı" and f["unit"] == "Hz" for f in r1["new_category_fields"])
    assert r2["brand"] == "SKF" and r2["specs"][catalog.slug("İç çap")] == "25" and r2["specs"][catalog.slug("Sızdırmazlık")] == "ZZ"


def test_batch_enrichment_preserves_price_and_adds_approved_category_fields(db):
    with session_scope(db) as s:
        cat_rlm = next(c for c in catalog.list_categories(s) if c["name"] == "Rulmanlar")
        p = catalog.save_product(s, None, {
            "name": "SKF 6204-2RS/C3 rulman", "brand": "", "code": "6204-2RS",
            "category_id": cat_rlm["id"], "price": 125.5,
        })
        pid = p.id
        cands = pai.candidates_for_enrichment(s, "missing_specs")
        assert any(c["id"] == pid for c in cands)
        sug = pai.parse_ai_response(
            '{"brand":"SKF","specs":{"İç çap":"20 mm"},'
            '"new_category_fields":[{"label":"İç boşluk","type":"text","value":"C3"}]}',
            {"name": p.name, "brand": p.brand, "code": p.code, "category_id": p.category_id},
            [cat_rlm],
        )
        ch = pai.diff_suggestion({"name": p.name, "brand": p.brand, "code": p.code,
                                  "category_id": p.category_id, "specs": {}}, sug)
        assert ch["brand"] == "SKF" and ch["specs"][catalog.slug("İç çap")] == "20"
        res = pai.apply_enrichment(s, pid, ch, add_category_fields=True, username="admin")
        assert res["added_fields"] >= 1
    with session_scope(db) as s:
        updated = s.get(Product, pid)
        assert updated.brand == "SKF"
        assert updated.price == 125.5
        assert updated.specs[catalog.slug("İç çap")] == 20
        assert updated.specs.get(catalog.slug("İç boşluk")) == "C3"
        cat = s.get(Category, updated.category_id)
        assert any(f["label"] == "İç boşluk" for f in cat.fields)
        assert s.query(AuditLog).filter_by(action="PRODUCT_ENRICH").count() == 1


def test_paste_preserves_units_and_rejects_conflicts(db):
    with session_scope(db) as s:
        category = next(c for c in catalog.list_categories(s) if c["name"] == "Rulmanlar")
        inp = {"category_id": category["id"], "code": "6204-2RS", "specs": {"Genişlik": 14}}
        pasted = """| Özellik | Değer |
| --- | --- |
| İç çap | 2 cm |
| Dış çap | 47 mm |
| Dış çap | 52 mm |
| Genişlik | 16 mm |"""
        result = pai.parse_ai_response(pasted, inp, [category])
        assert result["specs"] == {catalog.slug("İç çap"): "20"}
        assert not result["new_category_fields"]
        with pytest.raises(pai.ProductAIError, match="eşleşmiyor"):
            pai.parse_ai_response('{"code":"6204-ZZ"}', inp, [category])


def test_partial_specs_are_candidates_and_a_stale_proposal_keeps_filled_values(db):
    with session_scope(db) as s:
        category = next(c for c in catalog.list_categories(s) if c["name"] == "Rulmanlar")
        inner, outer = catalog.slug("İç çap"), catalog.slug("Dış çap")
        p = catalog.save_product(s, None, {"name": "Rulman", "category_id": category["id"],
                                          "brand": "SKF", "specs": {inner: 20}})
        assert p.id in {row["id"] for row in pai.candidates_for_enrichment(s)}
        applied = pai.apply_enrichment(s, p.id, {"specs": {inner: "25", outer: "47"}, "brand": "FAG",
                                                "expected_category_id": category["id"]})
        assert applied["changed"] and p.specs == {inner: 20, outer: 47} and p.brand == "SKF"


def test_product_guide_explains_selected_fields_without_inventing_values(db):
    with session_scope(db) as s:
        categories = catalog.list_categories(s)
    bearings = next(c for c in categories if c["name"] == "Rulmanlar")
    diameter = catalog.slug("İç çap")
    product = {"name": "Rulman", "brand": "SKF", "code": "6204-2RS/C3", "category_id": bearings["id"],
               "description": "Private internal note", "specs": {diameter: 20}}
    result = product_guide.explain(product, categories, diameter)
    assert result["has_identity"] and result["saved"] == 20 and result["field"]["unit"] == "mm"
    assert "tolerans" in result["selection"]
    material = product_guide.explain({}, [], "@material")
    assert not material["has_identity"] and material["saved"] is None
    assert "yük" in material["depends"] and "malzeme belgesini" in material["verify"]
    prompt = product_guide.question_prompt(product, categories, "@material", "Bu parçanın malzemesi nedir?")
    assert "6204-2RS/C3" in prompt and "Bu parçanın malzemesi nedir?" in prompt
    assert "Private internal note" not in prompt


def test_google_search_prompt_requests_missing_fields_and_manufacturer_evidence(db):
    with session_scope(db) as s:
        categories = catalog.list_categories(s)
    category = next(c for c in categories if c["name"] == "Rulmanlar")
    product = {"name":"Rulman", "brand":"SKF", "code":"6204-2RS/C3", "category_id":category["id"],
               "specs":{catalog.slug("İç çap"):20}, "description":"Internal note"}
    prompt = pai.build_ai_prompt(product, categories)
    assert "6204-2RS/C3" in prompt and "Dış çap" in prompt and "İç çap" not in prompt
    assert "üretici" in prompt and "Sayfa veya tablo adı" in prompt and "Internal note" not in prompt
    pasted = json.dumps({"code":"6204-2RS/C3", "specs":{"Dış çap":"47 mm"},
                         "sources":[{"title":"Üretici belgesi","page":"Sayfa 4","url":"https://example.com/catalog"},
                                    {"url":"file:///private.txt"}]})
    parsed = pai.parse_ai_response(pasted, product, categories)
    assert parsed["specs"] == {catalog.slug("Dış çap"):"47"}
    assert parsed["sources"] == [{"title":"Üretici belgesi · Sayfa 4","url":"https://example.com/catalog"}]
