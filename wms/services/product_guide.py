# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Read-only guidance for identifying a part and verifying catalog properties."""

from .picklists import key


_TOPICS = (
    (("malzeme", "govde malzemesi", "kaplama", "conta malzemesi", "bant malzemesi"),
     "Parçanın gövde, kaplama veya temas yüzeyinde kullanılan malzemeyi belirtir. Bunlar ayrı değerler olabilir.",
     "Sıcaklık, kimyasal temas, nem, yük ve aşınma koşulları seçimi etkiler. Aynı model ailesinde farklı malzeme seçenekleri olabilir.",
     "Üretici kataloğundaki malzeme tablosunu tam ürün koduyla karşılaştırın. Gerekiyorsa malzeme belgesini isteyin. Renk ve fotoğraf malzeme sınıfını kanıtlamaz."),
    (("ic cap", "dis cap", "cap", "genislik", "uzunluk", "hatve", "kesit"),
     "Parçanın montajı veya bağlantısı için kullanılan fiziksel ölçüdür.",
     "Ölçüler model, gövde boyutu veya montaj tipine göre değişir. Nominal ölçü, tolerans ve ölçüm noktası ayrı bilgilerdir.",
     "Ölçülü teknik çizimde ilgili sembolü ve birimi bulun. Çizim bulunamazsa ölçümün nereden alındığını not edin ve toleransı katalogdan doğrulayın."),
    (("gerilim", "besleme gerilimi", "akim", "akim degeri", "guc", "frekans"),
     "Parçanın besleme veya çalışma değerini tanımlar. Nominal değer ve izin verilen aralık farklı olabilir.",
     "Besleme türü (AC/DC), çalışma yükü, sıcaklık ve ürün varyantı önemlidir. Giriş, çıkış ve bobin değerleri ayrı değerlendirilir.",
     "Etiketteki besleme bilgisi ile üretici katalog tablosunu eşleştirin. Ölçü birimini ve değerle birlikte verilen çalışma koşulunu kaydedin."),
    (("sizdirmazlik", "ic bosluk", "rulman tipi", "bosluk"),
     "Rulmanın kapak, conta veya iç boşluk seçeneğini belirtir. Modelin son eki bu bilgiyi taşıyabilir.",
     "Dönüş hızı, çalışma sıcaklığı, yük, geçme toleransı ve tozlu ya da ıslak ortam seçimi etkiler.",
     "Üreticinin tam model için kod açıklamasını kontrol edin. Bir markanın son ekini başka markaya uygulamayın."),
    (("koruma sinifi", "ip sinifi", "ip derecesi"),
     "Mahfazanın katı cisim ve su girişine karşı belirtilen koruma derecesidir.",
     "Montaj şekli, konnektörün bağlı olması ve üreticinin belirttiği test koşulları sonucu etkileyebilir.",
     "Üretici veri sayfasında IP kodunu ve hangi montaj koşulunda geçerli olduğunu bulun."),
    (("algilama mesafesi", "algilama tipi", "cikis tipi", "soket tipi", "baglanti"),
     "Parçanın hangi hedefi algıladığını veya sisteme nasıl bağlandığını gösterir.",
     "Hedefin malzemesi, montaj şekli, besleme ve kontrol girişinin türü uygun varyantı belirler.",
     "Tam modelin algılama, çıkış ve bağlantı şemasını kontrol edin. Benzer görünümlü parçaların pin dizilimi veya çıkışı farklı olabilir."),
    (("basinc", "calisma basinci", "debi", "dis olcusu", "port olcusu"),
     "Akışkan devresindeki çalışma sınırını veya mekanik bağlantı ölçüsünü belirtir.",
     "Akışkan, sıcaklık, karşı port standardı ve ürün varyantı uyumluluğu belirler.",
     "Üreticinin çalışma aralığı ve port çizimine bakın. Bağlantının çapını ölçmek tek başına diş standardını doğrulamaz."),
)

_GENERAL = (
    "Bu alan, aynı parçanın varyantlarını ayırt etmek için kullanılır.",
    "Değer tam modele ve üreticinin belirttiği koşullara bağlıdır. Uygun değer makinenin orijinal parça şartıyla karşılaştırılır.",
    "Tam üretici kodunu etiket veya ambalajdan okuyun. Katalogda alan adını, birimini ve hangi koşulda verildiğini bulun.",
)

_CHOICES = (
    "Aynı temas yüzeyini ve ortamla uyumluluğu doğrulayın. Kullanılan akışkan, sıcaklık aralığı ve yük bilinmeden bir malzeme sınıfı seçmeyin.",
    "Karşı parçanın ölçüsünü ve çizimdeki toleransı doğrulayın. Eski parçadaki aşınmayı nominal ölçü olarak kaydetmeyin.",
    "Makinenin besleme ve yük şartıyla üreticinin izin verdiği aralığı karşılaştırın. Gerekli AC/DC türünü ve bağlantıyı birlikte doğrulayın.",
    "Orijinal parçanın ölçülerini, kapak veya conta kodunu ve iç boşluğunu birlikte karşılaştırın.",
    "Makinenin bulunduğu ortamın koruma şartını ve ürünün o montaj biçimindeki derecesini karşılaştırın.",
    "Hedefi, montajı ve kontrol girişini belirleyin. Çıkış tipini ve pin şemasını makine çizimiyle eşleştirin.",
    "Akışkanı, çalışma sıcaklığını, en yüksek beklenen basıncı ve karşı portun diş standardını belirleyin.",
)


def topics(categories, category_id):
    """Return catalog fields first, followed by a material topic if needed."""
    category = next((c for c in categories if c["id"] == category_id), {})
    catalog_fields = [{"key": f["key"], "label": f["label"], "unit": f.get("unit") or ""}
                      for f in category.get("fields", [])]
    if not catalog_fields:
        catalog_fields = [{"key": "@" + key(name), "label": name, "unit": ""}
                          for name in ("İç çap", "Besleme gerilimi", "Koruma sınıfı", "Bağlantı", "Çalışma basıncı")]
    if not any(key(f["label"]) == "malzeme" for f in catalog_fields):
        catalog_fields.insert(0, {"key": "@material", "label": "Malzeme", "unit": ""})
    return [{"key": "", "label": "Parçayı tanı", "unit": ""}, *catalog_fields]


def explain(product, categories, field=""):
    options = topics(categories, product.get("category_id"))
    selected = next((f for f in options if f["key"] == field), options[0])
    known = product.get("specs") or {}
    saved = known.get(selected["key"], known.get(selected["label"]))
    has_identity = bool(str(product.get("brand") or "").strip() and str(product.get("code") or "").strip())
    selection = "Makine parça listesinde aynı üretici kodunu arayın. Muadil seçerken montaj, işlev ve çalışma sınırlarını birlikte karşılaştırın."
    if selected["key"]:
        field_key = key(selected["label"].split("(", 1)[0])
        index = next((i for i, row in enumerate(_TOPICS) if any(field_key == key(name) for name in row[0])), None)
        details = _GENERAL if index is None else _TOPICS[index][1:]
        if index is not None:
            selection = _CHOICES[index]
    else:
        details = (
            "Parçanın ne işe yaradığını anlamak için ürün adını, markayı ve son ekleriyle birlikte üretici kodunu kontrol edin.",
            "Aynı ailedeki parçalar görünüşte benzer olsa da ölçü, malzeme, elektrik bağlantısı veya çalışma sınırı değişebilir.",
            "Önce parça etiketine ve makine parça listesine bakın. Ardından tam kodu üretici kataloğunda arayın.",
        )
    return {"topics": options, "field": selected, "saved": saved, "has_identity": has_identity,
            "meaning": details[0], "depends": details[1], "verify": details[2], "selection": selection}


def question_prompt(product, categories, field, question=""):
    guide = explain(product, categories, field)
    label = guide["field"]["label"]
    category = next((c["name"] for c in categories if c["id"] == product.get("category_id")), "")
    identity = "\n".join(f"{title}: {' '.join(str(product.get(k) or '').split())[:200] or 'belirtilmedi'}"
                         for title, k in (("Ürün", "name"), ("Marka", "brand"), ("Üretici kodu", "code")))
    return (
        "Web’de üretici kaynaklarını ara ve endüstriyel yedek parça için Türkçe teknik açıklama yaz.\n"
        f"{identity}\nKategori: {category or 'belirtilmedi'}\nKonu: {label}\n"
        f"Soru: {str(question or '').strip()[:1000] or 'Bu nedir, özellikleri neye göre değişir ve nereden doğrulanır?'}\n\n"
        "Yanıtı kısa başlıklarla düzenle: Ne anlama gelir? Neye göre değişir? Nereden doğrularım? "
        "Kesin model bilgisi ile genel bilgiyi ayır. Üreticinin tam model ve son ekle eşleşen sayfası varsa bağlantı ver. "
        "Kesin model bulunamazsa değer uydurma; okunması gereken etiket veya katalog satırını söyle. "
        "Uygun değer soruluyorsa makinenin parça şartı, çalışma koşulları ve bağlantı ölçüleri gibi eksik bilgileri belirt."
    )
