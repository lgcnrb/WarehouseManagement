# Depo Yönetimi — Düğme ve İşlev Rehberi

Bu rehber uygulamadaki **her ekranı, her düğmeyi ve her seçeneği** tek tek açıklar. Adım adım iş akışları için
*Kullanım kılavuzu*na bakın (sol alttaki kullanıcı kartı → ⋯ → Kullanım kılavuzu).

**Yetki kısaltmaları:** **Y** Yönetici · **M** Mühendis · **O** Operatör · **İ** İzleyici (yalnız görüntüler).
"Herkes" = dört rol de.

## İçindekiler

0. [Nasıl kullanılır? — akış şemaları](#0-nasıl-kullanılır--akış-şemaları)
1. [Ana pencere: menü, üst çubuk, kullanıcı kartı](#1-ana-pencere-menü-üst-çubuk-kullanıcı-kartı)
2. [Gösterge paneli](#2-gösterge-paneli)
3. [Stok durumu](#3-stok-durumu)
4. [İşlemler](#4-işlemler)
5. [Etiketler](#5-etiketler)
6. [Adres transferi](#6-adres-transferi)
7. [Rezervasyonlar](#7-rezervasyonlar)
8. [Sayım](#8-sayım)
9. [Saha terminali](#9-saha-terminali)
10. [Hareketler](#10-hareketler)
11. [Raporlar](#11-raporlar)
12. [Denetim kaydı](#12-denetim-kaydı)
13. [Adresler](#13-adresler)
14. [Ürünler ve Kategoriler](#14-ürünler-ve-kategoriler)
15. [Stok kuralları](#15-stok-kuralları)
16. [Makineler](#16-makineler)
17. [Kullanıcılar](#17-kullanıcılar)
18. [Ayarlar](#18-ayarlar)
19. [Kurulum ve kaldırma](#19-kurulum-ve-kaldırma)

---

## 0. Nasıl kullanılır? — akış şemaları

Şemalarda **mavi** başlangıç, **turuncu karo** karar (Evet / Hayır), **yeşil** sonuç, **kırmızı** dikkat gerektiren
adımdır. Seçenekli yollar (ör. parça hemen takılacak mı, yoksa önce alana mı verilecek?) karar kutularıyla gösterilir.

![Genel akış: kurulumdan rapora](flow/01_overview.svg)

| Şema | Nerede |
|---|---|
| Mal kabul ve adresleme | [4. İşlemler](#4-işlemler) |
| Kullanım: parçayı makineye vermek | [4. İşlemler](#4-işlemler) |
| Küçük depoyu beslemek | [4. İşlemler](#4-işlemler) |
| Sayım: aç → say → onayla | [8. Sayım](#8-sayım) |
| Yanlış işlemi düzeltmek | [10. Hareketler](#10-hareketler) |
| Kritik stoktan satın almaya | [11. Raporlar](#11-raporlar) |

---

## 1. Ana pencere: menü, üst çubuk, kullanıcı kartı

![Ana pencere ve gösterge paneli](guide/tr/01_dashboard.png)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Sol menü** | Sayfalar beş bölümde: Genel, Depo işlemleri, Kayıtlar, Tanımlar, Sistem. Yetkiniz olmayan sayfa görünmez. Rozetteki sayı bekleyen işi gösterir (ör. adreslenmeyi bekleyen paket). | Herkes |
| **Menüyü daralt** (Ctrl+B) | Menüde yalnız simgeler kalır; tekrar basınca açılır. Tercih hatırlanır. | Herkes |
| **Arama kutusu** (Ctrl+K) | Sayfa, işlem, rapor, ürün, adres veya parti kodu yazın; sonuca tıklayınca oraya gider. Son aramalar hatırlanır. | Herkes |
| **Uyarı bandı** | *Küçük depo: … ürün düşük* → **Transfer et** (3 · Küçük depo → Taşı işlemini açar). *Ana depo: … ürün kritik* → **Eksik listesi** (sipariş raporunu açar). **✕** bandı gizler; durum değişince yeniden çıkar. | Herkes |
| **Zil** | Bildirimler: yedek, stok uyarısı, onay bekleyen sayım, güncelleme. Okunmamış sayı rozettedir. | Herkes |
| **Güneş / ay** | Açık ↔ koyu tema. | Herkes |
| **ⓘ (her sayfanın sağ üstü)** | O sayfanın kısa yardımı; *Kullanım kılavuzunu aç* ile tam kılavuza geçilir. | Herkes |
| **Kullanıcı kartı → ⋯** | **Ayarlar**, **Tema**, **Klavye kısayolları** (F1), **Kullanım kılavuzu**, **Parola değiştir**, **Çıkış yap**. | Herkes |
| **Pencereyi kapatmak** | Arka planda çalışma açıksa uygulama bildirim alanında sürer (yedek, uyarılar); oturum kapanır. Tamamen çıkmak için bildirim alanı simgesi → sağ tık → Çıkış. | Herkes |

---

## 2. Gösterge paneli

| Öğe | Ne yapar |
|---|---|
| **Üst düğmeler** | *Stok ekle, Adresleme, Adres transferi, Kullanım, Sayım*: ilgili işlemi doğrudan açar. **↻** paneli yeniler. |
| **KPI kartları** | Kalem sayısı, toplam adet, kritik stok, küçük depo, alanda, bugün işlem, kullanım (30 gün). Karta tıklayınca ilgili liste açılır. |
| **Yapılacaklar** | Bekleyen işler: adreslenecek paket, kritik stok, onay bekleyen sayım, sayılacak raf, son kullanması yaklaşan… Satıra tıklayınca ilgili ekran açılır. |
| **Giriş / çıkış trendi** | Dönem seçimi: **7 gün · 30 gün · 90 gün**. |
| **Kategori dağılımı** | Kullanılabilir stoğun kategorilere göre payı. |
| **Kritik stok uyarıları** | Min seviyede / altında ürünler. **Tümü** listenin tamamını açar. |
| **Transfer önerileri** | Küçük depoda azalan, ana depoda bulunan ürünler. |
| **En çok kullanılan parçalar** | Son 30 gün, miktar sırasıyla. |
| **Raf doluluk haritası** | **Ana / Küçük** düğmeleri depoyu seçer; her göz bir raftır, renk doluluğu gösterir. |
| **Son hareketler · Atıl stok** | Son işlemler ve 60 gündür hareket görmeyen stok. |

---

## 3. Stok durumu

![Stok durumu](guide/tr/02_stock.png)

| Öğe | Ne yapar |
|---|---|
| **Tümü · Ana depo · Küçük depo · Ekipman alanı** | Listeyi depoya göre süzer. |
| **Arama** | Stok kodu, ad, üretici kodu veya parti. |
| **Sütunlar** | Ürün × adres × parti; kullanılabilir, alanda, durum (Kritik / Uyarı / Yeterli). Başlığa tıklayınca sıralanır. |
| **Excel'e aktar** | Görünen listeyi (süzgeç ve arama uygulanmış) Excel'e kaydeder. |

---

## 4. İşlemler

![Stok ekle](guide/tr/04_goods_receipt.png)

Üstte parçanın yolunu soldan sağa izleyen dört adım vardır: **1 · Giriş → 2 · Ana depo → 3 · Küçük depo → 4 · Alan**.
Adıma tıklayınca o adımın işlemi açılır (4 · Alan'da üç işlem vardır). Adreslenmeyi bekleyen paket sayısı
**2 · Ana depo** düğmesinde görünür.
Formdaki satırlar numaralıdır (1 · 2 · 3…): yukarıdan aşağı doldurun. Altındaki **renkli özet** kaydetmeden önce ne
olacağını düz cümleyle söyler; kırmızıysa eksik / yanlış bilgi vardır.

| Grup → işlem | Ne yapar | Kim |
|---|---|---|
| 1 · Giriş → **Stok ekle** | Gelen ürünü giriş alanına alır; her kayıt bir parti kodu ve etiket alır. | Y M O |
| 2 · Ana depo → **Adresleme** | Giriş alanındaki paketi (parti etiketini okutarak) ürünün tanımlı rafına koyar. | Y M O |
| 3 · Küçük depo → **Taşı / transfer** | Ana depodan küçük depoya gönderir; gerekirse küçük depodan ana depoya geri alır ya da aynı depoda rafı değiştirir; tek adımda. | Y M O |
| 4 · Alan → **Alana ver** | Parçayı **küçük depodan** makineye / hatta verir; henüz tüketilmez, *ekipman alanında* görünür. Ana depodaki parça önce Taşı ile küçük depoya gönderilir. | Y M O |
| 4 · Alan → **Tüket** | Kullanılan parçayı stoktan düşer; makine zorunlu, *ne için* isteğe bağlı. | Y M O |
| 4 · Alan → **Alandan iade** | Alanda artan parçayı seçilen deponun giriş alanına geri alır. | Y M O |

**Akışlar: hangi işlem ne zaman?**

![Mal kabul ve adresleme](flow/02_receive.svg)

![Adresleme](guide/tr/05_putaway.png)

![Kullanım: parçayı makineye vermek](flow/03_usage.svg)

![Tüket](guide/tr/06_issue.png)

![Küçük depoyu beslemek](flow/04_transfer.svg)

**Form alanları ve düğmeler**

| Öğe | Ne yapar |
|---|---|
| **Okutma kutusu** (en üstte) | Tedarikçi barkodu, ürün etiketi, parti etiketi veya raf etiketi okutun; form kendiliğinden dolar. |
| **Ürün** | Stok kodu, üretici kodu veya ad yazarak arayın. |
| **Yeni ürün** (Stok ekle) | Sistemde olmayan ürünü hemen tanımlar; kaydedince seçili gelir. (Y M) |
| **Miktar** | Gelen toplam miktar. Bir kayıt tek parti kodu ve etiket alır. |
| **Raf (tanımlı adres)** | Rafı olan üründe gösterilir (değişmez). **Rafı yoksa** boş bir raf önerilir; başkası seçilebilir ya da yeni raf yazılabilir. Raf seçilmeden yeni ürün kabul edilmez. |
| **Son kullanma (SKT)** | Kutuda varsa girin; partiye yazılır, *Son kullanma* raporunda görünür. |
| **Parti (Adresleme)** | Paketin parti etiketini okutun ya da sağdaki listeden seçin. Miktar partinin tamamıdır. |
| **Parti kodu ver** | Partisiz eski stoğa parti kodu verir ve etiketini basar; ardından adreslenebilir. |
| **Partisizlerin hepsine kod ver** | Bütün partisiz kalemlere tek seferde kod verir. |
| **Nereden / Hangi rafa / Hangi alana** | Yalnız geçerli seçenekler listelenir (ürünün tanımlı rafları, stoğu olan adresler). |
| **Makine · ne için** (Tüket) | Makine listeden seçilir (zorunlu; raporlar buna dayanır). Ne için: Arıza, Periyodik bakım, Planlı değişim, Revizyon / iyileştirme, Kurulum / montaj, Diğer. |
| **Hasarlı (karantinaya al)** | Hasarlı parçayı kullanılabilir stoktan ayırır. |
| **İşlemi kaydet** | Kaydeder. Aynı işlem son 30 sn içinde aynen kaydedildiyse ya da rezerve parça verilecekse önce uyarır; gerçekten istiyorsanız tekrar basın. |
| **Geri al** (kayıttan sonra çıkan bant) | Az önceki işlemi ters kayıtla iptal eder (operatör yalnız kendi bugünkü işlemini). |
| **Adresleme bekleyenler** (sağ) | Giriş alanındaki paketler; satıra tıklayınca forma gelir. *Tanımlı raf* sütunu nereye gideceğini gösterir. |
| **Ürün bilgisi** (sağ) | Seçili ürünün stoku, partileri, tanımlı adresleri, kuralları, kullanıldığı makineler, fotoğrafı. |
| **Etiket paneli** (sağ, kayıttan sonra) | Yeni partilerin etiketleri: **Etiketleri yazdır**, **PDF**, **Düzenle…** (şablon). *Yeni parti oluşunca kendiliğinden yazdır* işaretlenebilir. |

---

## 5. Etiketler

![Etiketler](guide/tr/08_labels.png)

| Öğe | Ne yapar |
|---|---|
| **Ürün etiketi · Stoktaki partiler · Adres etiketleri** | Ne basılacağını seçer: ürün kartı etiketi, raftaki partilerin etiketi ya da raf adres etiketi. |
| **Tümünü seç · Temizle** | Listedeki satırları işaretler / işaretleri kaldırır. |
| **Şablon** | Etiket boyutu ve dizilişi (A4 2×5, A4 3×8, rulo…). **Tasarla…** şablonu düzenler. |
| **PDF kaydet · Yazdır** | Seçilenleri PDF'e kaydeder ya da yazıcıya gönderir (A4 veya etiket yazıcısı / ZPL). |
| **Son baskılar → Tekrar bas** | Önceki baskıyı aynen tekrarlar. |
| **Etiket tasarımı penceresi** | Alanları aç / kapat, firma adı, yazı boyutu, **Çerçeve çiz**, **Termal mod**, **Ortala**, **Ayar etiketi bas**, **ZPL kaydet…**, **Kaydet ve kullan**, **Şablonu sil**. |

---

## 6. Adres transferi

![Adres transferi](guide/tr/09_address_transfer.png)

Bir rafta duran birden çok kalemi birlikte başka rafa taşır.

| Öğe | Ne yapar |
|---|---|
| **1 · Kaynak adres ve taşınacaklar** | Rafı seçin / okutun; taşınacak satırları işaretleyin. **Tümünü seç · Hiçbiri**. |
| **2 · Hedef adres** | Yalnız seçili ürünlerin konabileceği raflar listelenir; kaynak raf listede yoktur. |
| **Taşı** | Seçili satırları tek işlemde taşır. |

---

## 7. Rezervasyonlar

![Rezervasyonlar](guide/tr/10_reservations.png)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Parça ayır** | Ürün, miktar, iş emri, makine, **Gerekli tarih** ve not girip **Ayır**. Stok yerinden oynamaz; başka işe verilirken uyarı çıkar. | Y M |
| **Açık · Tümü** | Açık ya da bütün rezervasyonlar. | Herkes |
| **Kullanıldı** | Seçili rezervasyonu kapatır (aynı iş emrine çıkış yapılınca kendiliğinden de kapanır). | Y M |
| **Ayırmayı kaldır** | Rezervasyonu iptal eder. | Y M |

---

## 8. Sayım

![Sayım akışı](flow/05_count.svg)

![Sayım](guide/tr/11_count.png)

Üç sekme: **Sayım aç → Say → Onay**.

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Sayılacak rafları seçin → Seçili rafları sayıma aç** | Rafları sayıma açar (A/B/C döngü önerisiyle). Açılmamış raf sayılamaz. | Y M |
| **Rafta ne görüyorsanız yazın** | Operatör sistem miktarını görmez (kör sayım). Rafta olmayana 0 yazın. **Bulunan ürünü ekle**: rafta beklenmeyen ürün. | Y M O |
| **Sayımı gönder** | Bütün satırlar sayılınca gönderilir; stok henüz değişmez. | Y M O |
| **Onay bekleyen sayımlar · Farklar** | Fark yoksa sayım kendiliğinden kapanır. Fark varsa **Onayla ve stoğa işle** ya da **Yeniden saydır**. Sayan kişi kendi sayımını onaylayamaz. | Y M |
| **Sayımı kapat · Seçili sayımı kapat** | Gerek kalmayan sayımı kapatır; stok değişmez. Sayım açıkken rafa stok girmez, raftan stok çıkmaz. | Y M |
| **Farkları işlemeden kapat** | Sayılmış sayımı farkları stoğa işlemeden kapatır. | Y M |
| **Sayılmayı bekleyenler · Sayım geçmişi** | Açık raflar ve geçmiş sayımlar, doğruluk oranıyla. | Herkes |

---

## 9. Saha terminali

![Saha terminali](guide/tr/14_terminal.png)

Dokunmatik / el terminali için büyük düğmeli ekran.

| Öğe | Ne yapar |
|---|---|
| **Alana ver · Tüket · İade** | Mod seçimi. Etiketi okut → (Tüket'te makine) → miktar → **KAYDET**. |
| **Alanda olanlar** | Tüket / İade modunda alandaki parçalar; dokununca seçilir. |
| **Tam ekran** (F11) | Ekranı kaplar; tekrar basınca normale döner. |

---

## 10. Hareketler

![Hareketler](guide/tr/15_movements.png)

![Yanlış işlemi düzeltmek](flow/06_undo.svg)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Liste** | Bütün stok hareketleri: tarih, tür, ürün, parti, nereden → nereye, miktar, kim, makine. Arama, kullanıcı ve başlangıç–bitiş tarihi süzgeci. | Herkes |
| **Seçili işlemi iptal et / geri al** | Neden sorulur (listeden); kayıt silinmez, ters kayıt yazılır. Sonradan hareket görmüş stok geri alınamaz. | Y M (O: kendi bugünkü işlemi) |
| **Excel'e aktar** | Görünen listeyi kaydeder. | Herkes |

---

## 11. Raporlar

![Raporlar](guide/tr/16_reports.png)

![Kritik stoktan satın almaya](flow/07_purchase.svg)

| Öğe | Ne yapar |
|---|---|
| **Rapor seç** (sol) | 11 rapor; maliyet yetkisi olanlarda ayrıca 3 maliyet raporu (aşağıda). |
| **Dönem** | Bu ay · Geçen ay · Son 30 gün · Son 90 gün · Bu yıl ya da başlangıç–bitiş tarihi. |
| **Depo · Kategori** | Raporu süzer. |
| **Hat · Makine · Parça** | Yalnız kullanım raporlarında görünür. *Hat* seçilince *Makine* listesinde o hattın makineleri kalır; *Parça* yazarak aranır. **✕** süzgeçleri temizler. |
| **Tabloda ara · Yalnız görünen satırları aktar** | Tabloyu yazdıkça süzer. İşaretliyse Excel, CSV, PDF ve yazdırma yalnız görünen satırları alır. |
| **Dışa aktar** | Excel · **Excel paketi** (bütün raporlar aynı dönem, tek dosya) · CSV · PDF. |
| **Yazdır** | Raporu yazıcıya gönderir. |

| Rapor | Cevapladığı soru |
|---|---|
| Kullanım özeti | Hangi parçadan ne kadar kullanıldı, stok kaç gün yeter? |
| Makineye göre kullanım | Hangi makine hangi parçayı ne kadar, ne için kullandı? |
| Kullanım geçmişi | Her kullanım tek tek: tarih, parça, miktar ve birimi, işlem anındaki makine ve hat, kim. Maliyet yetkisiyle birim fiyat, para birimi ve tutar. |
| **Makine kullanım analizi** | Makine başına kullanım sayısı, parça çeşidi ve adedi, arıza / periyodik bakım dağılımı, en çok kullanılan parça; hatlara göre kullanım. |
| **Kullanım trendi** | Haftalık (120 güne kadar) ya da aylık kullanım sayısı ve adedi; önceki aynı uzunluktaki dönemle karşılaştırma. Parça / makine seçilirse onun eğilimi. |
| Eksik / sipariş listesi | Kritik ve uyarıdakiler, önerilen sipariş miktarı, siparişte olan. |
| Sayım farkları | Sayımda fazla / eksik çıkanlar, kim onayladı. |
| Değişim sıklığı | Makine × parça: kaç günde bir değişiyor, sıradaki ne zaman (GECİKTİ / YAKLAŞIYOR)? |
| Yaşlanan stok | Eşikten uzun süredir depoda duran partiler. |
| Son kullanma | Süresi geçen / yaklaşan partiler. |
| Geri alma nedenleri | Hangi işlemler hangi nedenle, kim tarafından geri alındı. |
| **Maliyet özeti** · *maliyet yetkisi* | Dönemde hangi kategoriye ne kadar harcandı, payı, önceki aynı uzunluktaki dönemle farkı; makineye göre maliyet. |
| **Fiyat geçmişi** · *maliyet yetkisi* | Ürün kartındaki birim fiyatın ilk girildiği ve değiştiği her an: eski / yeni fiyat, para birimi, kim. Silinemez. |
| **Stok değeri** · *maliyet yetkisi* | Depodaki kullanılabilir stok × bugünkü birim fiyat. |

Maliyet: kullanılan miktar × parçanın kullanıldığı gündeki birim fiyatı. Fiyatı girilmemiş parçanın tutarı **0 sayılmaz**, tabloda **—** görünür ve toplamın başlığında *(eksik)* yazar. Maliyet raporları yalnız masaüstündedir, web'de yoktur.

Kullanım raporlarında (ilk beşi ve Değişim sıklığı) **Hat**, **Makine** ve **Parça** süzgeçleri vardır: ör. *Hat 2* + *Makine kullanım analizi* = o hattın makinelerinin kullanımı; *Parça: Vakum vantuzu* + *Kullanım trendi* = vantuz tüketiminin haftalık seyri.

---

## 12. Denetim kaydı

![Denetim kaydı](guide/tr/17_audit.png)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **7 gün · 30 gün · 1 yıl · Tümü** | Dönem süzgeci. | Y M |
| **Liste** | Kullanıcı, ayar, ürün tanımı değişiklikleri, sayım onayları, girişler. Kayıtlar mühürlüdür, silinemez; sonradan değiştirilirse denetimde ortaya çıkar. | Y M |

---

## 13. Adresler

![Adresler](guide/tr/18_locations.png)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Tümü · Ana depo · Küçük depo · Ekipman alanı** | Listeyi süzer; seçilen depo sağdaki formlarda da seçili gelir. | Herkes |
| **Liste** | Her adresin türü, ürün çeşidi ve adedi. | Herkes |
| **Toplu adres üret** | Depo (Ana / Küçük), raf harfleri (ör. `A,B,C`), bölme sayısı, kat sayısı → **Adresleri üret**. Altta oluşacak adresler önizlenir. | Y M |
| **Tek adres ekle** | Depoyu seçin, raf kodunu yazın (ör. `E1-1`) → **Ekle**. | Y M |

Raf kodu = *raf harfi + bölme - kat*: `A3-2` = A rafı, 3. bölme, 2. kat. Giriş alanı, ekipman alanı, yolda, karantina
sistem adresleridir.

---

## 14. Ürünler ve Kategoriler

![Ürünler](guide/tr/19_products.png)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Arama** · ölçüyle | Kod ve adın yanında teknik özelliklerde de arar; *12,5 mm*, *1,25 cm* gibi ölçüler birim çevrilerek bulunur. | Herkes |
| **Ürünler · Pasife alınanlar** | Aktif ürünler ve pasife alınanlar ayrı listelerdir; pasif listede neden görünür. | Herkes |
| **Ürün bilgisi · satıra çift tıklama** | Ayrı bilgi sayfası açar: stok kodu, ad, marka, kategori, teknik bilgiler, barkod ve **fotoğraf**; **Ana depo / Küçük depo / Ekipman alanında / Toplam** miktarları (min kuralına göre renkli); sekmelerde **Depodaki stok** (depo, adres, parti, miktar, SKT; ana → küçük → alan sırasıyla), **Kurallar ve makineler** (tanımlı raflar, min / hedef, kullanıldığı makineler, muadiller) ve **Son hareketler**. **Düzenle** ürün kartını açar (yetki gerekir). Fiyat gösterilmez. | Herkes |
| **Yeni ürün** | Ürün kartı: ürün adı ve kategori (zorunlu), marka, model, teknik özellikler, isteğe bağlı IFS kodu (yönetici onaylar), birim, fiyat, tedarikçi, **Tanımlı adresler**, **Barkodlar**, **Raf ömrü**, **Muadil**, **Fotoğraf seç… / Kaldır**, açıklama. Stok kodu kendiliğinden verilir. | Y M |
| **Kategoriler** | **Yeni kategori**: ad, stok kodu öneki (ör. `VKM` → `VKM-0001`), teknik alanlar (`Etiket \| tip \| birim`, her satıra bir alan). **Kaydet · Sil**. | Y M |
| **Excel'den aktar** | Ürün bilgilerini Excel'den alır; dosya önce kontrol edilir, stok değişmez. | Y M |
| **Dışa aktar** | Ürün listesini Excel'e kaydeder. | Herkes |
| **Pasife al · Aktifleştir** | Ürün hiçbir zaman silinmez; listeden kalkar, *Pasife alınanlar*'da bilgileri ve geçmişiyle durur. | Y M |

---

## 15. Stok kuralları

![Stok kuralları](guide/tr/20_stock_rules.png)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Tablo** | Her ürün için ana depo ve küçük depo **min / max** değerleri; hücreye yazarak düzenlenir. | Y M |
| **Değişiklikleri kaydet** | Düzenlenen değerleri kaydeder. | Y M |
| **Kullanıma göre öner…** | Son kullanımdan min / max hesaplar (tedarik süresi, emniyet stoğu ayarlanabilir) → **Hesapla** → işaretleyip **İşaretlileri uygula**. | Y M |

---

## 16. Makineler

![Makineler](guide/tr/21_machines.png)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Makine / hat listesi** | Makine, hat, istasyon, parça sayısı, durum. Arama (makine, hat, üretici, model) ve **Tüm hatlar** süzgeci. Tüketim kayıtlarında makine yalnız bu listeden seçilir. | Herkes |
| **Yeni makine · Düzenle** | Makine adı, **Hat / bölüm** (var olan hatlardan seçilir ya da yeni yazılır), **İstasyon** (hattaki yeri), **Üretici**, **Model**, **Seri no**, not, **Kullanımda** (pasif makine seçilemez). | Y M |
| **Makineye uyan parçalar** | Seçili makinenin parçaları: depodaki miktar, kullanım, son değişim, ortalama değişim aralığı. | Herkes |
| **Ekle · Çıkar** | Makineye parça bağlar / bağı kaldırır (parça makineye verildikçe kendiliğinden de öğrenilir). | Y M |
| **Tüketime ver** | Seçili parça için Tüket işlemini bu makineyle açar. | Y M O |

---

## 17. Kullanıcılar

![Kullanıcılar](guide/tr/22_users.png)

| Öğe | Ne yapar | Kim |
|---|---|---|
| **Kullanıcılar · Rol yetkileri · Denetim kaydı** | Sekmeler: liste, rollerin yetki tablosu, kullanıcı işlemleri kaydı. | Y |
| **Yeni kullanıcı** | Kullanıcı adı, ad soyad, rol, geçici parola (**Oluştur** kurala uygun parola üretir, **Göster**). Kullanıcı ilk girişte parolasını değiştirir. | Y |
| **Düzenle** | Ad, rol, **Hesap aktif**, **Bir sonraki girişte parolasını değiştirsin**, **Web arayüzüne girebilir** (telefon / tablet / tarayıcıdan aynı yetkilerle giriş; kaldırılınca oturum hemen kapanır). | Y |
| **Parola sıfırla** | Yeni geçici parola; hesap kilitliyse kilit de açılır. | Y |
| **Kilidi aç** | Çok sayıda hatalı girişten sonra kilitlenen hesabı açar. | Y |
| **Arama · rol süzgeci** | Kullanıcı adı veya ad soyad; role göre süzme. | Y |
| **Pasife al · Sil** | Pasif kullanıcı giriş yapamaz. **Sil** yalnız hiç stok işlemi yapmamış hesap içindir (geçmiş korunur); kendi hesabınız ve son yönetici silinemez. | Y |

---

## 18. Ayarlar

![Ayarlar](guide/tr/23_settings.png)

Soldaki bölümler: **Genel · Stok ve denetim · Veri ve yedek · Bildirim ve arka plan · Destek · Hakkında**.
Ayarları yalnız **Yönetici** değiştirir (Genel'deki kişisel ayarlar herkesindir).

**Genel**

| Öğe | Ne yapar |
|---|---|
| **Hesabım → Parolamı değiştir** | Kendi parolanız. |
| **Görünüm** | Tema (Açık, Koyu, Office, VS Açık / Koyu), **Dil** (Türkçe / English, yeniden başlatınca), vurgu rengi, **Animasyonlar**. |

**Stok ve denetim**

| Öğe | Ne yapar |
|---|---|
| **Firma → Kaydet** | Kenar çubuğunda ve pencere başlığında görünen firma adı. |
| **Uyarı eşiği** | Miktar ≤ min × çarpan olunca ürün *Uyarı* olur. |
| **Son kullanma** | Kaç gün kala uyarılacağı. |
| **Oturum güvenliği** | Bilgisayar bu süre kullanılmazsa oturum kapanır (0 = kapalı). |
| **Veri tutarlılığı → Stok tutarlılığını kontrol et** | Defter ↔ anlık stok, mühür zinciri, veritabanı korumaları. |
| **Olası hataları denetle** | Çift kayıt, adreslenmemiş giriş, kapatılmamış alan gibi şüpheli durumları listeler; hiçbir şey değiştirmez. |

**Veri ve yedek**

| Öğe | Ne yapar |
|---|---|
| **Toplu yükleme → Yükleme Excel'ini indir** | Raflar, ürünler, stok ve makineler tek dosyada; *Resimlerle* seçilirse resimler de. Her zaman indirilebilir. (Y) |
| **Toplu yükleme → Excel'i yükle…** | Dosyayı kontrol eder, parola ister ve yükler. **Stok yalnız bir kez yüklenir**; miktarsız dosya yalnız bilgileri kaydeder, yükleme açık kalır. Tek hata varsa hiçbir şey yüklenmez. Stok hareketi varsa kapalıdır. (Y) |
| **Yükleme klasörünü aç** | Excel ve *Resimler* klasörünün yeri; tam yedeklerin ikinci kopyası da buradadır. |
| **Excel'den ürün aktar** | Yalnız ürün bilgileri, kategoriler ve teknik özellikler. Stok değişmez. Dosya önce kontrol edilir; hatalı satırlar satır numarasıyla gösterilir. |
| **Excel'den makine aktar** | Makine adı, hat, istasyon ve plaka bilgileri. Önce kontrol edilir. |
| **Boş şablon oluştur** | Ürün veya makine için, uygulamadaki güncel listelerle boş Excel dosyası. |
| **Şimdi yedek al…** | Veritabanının anlık yedeği. |
| **Yedeği sına…** | Seçilen yedeği geçici bir kopyada açar: şema, stok bakiyeleri ve kayıt mühürleri kontrol edilir; gerçek veri değişmez. Son başarılı prova tarihi altta yazar. |
| **Yedekten geri yükle…** | Yedeği önce aynı provadan geçirir, sonra yerine koyar (önce güvenlik yedeği alınır). Başka açık oturum varsa yapılmaz. Yönetici parolası gerekir. |
| **Veri klasörünü aç** | `%USERPROFILE%\.wms` klasörünü açar. |
| **Yedek kopyası → Klasör seç… / Şimdi kopyala** | Günlük yedeğin ve resimlerin ağ klasörüne / USB'ye ikinci kopyası (mutlaka ayarlayın). Son 30 yedek ve son 12 ayın birer yedeği tutulur. |

**Bildirim ve arka plan**

| Öğe | Ne yapar |
|---|---|
| **Günlük e-posta özeti** | SMTP bilgileri, alıcılar, saat; **Etkin**, **Haftalık Excel raporu da gönder**, **Deneme gönder**. |
| **Arka planda çalışma** | **Pencere kapatılınca bildirim alanında çalışmaya devam et**, **Windows açılınca arka planda başlat**. |
| **Web arayüzü → Sunucu yönetimi** | **Sistem → Web sunucusu** sayfasını açar: durum kartları, **Başlat / Durdur**, **Yeniden başlat**, **Portu uygula**, adres + QR + sertifika; **Açık oturumlar** (kullanıcı, rol, IP, cihaz, giriş, son etkinlik; **Oturumu kapat / Tümünü kapat**); **Erişim kaydı** (girişler, hatalı / reddedilen girişler, işlemler, hatalar; dönem, tür, kullanıcı süzgeci, arama, **Excel'e aktar**; 90 gün saklanır). Yalnız yönetici. |
| **Web arayüzü** | **Web arayüzünü aç (bu bilgisayarda)**, **Port** (varsayılan 8443), **Uygula**. Açıkken telefonda açılacak adresler, adresin **QR**'ı ve sertifika parmak izi görünür. Web arayüzü masaüstünün aynı menüsü ve sayfalarıyla gelir; yalnız Ayarlar ve Web sunucusu sayfası masaüstündedir (mal kabul, adresleme, etiket PDF'i, adres transferi, rezervasyon, sayım ve onay, geri alma, denetim kaydı, adresler, ürün düzenleme ve fotoğraf, kategoriler, stok kuralları, makineler, kullanıcılar dahil). Yalnız *Web arayüzüne girebilir* işaretli kullanıcılar, kendi yetkileriyle. Yalnız yönetici. |

**Destek**

| Öğe | Ne yapar |
|---|---|
| **Sistem bilgisini kopyala** | Sürüm, veritabanı, klasörler — destek için panoya. |
| **Destek paketi oluştur…** | Sistem bilgisi + günlükler + hata kaydı + şablonlar tek zip (isteğe bağlı parolasız veritabanı kopyası). |
| **İşlem günlüğünü aç** | `logs\wms.log`. |
| **Sık karşılaşılanlar** | Bilinen sorunlar ve çözümleri. |

**Hakkında**

| Öğe | Ne yapar |
|---|---|
| **Cihaz kilidi** | Bilgisayarın durumu, **Kayıtlı** (etkinleştirme kodundaki ad), cihaz kodu; **Etkinleştirme kodu gir…**. |
| **Güncelleme → Klasör seç… / Şimdi kontrol et / Güncelle** | Ağ klasöründeki yeni sürüm. *Güncelle* önce yedek alır, kurulum dosyasının imzasını doğrular, sonra kurar. |
| **Veri klasörü · GitHub sayfası** | Kısayollar. |
| **Neler yapar · Teknik bilgi · Açık kaynak bileşenler** | Bilgi kartları. |
| **Lisans ve sözleşmeler** | *Lisans ve Kullanım Bilgileri* ve *Kişisel Veriler (KVKK)* metinlerini açar. |

---

## 19. Kurulum ve kaldırma

| Adım | Seçenekler |
|---|---|
| **Dil** | Türkçe / English: sihirbaz, kısayol adları ve uygulamanın ilk dili. |
| **Kurulum bilgileri** | **Firma adı**, **Veritabanı adı** (veriler `%USERPROFILE%\.wms\<ad>.db`). |
| **Ek görevler** | Masaüstü kısayolu; Windows açılınca arka planda başlat. |
| **Kaldırma** (Ayarlar → Uygulamalar ya da Başlat menüsü → *kaldır*) | **Verileri ve lisansı koru** (önerilen) · **Yedekle, sonra sil** (doğrulanmış tek zip) · **Verileri ve lisansı sil** (onay kutusu gerekir). |

> Etkinleştirme (lisans) program klasöründe şifreli `license.bin` dosyasında durur; yalnız bu bilgisayarda
> açılır. Güncelleme onu korur, kaldırma seçeneğe göre korur ya da siler.
