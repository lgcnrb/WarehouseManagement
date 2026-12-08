# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""User guide: in-page help (? button) and the full guide (F1 menu / HTML export) from a single source.

HELP: page class name → (title, [(subtitle, text)]). Texts are short, step by step and in shop-floor language.
"""
from html import escape

from .config import APP_NAME, ROLE_INFO, ROLES, VERSION
from .i18n import t as tr

INTRO = [
    ("Programın amacı", "Bakım deposundaki her parçanın nerede ve ne kadar olduğunu hatasız takip etmek. Her hareket "
     "silinemez bir deftere yazılır; stok bu defterden hesaplanır. Yanlış işlem silinmez, 'Geri al' ile ters kayıt "
     "yazılır."),
    ("Temel akış", "1) Stok ekle: her kayıt parti kodunu kabulde alır; etiketini basıp ürüne yapıştırın. "
     "2) Adresleme: parti etiketini okutun, rafı seçin — partinin tamamı rafa gider. 3) Kullanım: alana "
     "verin, kullanılınca makineyi seçip tüketin, artanı iade edin. 4) Sayım: yöneticinin açtığı rafları sayın."),
    ("Parti kodu", "Her mal kabul kaydının benzersiz kodu (ör. 26110809300001: tarih-saat + günün sıra numarası). "
     "Okutunca ürün, raf ve miktar kendiliğinden dolar. Partinin bir kısmı başka yere giderse alt parti (+01, +02…) "
     "oluşur ve yeni etiket basılır. Parti kodu olmadan adresleme yapılmaz."),
    ("Tanımlı adres", "Bir ürün yalnız tanımlı raflarına konabilir. İlk adresleme rafı tanımlar; değiştirmek için "
     "Ürünler → ürün kartı → Tanımlı adresler."),
]

HELP: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "DashboardPage": ("Gösterge paneli", [
        ("Yapılacaklar", "Bekleyen işler: adreslenmeyi bekleyen giriş, kritik stok, onay bekleyen sayım farkları, "
         "sayılacak raflar, son kullanması yaklaşanlar. Tıklayınca ilgili ekran açılır."),
        ("Üstteki kartlar", "Kalem sayısı, toplam adet, kritik stok, küçük depo, alandaki parçalar ve bugünkü işlemler. Karta "
         "tıklayınca ilgili liste açılır."),
        ("Hızlı düğmeler", "Sağ üstteki Stok ekle, Adresleme, Adres transferi, Kullanım ve Sayım düğmeleri doğrudan o işlemi "
         "açar."),
    ]),
    "StockPage": ("Stok durumu", [
        ("Ne görürüm", "Ürün × adres × parti bazında güncel stok. Arama kutusuna Stok kodu, ad veya parti yazın."),
        ("Durum renkleri", "Kritik: miktar min seviyesinde ya da altında. Uyarı: min seviyesine yaklaşıyor. Seviyeler Stok "
         "kuralları sayfasında tanımlanır."),
        ("Excel", "Görünen listeyi Excel'e aktarabilirsiniz; filtre ve arama aktarıma da uygulanır."),
    ]),
    "OperationsPage": ("İşlemler", [
        ("Depo akışı", "Mal geldi ile ürünü kabul edin. Rafa koy ile ana depodaki rafa yerleştirin. Küçük depoya gönder "
         "ile depolar arasında taşıyın. Adres transferi ile raflar arasında birden çok kalem taşıyabilirsiniz."),
        ("Stok ekle", "Gelen ürünü giriş alanına alır; her kayıt bir parti kodu ve etiket alır. "
         "Ürün adı veya stok koduyla arayın ya da barkodu okutun. Eşleşme yoksa önceki seçim temizlenir."),
        ("Raf", "Ürünün rafı yoksa Stok ekle boş bir raf önerir; başka raf seçebilir veya yeni raf yazabilirsiniz "
         "(zorunlu). Stok ekle rafa koymaz, yalnız rafı tanımlar; Adreslemede ürün yalnız bu rafa konur."),
        ("Adresleme", "Önce parti etiketini okutun (veya yandaki listeden seçin), sonra rafı seçin. Miktar "
         "partinin tamamıdır. Partisiz eski stoğa önce 'Parti kodu ver' ile kod verilir."),
        ("Saha işlemleri", "Parçayı alana vermek, kullanılanı kaydetmek ve artanı iade etmek için Alana ver sayfasını açın."),
        ("Geri al", "Kayıttan sonra çıkan bildirimdeki 'Geri al' ters kayıt yazar; sonradan hareket görmüş stok "
         "geri alınamaz."),
    ]),
    "AreaOpsPage": ("Alana ver", [
        ("Üç adım", "1 · Alana ver: parça küçük depodan ekipman alanına verilir, henüz tüketilmez. "
         "2 · Kullanıldı: parça kullanıldığında makine seçilip stoktan düşülür. "
         "3 · Kullanılmayanı geri getir: alanda artan parça depoya geri alınır."),
        ("Kolay ürün bulma", "Soldaki listede ürün adı, stok kodu, marka veya üretici kodu arayın. Kategori ve Marka "
         "filtrelerinde birden çok değer seçebilirsiniz. Ürünü tıklayın veya sağdaki kutuda parti etiketini okutun."),
        ("İade adresi", "Küçük depoya dönen parça ortak stok alanına eklenir. Ana depoya dönen parçayı giriş alanından "
         "Rafa koy ile adresleyin."),
    ]),
    "AddressTransferPage": ("Adres transferi", [
        ("Kullanım", "Kaynak adresi seçin / okutun, taşınacak satırları işaretleyin, hedef rafı seçin. Hedef "
         "listesinde yalnız seçili ürünlerin konabileceği raflar vardır; kaynak adres listede yoktur."),
    ]),
    "CountPage": ("Sayım", [
        ("1 · Sayım aç", "Mühendis / yönetici sayılacak rafları seçip sayıma açar. Açılmamış raf sayılamaz."),
        ("2 · Say", "Operatör açık sayımı seçer (veya rafın QR'ını okutur) ve rafta ne görüyorsa yazar. Sistem "
         "miktarı gösterilmez; rafta olmayanı 0 yazın. Bütün satırlar sayılmadan gönderilemez. Gönderince stok "
         "değişmez."),
        ("3 · Onay", "Fark yoksa sayım kendiliğinden kapanır. Fark varsa mühendis / yönetici 'Onayla ve stoğa işle' "
         "veya 'Yeniden saydır' der. Sayan kişi kendi sayımını onaylayamaz. Sayımdan sonra stok değiştiyse o satır "
         "işlenmez ve raf yeniden sayıma açılır."),
    ]),
    "TerminalPage": ("Saha terminali", [
        ("Modlar", "Alana ver (etiketi okut → miktar → KAYDET) · Tüket (etiketi okut ya da 'Alanda olanlar'dan "
         "dokun → makine → miktar → KAYDET) · İade (alandaki parçayı okut → dönüş deposu → miktar → KAYDET)."),
    ]),
    "ReservationsPage": ("Rezervasyonlar", [
        ("Ne işe yarar", "Planlı bakım için parçayı şimdiden ayırır. Stok yerinden oynamaz; ayrılan miktar başka işe "
         "verilirken uyarı çıkar. Aynı iş emrine çıkış yapılınca rezervasyon kendiliğinden kapanır."),
    ]),
    "LabelsPage": ("Etiketler", [
        ("Kullanım", "Stoktaki partilerin, adreslerin ve ürünlerin etiketini basın; Son baskılar'dan tekrar basılır."),
        ("Şablon", "Etiket boyutu ve içeriği şablondan gelir. Şablonu düzenleyerek firma adını, alanları ve kenarlığı "
         "değiştirebilirsiniz; önizleme anında güncellenir."),
        ("Yazıcı", "A4 yazıcıya sayfa olarak ya da etiket yazıcısına (rulo, ZPL) basılır. PDF olarak da "
         "kaydedebilirsiniz."),
    ]),
    "MovementsPage": ("Hareketler", [
        ("Kullanım", "Bütün stok hareketleri. Yanlış kaydı seçip 'Geri al' — geri alma nedeni listeden seçilir; "
         "kayıt silinmez, ters kayıt yazılır."),
    ]),
    "ReportsPage": ("Raporlar", [
        ("Kullanım", "Soldan raporu seçin, üstten dönemi (gerekirse depo ve kategori) ayarlayın. Dışa aktar: Excel, "
         "Excel paketi (bütün raporlar tek dosyada), CSV, PDF. Ayarlar → Bildirim'den haftalık Excel raporu "
         "e-postayla gelebilir."),
        ("Kullanım raporları", "Kullanım özeti: hangi parçadan ne kadar. Makineye göre kullanım: hangi makine ne "
         "yedi. Kullanım geçmişi: tek tek kayıtlar. Değişim sıklığı: parça kaç günde bir değişiyor, sıradaki ne "
         "zaman (GECİKTİ / YAKLAŞIYOR)."),
        ("Analiz", "Makine kullanım analizi: makine başına kullanım, arıza / bakım dağılımı. Kullanım trendi: "
         "haftalık / aylık seyir, önceki dönemle karşılaştırma. Kullanım raporlarında Hat, Makine ve Parça "
         "süzgeçleri vardır."),
        ("Satın alma ve stok", "Eksik / sipariş listesi: ne, ne kadar sipariş edilmeli, siparişte olan. Yaşlanan "
         "stok, Son kullanma."),
        ("Kontrol", "Sayım farkları, Geri alma nedenleri."),
    ]),
    "AuditLogPage": ("Denetim kaydı", [
        ("Ne görürüm", "Kullanıcı, ayar, ürün tanımı değişiklikleri ve sayım onayları. Kayıtlar silinemez."),
        ("Mühür", "Kayıtlar birbirine mühürle bağlıdır: bir kayıt sonradan değiştirilirse ya da silinirse denetimde "
         "ortaya çıkar."),
    ]),
    "ProductsPage": ("Ürünler", [
        ("Ürün bilgisi", "Satıra çift tıklayın (veya Ürün bilgisi düğmesi): ad, teknik bilgiler, fotoğraf; ana depo, "
         "küçük depo ve alandaki miktar; adres ve parti listesi, kurallar, makineler ve son hareketler. Düzenle ile "
         "ürün kartı açılır."),
        ("Ürün kartı", "Marka, üretici kodu, kategori, teknik özellikler, kritik stok kuralları, tanımlı adresler, "
         "tedarikçi barkodları, raf ömrü (ay), muadil parçalar ve fotoğraf."),
        ("Yeni ürün", "Yeni ürün düğmesiyle ya da Ayarlar → Veri ve yedek → Excel'den aktararak ekleyin. Ürün adı ve "
         "kategori yeterlidir; stok kodunu sistem verir. IFS kodu isteğe bağlıdır ve yönetici onaylar."),
        ("Pasif yapma", "Hareket görmüş ürün silinmez; pasif yapılır ve listelerde görünmez, geçmişi korunur."),
    ]),
    "PickListsPage": ("Ortak listeler", [
        ("Ne işe yarar", "Marka, tedarikçi ve teknik değerler (ör. Sızdırmazlık: ZZ / 2RS) tek listede tutulur. Ürün "
         "formunda bu alanlar elle yazılmaz, yalnızca listeden seçilir; böylece iki kişi aynı şeyi farklı yazamaz."),
        ("Yeni ekle", "Listede yoksa Yeni ekle (veya ürün formundaki +). Benzer bir ad varsa uyarır: büyük / küçük harf, "
         "Türkçe harf, boşluk, nokta ve tire farkı aynı ad sayılır."),
        ("Düzelt / Pasif", "Düzelt yazımı değiştirir, o adı kullanan ürünler de yeni yazımı gösterir. Pasif ad yeni "
         "ürünlerde listede çıkmaz, eski ürünlerde kalır."),
        ("Benzer adlar", "Verideki benzer yazımları gruplar (ör. SKF / Skf / S.K.F.). Birleştir ile hangi yazımın "
         "kalacağını seçin; o gruptaki ürünlerin hepsi o yazıma geçer. Her işlem denetim kaydına yazılır."),
    ]),
    "RulesPage": ("Stok kuralları", [
        ("Min / max", "Min = kritik seviye, max = hedef. 'Kullanıma göre öner' son kullanımdan ana depo için "
         "değer hesaplar; işaretlediklerinizi uygular."),
        ("Uyarı eşiği", "Miktar min × çarpan değerinin altına inince ürün 'Uyarı' olur. Çarpan Ayarlar → Stok ve denetim'de "
         "belirlenir."),
    ]),
    "LocationsPage": ("Adresler", [
        ("Depo ve raflar", "Ana depoda raf kodunu harf, bölme ve kat ile oluşturun (ör. A3-2). Küçük depoda ürünler raf adresi olmadan, miktarlarıyla izlenir."),
        ("Özel alanlar", "Giriş alanı, yolda, karantina ve ekipman alanı sistem adresleridir; silinmez. Stok buralara "
         "ilgili işlemle kendiliğinden girer."),
        ("Silme", "Üzerinde stok ya da hareket olan adres silinemez; önce stoğu başka adrese taşıyın."),
    ]),
    "EquipmentPage": ("Ekipman", [
        ("Ne işe yarar", "Depoda ve sahada kullanılan ekipmanın kaydı: ölçü aletleri, el aletleri, setler, forklift… "
         "Kimde ne var, nerede ne var tek bakışta görülür. Yalnız bilgi amaçlıdır; stoğu etkilemez."),
        ("Kayıt", "Her ekipman ayrı kayıttır: etiket kodu, tür, marka, model, seri no, adet, kimde, nerede, alış "
         "tarihi, fotoğraflar. Tür, kişi ve yer listeden seçilir; listede olmayan kişi ya da yer + ile eklenir."),
        ("Kalibrasyon", "Kalibrasyonu olan ekipmanda son ve sonraki kalibrasyon tarihi ile sertifika no tutulur. "
         "Sonraki tarih 30 gün kala ve geçince zil uyarır."),
        ("Bulmak", "Etiketi arama kutusuna okutun ya da kod, ad, seri no yazın. Kimde ne var / Nerede ne var "
         "görünümünde kişi ya da yer seçilir. Her değişiklik Geçmiş'te görünür."),
    ]),
    "MachinesPage": ("Makineler", [
        ("Ne işe yarar", "Parçanın hangi makinede kullanıldığını izler. Tüketim kaydında makine seçmek zorunludur; "
         "makine listesi buradan gelir."),
        ("Makine–parça", "Bir makinede kullanılan parçalar kendiliğinden öğrenilir. Makine kartında kullanılan "
         "parçaları ve son değişim tarihlerini görürsünüz."),
    ]),
    # one item per role: role name and its description are translated separately (both are in the dictionary)
    "UsersPage": ("Kullanıcılar", [(ROLES[k], ROLE_INFO.get(k, "")) for k in ROLES]),
    "WebAdminPage": ("Web sunucusu", [
        ("Durum", "Sunucunun açık olup olmadığı, ne zamandan beri çalıştığı, bugünkü istek / işlem sayısı ve hatalı "
         "girişler. Başlat / Durdur ve Yeniden başlat buradadır; port değişince sunucu yeniden başlar."),
        ("Bağlantı", "Telefonda açılacak adresler ve QR. İlk bağlantıda tarayıcı sertifika uyarısı verir: bu "
         "bilgisayarın kendi sertifikasıdır, parmak izi burada yazar."),
        ("Açık oturumlar", "Web'e giriş yapmış kullanıcılar: IP adresi, cihaz, giriş ve son etkinlik zamanı. Şüpheli "
         "bir oturumu seçip Oturumu kapat ile sonlandırın; cihaz yeniden giriş yapmak zorunda kalır."),
        ("Erişim kaydı", "Girişler (hatalı ve reddedilenler dahil), işlemler ve hatalar; kim, hangi IP ve cihazdan, "
         "sonuç ve süre. Süzgeçler: dönem, Önemli / Girişler / Hatalar, kullanıcı, arama. 90 gün saklanır; Excel'e "
         "aktarılabilir."),
    ]),
    "SettingsPage": ("Ayarlar", [
        ("Genel", "Kendi hesabınız ve parolanız, tema (açık / koyu), vurgu rengi ve dil. Görünüm ayarları bu "
         "bilgisayarda hatırlanır."),
        ("Stok ve denetim", "Firma adı, uyarı eşiği, son kullanma uyarısı, oturum zaman aşımı ve veri tutarlılığı denetimi."),
        ("Veri ve yedek", "Excel'den ürün ve makine aktarımı, boş şablonlar, elle yedek alma ve geri yükleme. Otomatik yedek her gün alınır ve son 14 "
         "gün saklanır."),
        ("Yedek kopyası", "Yedek kopyası klasörünü (ağ / USB) mutlaka ayarlayın: yalnız bu bilgisayardaki yedek, disk bozulursa "
         "kaybolur."),
        ("Bildirim ve arka plan", "Günlük e-posta özeti, haftalık Excel raporu ve arka planda çalışma (yedek ve stok uyarıları pencere "
         "kapalıyken de sürer)."),
        ("Web arayüzü", "Bildirim ve arka plan → Web arayüzü: programın bütün menüsü tarayıcıda (telefon / tablet / PC); "
         "yalnız Ayarlar ve Web sunucusu masaüstündedir. Adresi veya QR'ı telefonda açın; yalnız Kullanıcılar "
         "ekranında web izni verilenler girer."),
        ("Destek", "Sorun bildirirken Destek paketi oluştur ile sistem bilgisi ve günlükleri tek dosyada gönderin."),
        ("Hakkında", "Sürüm, cihaz kilidi ve kayıtlı ad, güncelleme klasörü. Güncelleme klasörü ayarlanırsa yeni sürüm "
         "bütün bilgisayarlarda bildirilir."),
    ]),
}


def page_html(cls_name: str) -> str | None:
    h = HELP.get(cls_name)
    if not h:
        return None
    title, items = h
    return f"<h2>{escape(tr(title))}</h2>" + "".join(f"<h4>{escape(tr(t))}</h4><p>{escape(tr(x))}</p>"
                                                     for t, x in items)


def app_base():
    """Folder of the shipped files: the app folder in the package (wms.spec datas), the project root in development."""
    import sys
    from pathlib import Path
    # In the package modules come from app.bin and have no __file__: never evaluate it there.
    meipass = getattr(sys, "_MEIPASS", None)
    return Path(meipass) if meipass else Path(__file__).resolve().parents[1]


def guide_file():
    """Illustrated user guide (docs/*.md + docs/guide/<lang>) for the UI language. In the package it is in the app
    folder (wms.spec datas), in development in the project root. None if missing (falls back to the short guide)."""
    from . import i18n
    p = app_base() / "docs" / ("USER_GUIDE.tr.md" if i18n.LANG == "tr" else "USER_GUIDE.en.md")
    return p if p.exists() else None


def release_notes_file():
    from . import i18n
    path = app_base() / "docs" / f"RELEASE_NOTES.{i18n.LANG}.md"
    return path if path.is_file() else None


def release_history() -> dict[str, list[str]]:
    """Version headings and their bullet points for the About screens."""
    from .guide_md import BulletList, Heading, MarkdownParser, plain_text

    path = release_notes_file()
    history: dict[str, list[str]] = {}
    if path is None:
        return history
    version = None
    for block in MarkdownParser(path.read_text(encoding="utf-8").splitlines()).parse():
        if isinstance(block, Heading) and block.level == 2:
            version = block.text
            history[version] = []
        elif isinstance(block, BulletList) and version is not None:
            history[version].extend(plain_text(item.text) for item in block.items)
    return history


def guide_html_file():
    """Single-file guide opened in the browser (docs/*.html, produced by tools/guide_html.py) for the UI language.
    None if missing (falls back to the in-app guide window)."""
    md = guide_file()
    if md is None:
        return None
    p = md.with_suffix(".html")
    return p if p.exists() else None


from .guide_md import heading_slug  # noqa: E402  (single rule: the guide window, the HTML and the export produce the same name)


def add_heading_anchors(doc) -> int:
    """Qt Markdown gives headings no anchor names: adds the slug name to each heading (so in-page #links work)."""
    from PyQt6.QtGui import QTextCharFormat, QTextCursor
    n, b = 0, doc.begin()
    while b.isValid():
        if b.blockFormat().headingLevel() > 0 and b.text().strip():
            cur = QTextCursor(b)
            cur.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
            fmt = QTextCharFormat()
            fmt.setAnchor(True)
            fmt.setAnchorNames([heading_slug(b.text())])
            cur.mergeCharFormat(fmt)
            n += 1
        b = b.next()
    return n


def guide_html_standalone(md_path) -> str:
    """Single-file HTML of the guide (images embedded): can be emailed and opened in a browser."""
    import base64
    import re
    from pathlib import Path
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QTextDocument
    md_path = Path(md_path)
    doc = QTextDocument()
    doc.setBaseUrl(QUrl.fromLocalFile(str(md_path.parent) + "/"))
    doc.setMarkdown(md_path.read_text(encoding="utf-8"))
    add_heading_anchors(doc)
    html = doc.toHtml()

    def embed(m):
        src = m.group(2)
        f = (md_path.parent / src).resolve()
        if not f.exists():
            return m.group(0)
        data = base64.b64encode(f.read_bytes()).decode()
        return f'{m.group(1)}"data:image/{f.suffix.lstrip(".").lower()};base64,{data}" style="max-width:100%"'
    html = re.sub(r'(<img[^>]*?src=)"([^"]+)"', embed, html)
    return html.replace("<body", "<body style=\"max-width:960px;margin:24px auto;padding:0 16px;"
                                  "font-family:Segoe UI,Arial,sans-serif;color:#1A1F2C;background:#FFFFFF\"", 1)


def manual_html() -> str:
    from . import i18n
    body = f"<h2>{tr('Başlarken')}</h2>" + "".join(f"<h4>{escape(tr(t))}</h4><p>{escape(tr(x))}</p>" for t, x in INTRO)
    body += "".join(page_html(k) for k in HELP)
    name, guide, ver = tr(APP_NAME), tr("Kullanım kılavuzu"), tr(f"Sürüm {VERSION}")
    return (f"<!doctype html><html lang='{i18n.LANG}'><head><meta charset='utf-8'><title>{escape(name)} — {guide}"
            f"</title><style>body{{font-family:Segoe UI,Arial,sans-serif;max-width:860px;margin:24px auto;"
            f"padding:0 16px;line-height:1.5}}h2{{border-bottom:1px solid rgba(128,128,128,.45);padding-bottom:4px;"
            f"margin-top:28px}}h4{{margin:14px 0 2px}}p{{margin:0 0 8px}}</style></head><body>"
            f"<h1>{escape(name)} — {guide}</h1><p>{ver}</p>{body}</body></html>")
