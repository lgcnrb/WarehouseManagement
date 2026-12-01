# Depo Yönetimi — Resimli Kullanım Kılavuzu

**Sürüm 1.8** · Bakım / yedek parça deposu için stok, adres, kullanım ve sayım takibi

> Ekran görüntüleri örnek fabrika verisiyle alınmıştır (otomotiv yan sanayi: pres, kaynak, boyahane, montaj,
> talaşlı imalat, plastik enjeksiyon). Sizin ekranınızda kendi ürün, raf ve makine adlarınız görünür.

---

## İçindekiler

**Herkes için**

0. [Bu sürümde yeni (1.8.6)](#bu-sürümde-yeni-186)
1. [Hızlı başlangıç](#1-hızlı-başlangıç)
   - [Ne nerede? (menü haritası)](#ne-nerede-menü-haritası)
   - [Adım adım: adres, kategori, ürün, makine](#adım-adım-adres-kategori-ürün-makine)
2. [Başlarken](#2-başlarken)
3. [Temel kavramlar](#3-temel-kavramlar)
4. [Eğitim: bir paketin yolculuğu, adım adım](#4-eğitim-bir-paketin-yolculuğu-adım-adım)
5. [Barkod ve etiket okutma](#5-barkod-ve-etiket-okutma)

**Depo işlemleri**

6. [Gösterge paneli](#6-gösterge-paneli)
7. [Mal geldi — mal kabul](#7-mal-geldi--mal-kabul)
8. [Rafa koy — adresleme](#8-rafa-koy--adresleme)
9. [Etiketler](#9-etiketler)
10. [Taşıma: Küçük depoya gönder ve Adres transferi](#10-taşıma-küçük-depoya-gönder-ve-adres-transferi)
11. [Kullanım: parçayı makineye vermek](#11-kullanım-parçayı-makineye-vermek)
12. [Rezervasyonlar](#12-rezervasyonlar)
13. [Sayım](#13-sayım)
14. [Saha terminali](#14-saha-terminali)
15. [Yanlış işlemi geri almak](#15-yanlış-işlemi-geri-almak)

**Kayıtlar, tanımlar, sistem**

16. [Kayıtlar: Stok, Hareketler, Raporlar, Denetim](#16-kayıtlar-stok-hareketler-raporlar-denetim)
17. [Eksik listesi (satın alma)](#17-eksik-listesi-satın-alma)
18. [Tanımlar: Ürünler, Stok kuralları, Adresler, Makineler, Listeler](#18-tanımlar-ürünler-stok-kuralları-adresler-makineler-listeler)
19. [Ekipman](#19-ekipman)
20. [Sistem: Kullanıcılar ve Ayarlar](#20-sistem-kullanıcılar-ve-ayarlar)
21. [İlk kurulum (yönetici)](#21-ilk-kurulum-yönetici)
22. [Yönetici kontrol listesi](#22-yönetici-kontrol-listesi)

**Yardım**

23. [Sık karşılaşılan durumlar](#23-sık-karşılaşılan-durumlar)
24. [Kısa yollar](#24-kısa-yollar)
25. [Sözlük](#25-sözlük)

---

## Bu sürümde yeni (1.8.6)

- **Ürün etiketi yeniden kart düzeninde:** stok kodu, QR, ürün adı, marka ve model, miktar ve barkod (şablona göre).
  Adres ve ekipman etiketleri değişmedi. İçeriği her etiket türü için yine siz seçersiniz.

**1.8.5 ile gelenler**

- **Kolay ürün girişi:** yalnız ad ve kategori zorunludur; stok kodunu sistem verir. *Benzer üründen doldur…*, *Kaydet
  ve yeni* ve *Kategoriye yeni özellik…* ile daha az yazarsınız.
- **IFS kodu isteğe bağlıdır:** yönetici onaylayınca kaydedilir; yalnız yönetici ve sipariş listesi gösterir.
  Onaylanmayan kodlar ve sipariş gereken ürünlerdeki eksik kodlar kritik uyarı verir.
- **Excel:** *Kayıtlı ürünleri indir* → düzelt → *Excel'den ürün aktar*. Kaydetmeden önce bütün hatalar ve her değişikliğin
  eski ve yeni değeri görünür. Hücredeki veya *Resimler* klasöründeki resimler ürüne eklenir (klasör yalnız masaüstünde).
- **Adresler:** kodu değiştirin, ürün tanımlayın veya adresi silin. Kullanılmış raf geçmişiyle kullanımdan kalkar.
- **Etiketler:** QR ile birlikte ne basılacağını her etiket türü için siz seçersiniz. Üründe **üç fotoğraf** olabilir.

**1.8.4 ile gelenler**

- **Lisans ve sözleşmeler:** *Ayarlar → Hakkında* sayfasında *Lisans ve Kullanım Bilgileri* ile *Kişisel Veriler
  (KVKK)* metni açılır (masaüstü ve web). Kurulumda gösterilen metinlerle aynıdır.
- **MIT lisansı:** uygulamanın kendi kodu artık MIT lisansıyla sunulur.

**1.8.3 ile gelenler**

- **Ürün bilgisi:** fotoğrafa tıklayınca büyük açılır; ürünün kullanıldığı makineler hat ve istasyonuyla görünür
  (masaüstü ve web).
- **Web'de yazdıklarınız kaybolmaz:** sayfa güncellenince seçtiğiniz satır ve kaydetmediğiniz değişiklikler kalır.
  Telefonda satıra dokununca ayrıntılar açılır; *Listeye dön* ile listeye dönülür.
- **İstatistikler (yönetici):** *Ayarlar → İstatistikler* web isteklerini, sorunları ve yanıt sürelerini gösterir.
- **Telefon adresi:** QR kod, bağlı olan ağ kartının adresini açar; sanal ağ ve VPN adresleri ayrı yazılır.
- **Excel'den ürün ve makine aktarımı:** *Ayarlar → Veri ve yedek*'te boş şablonu oluşturun, doldurun ve aktarın.
  Önce dosya kontrol edilir: kaç kaydın yeni olduğu, kaçının güncelleneceği ve hatalı satırlar görünür. Siz onaylayınca
  yedek alınır ve kaydedilir. Ürün aktarımı stoğu değiştirmez; boş hücreler mevcut bilgiyi silmez (masaüstü ve web).
- **Alana ver:** *Makineye ver* adımının yeni adı. Parça önce alana verilir; makine, *Kullanıldı* adımında seçilir.
- **Web'de Hakkında:** masaüstündeki bilgilerle aynı; sistem bilgisi tek düğmeyle kopyalanır.

**1.8.2 ile gelenler**

- **Kılavuz güncel:** bütün ekran görüntüleri yenilendi; menü yolları, roller, Ayarlar bölümleri ve gösterge
  panelindeki işler şimdiki ekranlarla aynı.
- **Telefonda kamerayla okutma her telefonda:** Android'de de iPhone'da (Safari) da *Kamera* düğmesi etiketi okur;
  okunan kod okutma kutusunda görünür ve Enter'a basılmış gibi işlenir. İzin verilmediyse ya da kamera başka
  uygulamada açıksa ne yapılacağı ekranda yazar ([Bölüm 14](#14-saha-terminali)).
- **Web sayfaları kendi kendine yenilenmez:** sayfa yalnız gerçekten bir kayıt yapıldığında güncellenir; bir şey
  yazarken ya da pencere açıkken beklenir, kaldığınız yer korunur. Telefonda listeyi aşağı çekmek sayfayı yeniden
  yüklemez.
- **Telefonda düzen:** yardım simgesi başlığın yanında, uyarılar alt alta, adım düğmeleri kesilmeden alt satıra
  geçer, kartlar birbirinin üstüne binmez.
- **Ayarlar:** maliyet para birimi (₺ / $ / €) seçilebilir; ekipmana küçük etiket basılabilir ([Bölüm 19](#19-ekipman)).

**1.8.0 ile gelenler**

- **Ekipman (yeni menü):** kimde ne var, nerede ne var; etiket kodu, tarihler, kalibrasyon ve fotoğraflar. Yalnız
  bilgi amaçlıdır, stoğu etkilemez ([Bölüm 19](#19-ekipman)).
- **Daha sade menü:** Adres transferi *İşlemler*'in, Denetim kaydı *Kullanıcılar*'ın, Web sunucusu *Ayarlar*'ın
  içinde bir sekme; Ekipman *Kayıtlar*'da, Tanımlar Ürünler ile başlar.
- **Listeler sayfası:** bölümler kullanıldıkları yere göre gruplandı, adları ne işe yaradıklarını söylüyor.
- **Daha hızlı:** Stok durumu ve Stok kuralları sayfaları çok daha hızlı açılır (binlerce üründe de).
- **Eğitim:** [Bölüm 4](#4-eğitim-bir-paketin-yolculuğu-adım-adım) baştan sona adım adım bir paketin yolculuğu.

**1.7.0 ile gelenler**

- **İşlem adları sadeleşti:** Mal kabul → **Mal geldi**, Adresleme → **Rafa koy**, Depolar arası transfer →
  **Küçük depoya gönder**, Tüket → **Kullanıldı**, Alandan iade →
  **Kullanılmayanı geri getir**. Kurallar değişmedi.
- **Önce okut:** İşlemler'de etiketi okutun; partinin bulunduğu yere göre doğru adım kendiliğinden açılır
  ([Bölüm 5](#5-barkod-ve-etiket-okutma)).
- **Bugün yapılacaklar:** operatörün açılış ekranı yalnız kendi işlerini gösterir; uyarı bantları yalnız gösterge
  panelinde ve işi o olana görünür.
- **Açık sayfalar:** yönetici her kullanıcının menüsünde hangi sayfaların olacağını seçer
  ([Bölüm 20](#20-sistem-kullanıcılar-ve-ayarlar)).
- **Tek oturum:** bir kullanıcı aynı anda tek yerden (masaüstü ya da web) girer; yönetici sınırsızdır.
- **Listeler ve tanımlar:** kategoriler, markalar, tedarikçiler, sarf türleri, teknik değerler ve makine etiketi
  tek sayfada ([Bölüm 18](#18-tanımlar-ürünler-stok-kuralları-adresler-makineler-listeler)).
- **Makineler:** etiket (plaka) bilgileri ve fotoğrafı, parçaya planlı değişim aralığı ve bildirimi.
- **Ürünler:** sarf malzeme türü, pasife alma nedeni, tanımlı raflarda arama.
- **Küçük depoya gönder:** öneriler formun altında; raf her zaman tanımlı ya da önerilen boş raf.
- **Web:** cihaz başına bir kez sertifika kurulunca "bağlantı gizli değil" uyarısı çıkmaz
  ([Bölüm 14](#14-saha-terminali)).

---

## 1. Hızlı başlangıç

Yalnızca birkaç dakikanız varsa bu bölümü okuyun. İşlemler ekranının üstündeki dört adım, parçanın depodaki yolunu
soldan sağa izler: **Mal geldi → Rafa koy → Küçük depoya gönder → Makine**. Etiketi okutursanız doğru adım kendiliğinden açılır.

| Adım | Ne zaman | Nerede | Sonuç |
|---|---|---|---|
| **1 · Mal geldi** | Tedarikçiden ürün geldiğinde | İşlemler → 1 · Mal geldi | Her kabul kaydı bir **parti kodu** alır; etiketini basıp ürüne yapıştırırsınız. Ürün giriş alanında bekler. |
| **2 · Rafa koy** | Paketi rafa koyarken | İşlemler → 2 · Rafa koy | Etiketi okutup rafı seçersiniz; partinin tamamı rafa geçer. |
| **3 · Küçük depoya gönder** | Hatta / makinede lazım olacak parçayı hazırlarken | İşlemler → 3 · Küçük depoya gönder | Parça ana depodan küçük depoya geçer. Gerekirse küçük depodan ana depoya geri alınır. |
| **4 · Makine** | Parça makineye verilirken | İşlemler → 4 · Makine veya Saha terminali | *Alana ver* (yalnızca küçük depodan) → kullanılınca *Kullanıldı* (makine seçilir) → artanı *Kullanılmayanı geri getir*. |

Sayım ayrıca yapılır: yönetici rafı sayıma açınca **Sayım → Say** ile rafta gördüğünüzü yazarsınız; fark varsa
mühendis onaylar.

**Beş altın kural**

1. **Her partiye etiket.** Mal kabulde basılan etiket ürüne hemen yapıştırılır; sonraki bütün işlemler bu etiket
   okutularak yapılır.
2. **Önce adresle, sonra kullan.** Giriş alanında bekleyen (rafa konmamış) parça tüketime verilemez.
3. **Her ürünün kendi rafı var.** Ürün yalnız tanımlı rafına konur; uygulama başka rafa izin vermez.
4. **Silme yok, geri alma var.** Yanlış kaydı *Geri al* ile düzeltin; kayıt silinmez, ters kaydı yazılır.
5. **Sayımda gördüğünüzü yazın.** Sistemdeki miktar size gösterilmez; rafta ne varsa onu girin.

> **Stok doğruluğu önce gelir.** Uygulama yanlış kaydı daha kaydetmeden durdurur: eksi stok, tanımsız rafa koyma,
> aynı partiyi iki yere koyma, mükerrer kabul gibi durumlarda açıklayıcı bir mesaj görürsünüz ve hiçbir şey
> kaydedilmez. Mesajı okuyun; ne yapmanız gerektiği çoğunlukla mesajda yazar.

---

![Genel akış: kurulumdan rapora](flow/01_overview.svg)

### Ne nerede? (menü haritası)

| Yapmak istediğiniz | Menü → yer |
|---|---|
| Raf adresi oluşturmak (ana depo / küçük depo) | **Tanımlar → Adresler** → *Toplu adres üret* veya *Tek adres ekle* |
| Kategori oluşturmak | **Tanımlar → Ürünler** → **Kategoriler** |
| Ürün tanımlamak | **Tanımlar → Ürünler** → **Yeni ürün** (ya da *Mal geldi* ekranındaki **Yeni ürün**) |
| Ürünün rafını değiştirmek | **Tanımlar → Ürünler** → ürüne çift tıklayın → **Düzenle** → *Tanımlı adresler* |
| Bir ürünün nerede, ne kadar olduğunu görmek | **Tanımlar → Ürünler** → ürüne çift tıklayın (**Ürün bilgisi**) |
| Makine / hat eklemek | **Tanımlar → Makineler** → **Yeni makine** |
| Min / max (kritik stok) | **Tanımlar → Stok kuralları** |
| Gelen malı almak | **Depo işlemleri → İşlemler → 1 · Mal geldi** |
| Paketi rafa koymak | **İşlemler → 2 · Rafa koy** |
| Parçayı makineye vermek | **İşlemler → 4 · Makine** (Alana ver / Kullanıldı / Kullanılmayanı geri getir) |
| Ana depodan küçük depoya taşımak | **İşlemler → 3 · Küçük depoya gönder** |
| Etiket basmak | **Depo işlemleri → Etiketler** |
| Sayım | **Depo işlemleri → Sayım** |
| Bir rafı toplu boşaltmak / düzenlemek | **İşlemler → Adres transferi** |
| Ekipman: kimde, nerede, kalibrasyon | **Kayıtlar → Ekipman** |
| Listeler (marka, tedarikçi, teknik değer, kişi…) | **Tanımlar → Listeler** |
| Stok, hareket, rapor | **Kayıtlar** bölümü |
| Kim ne yaptı (denetim kaydı) | **Sistem → Kullanıcılar → Denetim kaydı** (mühendis: *Kayıtlar → Denetim kaydı*) |
| Telefon / tablet erişimi | **Sistem → Ayarlar → Web sunucusu** |
| Kullanıcı, yedek, dil, tema | **Sistem → Kullanıcılar / Ayarlar** |

### Adım adım: adres, kategori, ürün, makine

Yeni kurulumda bu sırayla ilerleyin (mühendis veya yönetici hesabıyla).

**1 · Raf adreslerini oluşturun** — *Tanımlar → Adresler*

![Adresler](guide/tr/18_locations.png)

1. Sağdaki **Toplu adres üret** kartında **Depo** seçin: *Ana depo* veya *Küçük depo*.
2. **Raf harfleri** (ör. `A,B,C`), **Bölme sayısı** ve **Kat sayısı** girin. Altta oluşacak adresler görünür
   (ör. *18 adres: A1-1 … C3-2*).
3. **Adresleri üret** deyin. Raf kodu *raf harfi + bölme - kat* biçimindedir: `A3-2` = A rafı, 3. bölme, 2. kat.
4. Sonradan tek raf eklemek için **Tek adres ekle**: depoyu seçin, raf kodunu yazın (ör. `E1-1`), **Ekle**.
5. Raf etiketlerini **Etiketler** sayfasından basıp raflara yapıştırın.

> Giriş alanı, ekipman alanı, yolda ve karantina sistem adresleridir; kendiliğinden vardır, elle oluşturulmaz.

**2 · Kategori oluşturun** — *Tanımlar → Ürünler → Kategoriler*

1. **Yeni kategori** deyin, **Ad** yazın (ör. *Vakum*, *Pnömatik*, *Sensör*).
2. **Stok kodu öneki** isteğe bağlıdır (ör. `VKM`); boş bırakılırsa addan üretilir. Ürünlerin stok kodu bu önekle
   başlar (`VKM-0001`).
3. **Teknik özellik alanları:** her satıra bir alan, `Etiket | tip | birim` biçiminde. Örnek:
   `Güç | sayı | kW`, `Gerilim | sayı | V`, `Bağlantı | metin |`. Bu alanlar ürün kartında doldurulur.
4. **Kaydet**.

**3 · Ürün tanımlayın** — *Tanımlar → Ürünler → Yeni ürün*

![Ürünler](guide/tr/19_products.png)

1. **Ürün adı** (ör. *5/2 solenoid valf*) ve **Kategori** seçin. Biliyorsanız **Marka** ve **Model**i de girin
   (ör. `VALF-ORNEK-01`).
2. **Birim**i seçin, kategorinin teknik özelliklerini doldurun. Raf için **Diğer bilgiler**'i açın.
3. **Tanımlı adresler:** ürünün duracağı raf (ör. `ANA:A1-1`; küçük depoda da duracaksa `KUCUK:K1-2`). Boş
   bırakabilirsiniz: rafı ilk **Mal geldi**'de seçersiniz.
4. İsteğe bağlı: **Barkodlar** (kutudaki tedarikçi barkodu), **Raf ömrü**, **Muadil**, **Fotoğraf**.
5. **Kaydet**. Stok kodu kendiliğinden verilir.

> Çok sayıda ürün için **Excel'den aktar** kullanın.

**4 · Makine ekleyin** — *Tanımlar → Makineler → Yeni makine*

![Makineler](guide/tr/21_machines.png)

1. **Makine adı** (ör. *Hat 1 · Pres 2*), **Hat / bölüm** (listeden seçin ya da yeni yazın, ör. *Hat 1 — Montaj*), **İstasyon** (ör. *2. istasyon*), isteğe bağlı **Üretici**, **Model**, **Seri no**, **Not**. Makineler sayfasında **Tüm hatlar** süzgeciyle bir hattın makineleri ayrı görülür.
2. **Kaydet**. Kullanım kaydında makine bu listeden seçilir.
3. Sağdaki **Makineye uyan parçalar**: parçayı yazıp **Ekle**. Bir parça makineye verildikçe liste kendiliğinden
   de öğrenir.

**5 · İlk stoğu alın** — *İşlemler → 1 · Mal geldi*, sonra *Rafa koy* ([Bölüm 7](#7-mal-geldi--mal-kabul)).

---

## 2. Başlarken

### Kurulum ve ilk açılış

1. `WarehouseManagement-Setup-<sürüm>.exe` dosyasını çalıştırın. Yönetici hakkı gerekmez. Kurulum sihirbazındaki
   **Kurulum bilgileri** sayfasında **firma adını** (uygulamanın başlığında ve kenar çubuğunda görünür; sonradan
   Ayarlar → Firma'dan değiştirilebilir) ve **veritabanı adını** (boş bırakılırsa `warehouse`) girin.
2. **Cihaz etkinleştirme:** Uygulama yalnız etkinleştirilmiş bilgisayarlarda çalışır. İlk açılışta çıkan pencerede
   bu bilgisayarın **cihaz kodu** yazar (ör. `7KQ4M-2XHTA`). Bu kodu satıcınıza iletin; size gelen
   **etkinleştirme kodunu** (`WMS3-…` ile başlayan uzun metin; içinde kayıtlı ad vardır) kopyalayıp aynı penceredeki **Yapıştır** düğmesiyle
   yapıştırın ve **Etkinleştir** deyin. Her bilgisayar ayrı kod ister; kod başka bilgisayarda geçmez.
3. İlk açılışta **yönetici hesabı** oluşturulur. Bu hesapla diğer kullanıcıları ekleyin
   (bkz. [Kullanıcılar](#kullanıcılar)). Yeni kurulumdaysanız [İlk kurulum](#21-ilk-kurulum-yönetici) bölümünü izleyin.
4. **Güncelleme:** yeni sürümün kurulum dosyasını mevcut kurulumun üzerine kurun. Verileriniz korunur ve
   güncellemeden önce otomatik yedek alınır. Ağ klasöründen güncelleme ayarlıysa uygulama yeni sürümü kendisi
   bildirir.
5. **Kaldırma:** Windows Ayarlar → Uygulamalar → *Depo Yönetimi* → Kaldır (ya da Başlat menüsündeki *kaldır*
   kısayolu). Açılan pencerede verileriniz ve lisansınız için birini seçin: **koru** (yalnız program kaldırılır,
   yeniden kurunca kaldığınız yerden devam edersiniz), **yedekle, sonra sil** (veriler ve lisans tek bir zip
   dosyasına yedeklenir, yedek doğrulandıktan sonra silinir) ya da **sil** (kalıcıdır, geri alınamaz).

> **Windows "uygulama engellendi" derse:** Yeni kurulan programı Windows ilk açılışta kısa süre denetleyebilir.
> Birkaç saniye bekleyip yeniden açın.
>
> **Kılavuzu açmak:** sol alttaki kullanıcı kartındaki **⋯** düğmesi → **Kullanım kılavuzu**. Pencerenin altındaki
> **HTML olarak kaydet…** ile kılavuzun resimli tek dosyalık kopyasını alıp e-postayla gönderebilir veya
> yazdırabilirsiniz.

### Roller — kim ne yapabilir?

| Yetki | Yönetici | Mühendis | Operatör | İzleyici |
|---|:-:|:-:|:-:|:-:|
| Mal geldi, rafa koy, küçük depoya gönder, alana ver, kullanıldı, geri getir | ✔ | ✔ | ✔ | |
| Sayım girişi (operatör için **kör sayım**) | ✔ | ✔ | ✔ | |
| Etiket basma | ✔ | ✔ | ✔ | |
| Kendi bugünkü işlemini geri alma | ✔ | ✔ | ✔ | |
| Herkesin işlemini geri alma | ✔ | ✔ | | |
| Açık sayım ve stok düzeltme | ✔ | ✔ | | |
| Rafları sayıma açma, sayım farkını onaylama | ✔ | ✔ | | |
| Rezervasyon | ✔ | ✔ | | |
| Ürün, kategori, adres, makine, barkod tanımları | ✔ | ✔ | | |
| Stok kuralları (min / max) | ✔ | ✔ | | |
| Denetim kaydı | ✔ | ✔ | | |
| Ekipman ekleme / düzenleme | ✔ | ✔ | | |
| Maliyet (birim fiyat, stok değeri — yalnız masaüstü) | ✔ | ✔ | | |
| Kullanıcılar, ayarlar, yedekleme | ✔ | | | |
| Stok, ürün, hareket, rapor ve ekipmanı görme | ✔ | ✔ | ✔ | ✔ |

Yetkiniz olmayan menü ve düğmeler size hiç görünmez ya da soluk görünür. Yönetici, her kullanıcının menüsünde hangi sayfaların olacağını ayrıca seçebilir ([Bölüm 20](#20-sistem-kullanıcılar-ve-ayarlar)).

### Ekran düzeni

![Gösterge paneli ve ekran düzeni](guide/tr/01_dashboard.png)

- **Sol menü** iş akışı sırasıyla dizilmiştir: *Genel → Depo işlemleri → Kayıtlar → Tanımlar → Sistem*. Menüdeki
  sayı rozetleri bekleyen işi gösterir (ör. adreslenmeyi bekleyen paket sayısı). En alttaki **Menüyü daralt**
  (Ctrl+B) ile yalnız simgeler kalır. Bazı sayfalar ilgili sayfanın içinde bir sekmedir: **Adres transferi** →
  *İşlemler*, **Denetim kaydı** → *Kullanıcılar*, **Web sunucusu** → *Ayarlar* (o sayfayı açamayan kullanıcıda menüde
  kalır; ör. mühendis Denetim kaydını *Kayıtlar*'da görür).
- **Arama kutusu (Ctrl+K):** menü, işlem, rapor, ürün, adres ya da ekipman kodu yazın; doğrudan oraya gidersiniz.
- **Uyarı bandı (gösterge panelinin üstünde):** küçük depoda azalan ürünler (**Transfer et**) ve ana depoda kritik
  seviyedekiler (**Eksik listesi**); yalnız işi o olana görünür. Tıklayınca ilgili ekran açılır.
- **Zil simgesi:** bildirimler (yedek, stok uyarısı, onay bekleyen sayım…).
- **Güneş / ay simgesi:** açık / koyu tema.
- **ⓘ düğmesi (her sayfanın sağ üstünde):** o sayfanın kısa yardımı.
- **Sol alttaki kullanıcı kartı:** ayarlar, tema, klavye kısayolları, **Kullanım kılavuzu**, parola değiştirme,
  oturumu kapatma.

---

## 3. Temel kavramlar

| Kavram | Açıklama |
|---|---|
| **Ana depo (ANA)** | Asıl stok. Raf adresleri `ANA:A1-1` biçimindedir: *raf harfi + bölme – kat*. |
| **Küçük depo (KUCUK)** | Hat başı / atölye deposu. Sık kullanılan parçalar burada da tutulur, ana depodan beslenir. |
| **Giriş alanı (GIRIS)** | Gelen malın rafa konmadan önce beklediği yer (`ANA:GIRIS`). Buradaki stok henüz adreslenmemiştir ve kullanılamaz. |
| **Ekipman alanı (ALAN)** | Makineye / hatta verilmiş ama henüz "kullanıldı" sayılmamış parçalar. Buradaki parça ya tüketilir ya depoya iade edilir. |
| **Parti kodu** | Sistemin her mal kabul kaydına verdiği benzersiz kod. Tiresiz 14 rakamdır: tarih-saat + o günün sıra numarası (ör. `26111012320001` = 10.11.2026 12:32, günün 1. kaydı). Etiketteki barkod bu kodu taşır; **işlemler parti koduyla yürür**. Çıkışta varsayılan **en eski parti önce**dir. |
| **Alt parti** | Bir partinin yalnız bir kısmı başka yere giderse ayrılan kısım, koda parça numarası eklenmiş yeni bir kod alır (ör. `…000101`, `…000102`; 99. parçadan sonra `00` ve altı hane) ve yeni etiketi basılır. |
| **Tanımlı raf** | Her ürün yalnız kendisine tanımlı rafa konabilir. Yeni ürünün rafı Mal geldi'de tanımlanır; sonra başka rafa konamaz. Aynı parti iki adreste bulunamaz. |
| **Hareket defteri** | Her işlem silinmez bir kayıt olarak yazılır. Yanlış işlem silinmez, **geri alınır** (ters kayıt). Stok her zaman bu defterden hesaplanır. |
| **Min / max (hedef)** | Stok kuralı. Kullanılabilir miktar *min*'e inince ürün **kritik** olur, *min × çarpan* altında **uyarı** verir. *Max* önerilen sipariş miktarının hedefidir. |
| **Rezervasyon** | Planlı bir iş için parçanın şimdiden ayrılması. Stok yerinden oynamaz. |

---

## 4. Eğitim: bir paketin yolculuğu, adım adım

Bu bölüm yeni başlayan biri için yazıldı. Bir rulman paketini depoya girişinden makinede kullanılmasına kadar
takip ediyoruz. Her adımda **ne zaman** yapılacağı, **ne yapacağınız**, **ekranda ne göreceğiniz** ve **stokta ne
değişeceği** yazıyor. Bir kez baştan sona uygulayın; diğer bütün işler aynı mantıkla ilerler.

![Bir paketin yolculuğu](guide/tr/00_flow.png)

> **Altın kural:** her adımda önce etiketi okutun. Uygulama paketin nerede olduğunu bilir; doğru adımı açar ve
> formu doldurur. Siz yalnız miktarı kontrol edip **İşlemi kaydet**'e basarsınız.

**Örnek:** bakım ekibi **6205 rulman** istedi; tedarikçiden toplam **60 adet** geldi.

### 1 · Mal geldi — paketi kabul edin

**Ne zaman:** tedarikçiden mal geldiğinde, irsaliye elinizdeyken.

1. **İşlemler → 1 · Mal geldi** sekmesini açın.
2. Ürünü seçin ya da kutudaki barkodu okutun. Ürün listede yoksa **Yeni ürün** ile tanımlayın.
3. **Miktar** alanına gelen toplamı yazın: `60`. Kutuda son kullanma tarihi varsa SKT'yi girin.
4. **İşlemi kaydet**'e basın; parti etiketi yazıcıya gider.
5. Etiketi ürünün üzerine yapıştırın.

- **Ekranda:** 1 parti kodu oluşur (ör. `…0001`); menüdeki *İşlemler* rozeti **1** olur.
- **Stokta:** 60 adet **giriş alanında** (`ANA:GIRIS`) görünür. Henüz rafta değildir, kullanılamaz.

![Mal geldi](guide/tr/04_goods_receipt.png)

> **Dikkat:** gelen toplam miktarı sayıp yazın. Yanlış kaydettiyseniz
> *Hareketler* ekranından **Geri al** ile düzeltin ([bölüm 15](#15-yanlış-işlemi-geri-almak)).

### 2 · Rafa koy — paketi rafına yerleştirin

**Ne zaman:** paketler giriş alanında bekliyorsa (İşlemler rozetinde sayı varsa).

1. Paketi rafın başına götürün ve **etiketini okutun**; *2 · Rafa koy* kendiliğinden açılır.
2. Ürün, miktar (`20`) ve ürünün **tanımlı rafı** (ör. `ANA:B2-3`) gelir; doğru olduğunu kontrol edin.
3. **İşlemi kaydet**'e basın.

- **Stokta:** paket giriş alanından rafa geçer; artık **kullanılabilir stok**tur.

![Rafa koy](guide/tr/05_putaway.png)

> **İpucu:** paket her zaman bütün olarak rafa konur, miktar değiştirilmez. Ürünün tanımlı rafı yoksa önce
> *Tanımlar → Ürünler*'de ürünü açıp *Tanımlı adresler*'den rafını işaretleyin.

### 3 · Küçük depoya gönder — hatta yakın stoğu doldurun

**Ne zaman:** küçük depo hedefin altına düştüğünde. Gösterge panelindeki *Transfer önerileri* ve sarı uyarı bandı
bunu söyler.

1. **İşlemler → 3 · Küçük depoya gönder** sekmesini açın (ya da öneri satırındaki **çek** düğmesine basın).
2. Ana depodaki paketin etiketini okutun ve gönderilecek miktarı yazın (ör. `5`).
3. Hedef raf kendiliğinden seçilir: ürünün küçük depodaki rafı ya da önerilen boş bir raf. **İşlemi kaydet**.

- **Stokta:** ana depoda 15, küçük depoda 5 adet görünür.

> **İpucu:** bir rafı tümüyle boşaltacaksanız **İşlemler → Adres transferi** sekmesi birden çok ürünü tek seferde
> taşır.

### 4 · Alana ver — parçayı bakımcıya teslim edin

**Ne zaman:** bakımcı bir makine için parça istediğinde.

1. **İşlemler → 4 · Makine → Alana ver** sekmesini açın.
2. Küçük depodaki paketin etiketini okutun, **hangi alana** verildiğini kontrol edin ve miktarı yazın (`2`). Makine
   bu adımda sorulmaz; *Kullanıldı* adımında seçilir.
3. **İşlemi kaydet**.

- **Stokta:** küçük depoda 3 kalır; 2 adet **alanda** görünür. Henüz kullanılmış sayılmaz, stoktan düşmez.

![Alana ver](guide/tr/07_issue_area.png)

### 5 · Kullanıldı — kullanılanı stoktan düşün

**Ne zaman:** iş bitti, parça makineye takıldı.

1. **İşlemler → 4 · Makine → Kullanıldı** sekmesini açın (makinedeki parçanın etiketini okutmak da açar).
2. Makineyi ve **ne için** kullanıldığını (ör. *Arıza*, *Periyodik bakım*) seçin, miktarı yazın (`1`).
3. **İşlemi kaydet**.

- **Stokta:** 1 adet stoktan düşer; makinenin kullanım geçmişine ve raporlara yazılır.

![Kullanıldı](guide/tr/06_issue.png)

### 6 · Kullanılmayanı geri getir — artanı depoya döndürün

**Ne zaman:** makineye verilen parçanın bir kısmı kullanılmadıysa.

1. **İşlemler → 4 · Makine → Kullanılmayanı geri getir** sekmesini açın, miktarı yazın (`1`), **İşlemi kaydet**.
2. Parça küçük deponun **giriş alanına** döner. Etiketini okutun ve **Rafa koy** ile rafına yerleştirin.

> **Dikkat:** kullanılmayan parçayı makinede unutmayın. Gösterge panelinde *ürün alanda, kapatılmadı* işi çıkar ve
> sayımlar tutmaz.

### 7 · Sayım — ay sonunda kontrol edin

1. Mühendis **Sayım → Sayım aç** ile rafı (ör. `ANA:B2-3`) sayıma açar.
2. Operatör **Sayım** ekranında rafın etiketini okutur ve gördüğü miktarı yazar. Bu bir kör sayımdır: sistemdeki
   miktar gösterilmez.
3. Fark yoksa sayım kendiliğinden kapanır. Fark varsa mühendis onaylar ya da yeniden saydırır
   ([bölüm 13](#13-sayım)).

### Kendinizi kontrol edin

| Soru | Cevap |
|---|---|
| Giriş alanındaki paket kullanılabilir mi? | Hayır. Önce **Rafa koy** yapılmalı. |
| Makineye verilen parça stoktan düştü mü? | Hayır. **Kullanıldı** kaydedilince düşer. |
| Yanlış miktar kaydettim, ne yapmalıyım? | *Hareketler* ekranında satırı seçin, **Geri al**'a basın ve nedeni seçin. |
| Etiket okunmuyor, ne yapmalıyım? | *Etiketler → Son baskılar*'dan yeniden basın ya da parti kodunu yazıp Enter'a basın. |
| Hangi adımda olduğumu bilmiyorum. | Etiketi okutun; uygulama doğru adımı açar. |

---

## 5. Barkod ve etiket okutma

Uygulama USB / kablosuz barkod okuyucularla çalışır. Okuyucu klavye gibi davranır; ek ayar gerekmez.

> **Önce okut:** İşlemler ekranında hangi adımda olduğunuz önemli değil. Parti etiketini okutun; parti giriş
> alanındaysa **Rafa koy**, ana depo rafındaysa **Küçük depoya gönder**, küçük depo rafındaysa **Alana ver**,
> makinedeyse **Kullanıldı** açılır ve form dolar. Açık olan adım partiye uyuyorsa değişmez.

- **Ne okutulur?** Parti etiketinin altındaki **barkod** (parti kodu), raf etiketindeki barkod (adres) veya
  tedarikçinin kutu barkodu. Parti kodu okutulunca **ürün, raf ve miktar kendiliğinden dolar.**
- **Nereye okutulur?** Ekrandaki okutma kutusuna (QR / barkod simgeli alan) veya ilgili seçim kutusuna. Okuyucu
  sonunda Enter gönderir; değer hemen işlenir.
- **Tanınmayan tedarikçi barkodu:** uygulama barkodu seçili ürüne bağlamayı önerir. Bağlarsanız bir dahaki
  okutmada ürün kendiliğinden gelir.
- **Okuyucu yoksa:** parti kodunu klavyeyle yazıp Enter'a basın veya listeden seçin. Eski tireli kodlar
  (ör. `260710-1026-01`) de geçerlidir.
- **Etiket okunmuyorsa:** *Etiketler → Son baskılar*'dan aynı etiketi yeniden basın.

---

## 6. Gösterge paneli

Yukarıdaki ekran görüntüsü gösterge panelidir. Güne buradan başlayın.

> **Operatörde:** açılış ekranı **Bugün yapılacaklar**dır: yalnız yapabileceği işler (ör. *6 ürün rafa konacak*),
> transfer önerileri ve son hareketler. Gösterge kutuları ve grafikler mühendis / yöneticide görünür.
> **Uyarı bantları** (küçük depo düşük, ana depo kritik) yalnız bu sayfada ve işi o olana çıkar: küçük depo
> işlem yapanlara, satın alma uyarısı mühendis ve yöneticiye.

- **Üst düğmeler:** en sık işlemlere tek tıkla gidin: *Mal geldi, Rafa koy, Adres transferi, Alana ver, Sayım*.
- **Gösterge kartları:** kalem sayısı, toplam adet, kritik stok, küçük depo uyarısı, alandaki parça,
  bugünkü işlem sayısı, son 30 günün kullanımı.
- **Yapılacaklar:** bekleyen işler. Kartın üzerine tıklayınca ilgili ekran o işle açılır. Örneğin:
  - *8 ürün adreslenmeyi bekliyor* → Rafa koy
  - *2 sayım onay bekliyor* → Sayım → Onay
  - *4 partinin son kullanma tarihi yaklaştı / geçti* → Son kullanma raporu
  - *15 parçanın değişimi gecikti* → Değişim sıklığı raporu
  - *5 raf sayılmayı bekliyor* → Sayım → Say
  - *3 ekipmanın kalibrasyonu yaklaştı / geçti* → Ekipman → Kalibrasyon
- **Üst sıradaki kartlar (yapılacak işler):** kritik stok uyarıları, transfer önerileri (**adet çek** ile küçük
  depoya transfer başlar), son hareketler.
- **Alt sıradaki kartlar (analiz):** giriş / çıkış trendi, kategori dağılımı, en çok kullanılan parçalar,
  raf doluluk haritası, atıl stok.

> **İpucu:** *Yapılacaklar* listesi boşsa depo güncel demektir. Gün sonunda adreslenmeyi bekleyen paket
> kalmamasına dikkat edin.

---

## 7. Mal geldi — mal kabul

![Mal kabul ve adresleme akışı](flow/02_receive.svg)

![Mal kabul](guide/tr/04_goods_receipt.png)

**İşlemler → 1 · Mal geldi.** Tedarikçiden yeni ürün geldiğinde kullanılır. **Her kayıt bir partidir:**
kaydedince parti kodu verilir ve etiketi basılır.

1. **Ürünü seçin:** stok kodu, üretici kodu veya adı yazın ya da tedarikçi barkodunu okutun.
2. **Miktar:** gelen toplam miktarı girin. Bir kayıt tek parti kodu ve tek etiket alır.
3. **Raf (tanımlı adres):** ürünün rafı varsa burada görünür (değişmez). **Rafı yoksa** uygulama boş bir raf önerir
   (aynı kategorideki ürünlerin yanından); başka bir raf seçebilir ya da yeni raf yazabilirsiniz (ör. `ANA:E1-1`).
   **Rafı olmayan ürün raf seçilmeden kabul edilmez.** Mal geldi rafa koymaz, yalnız rafı tanımlar; paket
   Rafa koy adımında bu rafa konur (başka raf seçilemez).
4. **Son kullanma (SKT):** kutuda son kullanma tarihi varsa girin; yoksa boş bırakın. Tarih partiye yazılır ve son
   kullanma raporunda görünür.
5. **İşlemi kaydet.** Ürün ana depo **giriş alanına** girer. Sağdaki **Etiketle** panelinden etiketi basıp
   ürüne yapıştırın. *Yeni parti oluşunca kendiliğinden yazdır* işaretliyse yazdırma kendiliğinden başlar.

> - Sistemde olmayan ürün geldiyse **Yeni ürün** ile hemen tanımlayabilirsiniz (mühendis / yönetici).
> - Son 30 dakikada aynı ürün aynı miktarla kabul edildiyse uygulama uyarır (aynı teslimat iki kez girilmesin).
>   Gerçekten ikinci bir teslimatsa düğmeye ikinci kez basın.
> - Farklı ürünler birlikte geldiyse her ürünü ayrı kabul edin; her biri kendi etiketini alır.

---

## 8. Rafa koy — adresleme

![Rafa koy](guide/tr/05_putaway.png)

**İşlemler → 2 · Rafa koy.** Giriş alanındaki paketi rafa koyarken kullanılır. **Parti kodu olmadan
adresleme yapılmaz** ve paket bölünmez: miktar her zaman partinin tamamıdır.

1. **Parti:** paketin parti etiketini okutun ya da sağdaki **Adresleme bekleyenler** listesinden paketi seçin
   (her satır bir pakettir). Ürün ve miktar kendiliğinden gelir.
   - *Tanımlı raf* sütunu ürünün konabileceği rafı gösterir.
   - Ürünün rafı **Mal geldi**'de tanımlanır; Rafa koy adımında raf serbestçe seçilmez. Tanımlı rafı olmayan eski stok
     yalnız mühendis / yönetici tarafından adreslenebilir (ya da önce *Ürünler → ürün kartı → Tanımlı adresler*).
2. **Hangi rafa:** rafı listeden seçin veya raf etiketini okutun. Listede yalnız bu ürüne uygun raflar çıkar; ürünün
   tek tanımlı rafı varsa kendiliğinden seçilir.
3. **İşlemi kaydet.** Paketin tamamı girişten düşer, rafa aynı parti koduyla girer.

> - **Partisiz satırlar** (kırmızı *"partisiz — önce kod verin"*): eski usulle kabul edilmiş stoktur ve bu hâliyle
>   adreslenemez. Satıra tıklayıp **Parti kodu ver** deyin (miktarı sorar), etiketi basıp pakete
>   yapıştırın, sonra rafı seçin. Birden çok partisiz kalem varsa **Partisizlerin hepsine kod ver** hepsine tek
>   seferde kod verir (her kalem tek parti sayılır).
> - Ürünün tanımlı rafından başka bir rafa koymaya çalışırsanız uygulama durdurur ve tanımlı rafı söyler. Tanımlı
>   raf, mühendis tarafından *Ürünler → ürün kartı → Tanımlı adresler* bölümünden değiştirilebilir.
> - Rafa konmuş bir parti yeniden adreslenemez; yeri değişecekse [Adres transferi](#10-taşıma-küçük-depoya-gönder-ve-adres-transferi) kullanılır.

---

## 9. Etiketler

![Etiketler](guide/tr/08_labels.png)

1. **1 · Ne basılacak?** bölümünden etiket türünü seçin: *ürün etiketi*, *stoktaki partiler* veya *adres
   etiketleri*. Birden fazla satırı seçebilirsiniz (Ctrl / Shift veya **Tümünü seç**).
2. **2 · Etiket ve şablon** bölümünden şablonu seçin. **Tasarla…** ile ölçü, yerleşim ve QR boyutunu ayarlayın.
3. **QR ile birlikte** ne basılacağını kutulardan seçin. Seçim her etiket türü için ayrıdır ve şablonla birlikte
   kaydedilir. **Ek yazı** o türdeki bütün etiketlere basılır; **Varsayılan** ilk hâline döndürür.
4. **Yazdır** veya **PDF kaydet.**
5. Yırtılan / kaybolan etiketi yeniden basmak için **Son baskılar** düğmesini kullanın.

| Etiket | QR ile birlikte (varsayılan) |
|---|---|
| **Ürün** | Kart düzeni: stok kodu, ürün adı, marka ve model, miktar ve stok kodunun barkodu (şablona göre) |
| **Adres** | Adres |
| **Ekipman** | Ekipman kodu, adı, sonraki kalibrasyon ve barkod |
| **Parti** | Stok kodu, ürün adı, marka ve model, parti, miktar, SKT ve parti kodunun barkodu |

QR her etikette vardır; bütün işlemler QR okutularak yapılabilir. Ürün ve parti QR'ının içeriği:
`STOK KODU & ÜRETİCİ KODU & PARTİ & ADET`.

> **Dikkat:** parti etiketinden *Parti*yi kaldırırsanız QR okunmadığında parti kodu elle yazılamaz.

> **İpucu:** Raf etiketlerini ilk kurulumda bir kez basıp raflara yapıştırın. Rafa koy adımında ve sayımda rafı
> okutmak, listeden seçmekten hem hızlı hem hatasızdır.

---

## 10. Taşıma: Küçük depoya gönder ve Adres transferi

### Küçük depoya gönder (tek ürün)

**İşlemler → 3 · Küçük depoya gönder.** Akışın üçüncü adımıdır: ürünü ana depodan küçük depoya
gönderir. **Alana yalnızca küçük depodan verilir**; bu yüzden makineye gidecek parça önce buradan geçer. Aynı ekran
küçük depodan ana depoya geri almak veya rafını değiştirmek için de kullanılır. İşlem tek adımda tamamlanır. Gösterge panelindeki **Transfer önerileri**
kartı bu ekranı doğru miktarla açar.

1. Parti etiketini okutun veya ürünü seçin; kaynak adres ve parti gelir.
2. Hedef adresi seçin. Listede yalnız ürünün konabileceği raflar vardır; kaynak adres listede çıkmaz.
3. Miktarı girip kaydedin. Paketin yalnız bir kısmı taşınırsa ayrılan kısım alt parti olur; yeni etiketini basın.

> **Öneriler ve raf:** Küçük depo hedefinin altındaki ürünler formun altında listelenir; **çek** düğmesi formu
> doldurur (ürün, ana depo rafı, miktar). Hedef raf kendiliğinden seçilir: ürünün küçük depoda tanımlı rafı varsa o,
> yoksa önerilen **boş** raf (başka ürünün rafı listede çıkmaz). İlk transfer bu rafı ürünün tanımlı adresi yapar.

### Adres transferi (rafın birden çok kalemi)

![Adres transferi](guide/tr/09_address_transfer.png)

**İşlemler → Adres transferi** sekmesi. Bir rafı boşaltırken veya yeniden düzenlerken kullanılır.

1. **1 · Kaynak adres ve taşınacaklar:** kaynak rafı seçin veya okutun. Raftaki partiler listelenir. Taşınacakları
   işaretleyip miktarları girin.
2. **2 · Hedef adres:** yalnız seçili ürünlerin konabileceği raflar listelenir. Kaynak raf hedef olarak çıkmaz.
3. **Taşı.**

---

## 11. Kullanım: parçayı makineye vermek

![Kullanım akışı](flow/03_usage.svg)

![Kullanıldı](guide/tr/06_issue.png)

**Parçanın yolu:**

```
Ana depo ──Gönder──► Küçük depo ──Alana ver──► Ekipman alanı ──Kullanıldı──► stoktan düşer
                       │                           └──Geri getir──► küçük deponun giriş alanı → Rafa koy ile rafa
                       └──────────Kullanıldı (doğrudan)──────────────► stoktan düşer
```

Alana yalnızca **küçük depodan** verilir. Parça ana depodaysa önce **3 · Küçük depoya gönder** ile
gönderin. Ana depodan doğrudan **Kullanıldı** yapılabilir (ör. hemen takılıp bitecek parça).

**Örnek:** Pres 2 makinesinde kayış değişecek. Teknisyen 2 kayış alır (**Alana ver**, 2 adet). Biri
takılır (**Kullanıldı**, 1 adet, makine *Pres 2*, ne için *Periyodik bakım*). Kullanılmayan diğeri geri gelir
(**Kullanılmayanı geri getir**, 1 adet). Raporda Pres 2'ye 1 kayış yazılır; alanda bir şey kalmaz.

**İşlemler → 4 · Makine** adımında üç işlem vardır, sırasıyla:

| İşlem | Ne zaman | Sağdaki liste |
|---|---|---|
| **1 · Alana ver** | Parça makineye / hatta verilirken (henüz tüketilmedi); yalnızca küçük depodan | Küçük depoda stoğu olan ürünler (Ana sütunu bilgi içindir) |
| **2 · Kullanıldı** | Parça kullanıldığında: miktar stoktan düşer. Alandakiler listenin başındadır; raftan doğrudan da tüketilebilir | Alanda olanlar |
| **3 · Kullanılmayanı geri getir** | Kullanılmayan parça depoya geri getirildiğinde (seçilen deponun giriş alanına) | Alanda olanlar |

Kısmi işlem yapılabilir; kalan alanda kalır. Her kayıttan sonra sağdaki liste ve açılır listelerdeki miktarlar
hemen güncellenir.

> **Hangisini kullanmalıyım?** Parça hemen takılıp bitecekse doğrudan **Kullanıldı** yeterlidir. Parça bakım
> ekibine götürülüp iş sonunda artanı geri gelecekse önce **Alana ver**, iş bitince **Kullanıldı** ve
> **Kullanılmayanı geri getir** kullanın. Böylece alandaki parça da her an görünür.

### Alana ver

![Alana ver](guide/tr/07_issue_area.png)

Ürünü seçin veya parti / ürün etiketini okutun. Nereden ve hangi alana verildiğini kontrol edin, miktarı girip
kaydedin. Makine, teslim alan veya iş emri sorulmaz; **teslim alan olarak işlemi yapan kullanıcının adı**
kaydedilir.

### Kullanıldı

1. Ürünü seçin veya parti / ürün etiketini okutun. Sağdaki **Ürün bilgisi** kartında stok, partiler, tanımlı raf,
   kurallar ve **kullanıldığı makineler** görünür.
2. **Nereden:** önce alandaki stok gelir; alanda yoksa raftan. **Parti:** varsayılan olarak en eski parti önce gelir.
3. **Tüketilen miktar.**
4. **Makine · ne için:** *makine / hat zorunludur* ve açılır listeden seçilir (yazarak aranır); kullanım raporları
   bu bilgiyle hazırlanır. *Ne için* isteğe bağlıdır ve sabit listeden seçilir: Arıza, Periyodik bakım, Planlı
   değişim, Revizyon / iyileştirme, Kurulum / montaj, Diğer.
5. **İşlemi kaydet.** Teslim alan olarak sizin adınız yazılır. Kaydın ardından çıkan **Geri al** ile işlemi hemen
   iptal edebilirsiniz.

### Kullanılmayanı geri getir

Alandaki parçayı seçin. Dönüş deposunu (geldiği depo kendiliğinden seçilir) ve miktarı girip kaydedin. Makine /
ne için sorulmaz. İade edilen parça deponun giriş alanına döner; oradan parti etiketiyle yeniden adreslenir.

**Her kullanımda ne kaydedilir, nerede görünür?**

| Kaydedilen | Nerede görünür |
|---|---|
| Parça, miktar, parti, hangi raftan | *Hareketler*, *Kullanım geçmişi* raporu |
| Makine / hat, ne için | *Makineye göre kullanım*, *Değişim sıklığı* raporları; *Makineler* sayfasında makineye uyan parçalar |
| Kim aldı, ne zaman | *Hareketler*, *Kullanıcı işlem raporu* |
| Alanda bekleyen | *Stok durumu* (Alanda sütunu), gösterge panelindeki **Alanda** kartı |

> - Parça bir iş için **rezerve edilmişse** uygulama uyarır. Yine de vermek için düğmeye ikinci kez basın.
> - Giriş alanındaki (adreslenmemiş) stok kullanıma verilemez; önce adresleyin.
> - Makine listede yoksa mühendis *Tanımlar → Makineler*'den ekler.
> - Alanda uzun süre bekleyen parça unutulmuş bir iştir: her vardiya sonunda alanı kontrol edin, artanı iade edin.

---

## 12. Rezervasyonlar

![Rezervasyonlar](guide/tr/10_reservations.png)

Planlı bakım için gereken parçayı önceden ayırmak için kullanılır. **Rezervasyon stoğu hareket ettirmez**; parça
rafta kalır, yalnız "ayrıldı" olarak işaretlenir. Rezervasyonları mühendis ve yönetici açar.

1. **Hangi iş:** iş emri numarası (zorunlu), makine ve gerekli tarih.
2. **Hangi parça:** ürün, miktar ve not. Altta *kullanılabilir / ayrılmış* miktar görünür. Kullanılabilir olandan
   fazlası ayrılamaz.
3. **Ayır.**

Parça o iş emriyle kullanıldığında rezervasyon kendiliğinden kapanır. Parça başka yoldan kullanıldıysa
**Kullanıldı**, iş iptal olduysa **Ayırmayı kaldır** düğmesine basın.

---

## 13. Sayım

![Sayım akışı](flow/05_count.svg)

Sayım üç adımdır: **Sayım aç → Say → Onay.** Açılmamış raf sayılamaz.

### 1 · Sayım aç (mühendis / yönetici)

![Sayım aç](guide/tr/12_count_plan.png)

1. Listede stoklu raflar görünür; hiç sayılmamış ve en uzun süredir sayılmayan raflar üsttedir.
2. Sayılacak rafları seçin (Ctrl / Shift ile birden çok). İsterseniz bir not yazın (ör. *ay sonu sayımı*).
3. **Seçili rafları sayıma aç.** Raflar operatörün **Say** listesine düşer.

### 2 · Say (operatör)

![Sayım](guide/tr/11_count.png)

1. Soldaki **Sayılacak raflar** listesinden rafı seçin veya raf etiketini okutun.
2. Rafta ne görüyorsanız yazın. **Sistem miktarı gösterilmez** (kör sayım). Ürün / parti etiketi okutmak o satıra
   1 kutu ekler.
3. Her satır sayılmalıdır; **"— sayılmadı"** yazan satır gönderilemez. Rafta yoksa **0** yazın.
4. Rafta olup listede olmayan ürün için **Bulunan ürünü ekle** (yalnız bu rafa tanımlı ürünler).
5. **Sayımı gönder.** Stok değişmez. Fark yoksa sayım kendiliğinden kapanır.

> **İyi sayım için:** Sayarken o raftan parça alınmamasını ve rafa parça konmamasını sağlayın. Açık paketleri
> tek tek sayın; kutu üzerindeki yazıya güvenmeyin.

### 3 · Onay (mühendis / yönetici)

![Onay](guide/tr/13_count_approval.png)

- Soldan sayımı seçin; sağda sistem / sayılan / fark görünür.
- **Onayla ve stoğa işle** veya **Yeniden saydır** (stok değişmez, raf tekrar sayıma açılır).
- **İki kişi kuralı:** sayımı yapan kişi kendi sayımını onaylayamaz.
- Sayımdan sonra o rafta stok hareket ettiyse o satır **işlenmez** ve raf kendiliğinden yeniden sayıma açılır.
  Böylece eski bir sayım güncel stoğu bozamaz.
- Gerek kalmayan açık sayımları alttaki **Sayılmayı bekleyenler** listesinden iptal edebilirsiniz.

---

## 14. Saha terminali

![Saha terminali](guide/tr/14_terminal.png)

Makine / hat başındaki el terminali veya tablet için sade ekran: yalnız parçanın kullanımı. Üstteki üç kutucuktan
modu seçin; adım çubuğu nerede olduğunuzu gösterir. Düğmeler parmakla dokunmaya uygun büyüklüktedir.
**Tam ekran: F11.** (Mal kabul, adresleme, taşıma ve sayım masaüstündeki İşlemler / Sayım sayfalarındadır.)

| Mod | Kullanım |
|---|---|
| **Alana ver** | Parti / ürün etiketini okut → miktar (− / +) → KAYDET. Parça küçük depodan alana geçer, henüz tüketilmiş sayılmaz. Teslim alan olarak sizin adınız yazılır. |
| **Kullanıldı** | Kullanılan parçanın etiketini okut (veya *Alanda olanlar* listesinden dokun) → makine (ve isterseniz ne için) → miktar → KAYDET. Önce alandaki stoktan düşer; alanda yoksa raftan. |
| **İade** | Alanda artan parçanın etiketini okut → dönüş deposu (geldiği depo kendiliğinden seçilir) → miktar → KAYDET. Parça o deponun giriş alanına döner. |

Kayıttan sonra çıkan bildirimdeki **Geri al** ile işlem hemen iptal edilir.

### Web arayüzü (telefon / tablet / başka PC)

Uygulama, aynı ağdaki cihazlara **tarayıcıdan** açılan bir arayüz sunar; cihaza bir şey kurulmaz. Ekran telefona
göre düzenlenir, PC tarayıcısında da çalışır; telefonun açık / koyu temasını izler.

**Kurulum (yönetici, bir kez):**

1. **Ayarlar → Web sunucusu:** **Başlat**'a basın (açık kalır, uygulama her açılışta yeniden başlatır). İlk
   açılışta Windows güvenlik duvarı izin isterse **Özel ağlar** için izin verin.
2. **Kullanıcılar → Düzenle:** web'den girecek kişilere **Web arayüzüne girebilir** işaretini koyun. Web'de herkes
   kendi kullanıcı adı, parolası ve **aynı yetkileriyle** çalışır; izin kaldırılınca oturum hemen kapanır.
3. Telefonda ayarlardaki adresi açın veya **QR'ı okutun** (ör. `https://192.168.1.44:8443`). İlk bağlantıda tarayıcı
   *bağlantı gizli değil* der: bu bilgisayarın kendi sertifikasıdır, **Gelişmiş → Devam et** ile geçin (parmak izi
   ayarlarda yazar).

**Web'deki arayüz masaüstünün aynısıdır:** soldaki menü aynı gruplar, sayfa adları ve sırayla gelir (telefonda ☰
ile açılır); yalnız kullanıcının yetkisi olan sayfalar görünür. **Ayarlar** web'de sade hâliyle
vardır (görünüm, firma adı, eşikler, yedek, **Web sunucusu**); diğer bütün sayfalar web'de de vardır:

| Menü | Web'de |
|---|---|
| **Genel** | Gösterge paneli (kartlar, giriş / çıkış grafiği, kritik ürünler, transfer önerisi, son hareketler); Stok durumu (arama, depo süzgeci, Excel'e aktar). |
| **Depo işlemleri** | İşlemler: *1 · Mal geldi* (miktar, SKT, yeni ürüne raf tanımı, etiket PDF'i), *2 · Rafa koy* (bekleyen paketler, partisize parti kodu), *3 · Küçük depoya gönder*, *4 · Makine → Alana ver, Kullanıldı, Kullanılmayanı geri getir*. *Adres transferi* sekmesi. Etiketler (partiler / ürünler / adresler, şablon, kopya → PDF, son baskılar). Rezervasyonlar (yeni, kullanıldı, iptal). Sayım (say, sayım aç, onay, geçmiş). Saha terminali. |
| **Kayıtlar** | Hareketler (neden seçerek **Geri al**, Excel). Raporlar (11 rapor, Excel indir). Ekipman (liste, ayrıntı, fotoğraflar). Denetim kaydı. |
| **Tanımlar** | Ürünler (yeni / düzenle: kategori alanları, tanımlı adresler, min / hedef, barkod, muadil, raf ömrü, **fotoğraf yükleme**, pasife alma; Kategoriler; Excel'den aktar / Excel'e aktar). Stok kuralları (düzenle, kullanıma göre öneri). Adresler (ekle, toplu oluştur). Makineler (yeni / düzenle, uyan parçalar). Listeler. |
| **Sistem** | Kullanıcılar (yeni, düzenle, web izni, parola sıfırla, kilit aç, sil, son etkinlik, rol yetkileri, denetim kaydı). Ayarlar (görünüm, eşikler, yedek, **Web sunucusu**). |

Her sayfanın kendi adresi vardır; tarayıcının geri tuşu ve yer imleri çalışır. Tablolar başlığa tıklanarak sıralanır.
Yetki ve kurallar masaüstüyle aynıdır (sunucu her isteği yeniden denetler). Web'de fiyat / değer gösterilmez ve
düzenlenmez; ürün kaydedilirken mevcut fiyat olduğu gibi kalır. Kurallar masaüstüyle aynıdır: alana yalnızca küçük depodan verilir,
ürün yalnız tanımlı raflarına taşınır, her işlem kullanıcının adıyla deftere yazılır ve **Geri al** çalışır.

**Etiket okutma:** el okuyucu (klavye gibi çalışır) her tarayıcıda olur. **Kamera** ile okutma Android'de ve
iPhone'da (Safari) çalışır: okutma kutusunun yanındaki **Kamera**'ya basın, etiketi çerçeveye getirin; okunan kod
kutuda görünür ve işlenir. İlk seferde tarayıcı kamera izni ister — **İzin ver** deyin. Kamera yalnız güvenli
bağlantıda açılır: cihaza sertifika bir kez kurulmuş olmalı (aşağıda *Güvenli bağlantı*).

**Sunucu yönetimi ve erişim kaydı (yönetici):** **Ayarlar → Web sunucusu** (soldaki menüde ayrı bir sayfa değildir).

- **Durum kartları:** açık / kapalı ve çalışma süresi, açık oturum sayısı, bugünkü istek ve işlem sayısı, bugünkü
  hatalı / reddedilen girişler. **Başlat / Durdur**, **Yeniden başlat**, **Portu uygula**.
- **Bağlantı:** telefonda açılacak adresler, QR, sertifika parmak izi ve geçerlilik tarihi.
- **Açık oturumlar:** web'e giriş yapmış kişi, rol, IP adresi, cihaz (ör. *Android · Chrome*), giriş ve son etkinlik
  zamanı, istek sayısı. Şüpheli bir oturumu seçip **Oturumu kapat** (veya **Tümünü kapat**); cihaz yeniden giriş
  yapmak zorunda kalır. Kapatma denetim kaydına yazılır.
- **Erişim kaydı:** girişler (hatalı ve izni olmadığı için reddedilenler dahil), işlemler, sayımlar, geri almalar ve
  hatalar; zaman, kullanıcı, IP, cihaz, sonuç kodu (200 başarılı, 400 kural / veri hatası, 401–403 yetki, 500 sunucu
  hatası), süre ve ayrıntı (ör. *4 adet GEN-0001: ANA:A1-1 → KUCUK:K1-1*). Süzgeçler: **Bugün / 7 / 30 / 90 gün**,
  **Tümü / Önemli / Girişler / Hatalar**, kullanıcı ve arama; **Excel'e aktar**. Kayıtlar 90 gün saklanır.

> Web arayüzü, ayarı açık olan bilgisayarda uygulama çalıştığı sürece açıktır. Pencere kapalıyken de sürmesi için
> **Arka planda çalışma** açık olmalı. Yalnız fabrika ağı içindir; dışarıdan erişim için VPN kullanın.

#### Güvenli bağlantı (sertifika)

Tarayıcı ilk açılışta *"Bağlantınız gizli değil"* diyorsa cihaza uygulamanın yerel sertifikasını **bir kez** kurun.
Giriş ekranındaki *"Bu cihaza sertifikayı kurun"* bağlantısı (ya da `https://<adres>/ca`) adımları gösterir:

- **iPhone / iPad:** Safari ile *Profili indir* → Ayarlar → *Profil indirildi* → Yükle → Ayarlar → Genel →
  Hakkında → **Sertifika Güven Ayarları** → anahtarı açın.
- **Android:** *Sertifikayı indir* → Ayarlar → Güvenlik → Şifreleme ve kimlik bilgileri → Sertifika yükle →
  CA sertifikası.
- **Sunucu bilgisayarı:** **Ayarlar → Web sunucusu**'nda **Bu bilgisayara güven**.

Sertifika yalnız bu ağdaki adreslerde geçerlidir; IP değişse de yeniden kurmak gerekmez.

---

## 15. Yanlış işlemi geri almak

![Yanlış işlemi düzeltmek](flow/06_undo.svg)

Hiçbir kayıt silinmez. Yanlış işlem **ters kayıtla** geri alınır; hem asıl kayıt hem geri alma hareket defterinde
kalır.

**İki yol vardır:**

1. **Hemen:** kayıttan sonra ekranın altında çıkan bildirimdeki **Geri al** düğmesi.
2. **Sonradan:** *Hareketler* sayfasında kaydı seçip **Seçili işlemi iptal et / geri al**.

Hemen geri almada neden sorulmaz; kayda *"Hemen geri alındı (yanlış giriş)"* yazılır. Hareketler'den geri alırken
**geri alma nedeni** listeden seçilir: *Yanlış ürün, Yanlış miktar, Yanlış adres / raf, Yanlış parti, Mükerrer kayıt,
İşlem yapılmadı (vazgeçildi), Diğer.* Nedenler *Raporlar → Geri alma nedenleri*'nde toplanır.

| Geri alınan işlem | Ne olur |
|---|---|
| Mal geldi | Kabul iptal edilir; ürün giriş alanından düşer. |
| Rafa koy | Paket raftan giriş alanına geri alınır. |
| Küçük depoya gönder / Adres transferi | Parça kaynak adrese döner. |
| Alana ver | Parça alandan geldiği adrese döner. |
| Kullanıldı / Kullanılmayanı geri getir | Kullanılan veya iade edilen miktar yeniden alanda (veya geldiği rafta) görünür. |
| Sayım düzeltmesi | Adresteki miktar önceki hâline döner. |

> - **Operatör** yalnız kendi bugünkü işlemini geri alabilir; **mühendis / yönetici** her işlemi geri alabilir.
> - Sonradan hareket görmüş stok geri alınamaz (ör. adreslenmiş paketin mal kabulü). Önce sonraki işlemi geri
>   alın, sonra öncekini.

---

## 16. Kayıtlar: Stok, Hareketler, Raporlar, Denetim

### Stok durumu

![Stok durumu](guide/tr/02_stock.png)

Adres ve parti bazında anlık stok. Depoya göre süzün, ürün / adres / parti arayın, **Excel'e aktar**.

### Hareketler

![Hareketler](guide/tr/15_movements.png)

Tüm işlemlerin listesi. İşlem türüne, kullanıcıya ve tarihe göre süzülebilir. Yanlış işlem buradan geri alınır
(bkz. [Yanlış işlemi geri almak](#15-yanlış-işlemi-geri-almak)).

### Raporlar

![Raporlar](guide/tr/16_reports.png)

**Nasıl kullanılır:**

1. Soldaki listeden **raporu** seçin.
2. Üstte **dönemi** seçin (Bu ay, Geçen ay, Son 30 / 90 gün, Bu yıl ya da başlangıç–bitiş tarihi); gerekirse
   **depo** ve **kategori** süzgecini ayarlayın. Kullanım raporlarında ayrıca **Hat**, **Makine** ve **Parça**
   süzgeçleri çıkar (hat seçilince makine listesi o hatla sınırlanır; **✕** süzgeçleri temizler).
3. Tablo hemen güncellenir. Sütun başlığına tıklayınca sıralanır.
4. **Dışa aktar:** Excel, *Excel paketi* (bütün raporlar aynı dönem için tek dosyada, ayrı sayfalarda), CSV veya
   PDF. **Yazdır** doğrudan yazıcıya gönderir.

**Hangi soru için hangi rapor?**

| Sorunuz | Rapor |
|---|---|
| **Kullanım** | |
| Bu ay hangi parçadan ne kadar kullandık, stok kaç gün yeter? | Kullanım özeti |
| Hangi makine hangi parçayı ne kadar ve ne için yedi? | Makineye göre kullanım |
| Belirli bir parça tek tek kime / hangi makineye verildi? | Kullanım geçmişi |
| Hangi parça kaç günde bir değişiyor, sıradaki ne zaman? (**GECİKTİ / YAKLAŞIYOR**) | Değişim sıklığı |
| Hangi makine en çok parça kullanıyor; arıza mı, bakım mı? Hatlar arasında fark var mı? | Makine kullanım analizi |
| Tüketim artıyor mu? Bir parçanın / makinenin haftalık seyri nasıl? | Kullanım trendi |
| **Satın alma ve stok** | |
| Ne sipariş edilmeli, ne kadar? Siparişte olan var mı? | Eksik / sipariş listesi |
| Hangi paketler ne zamandır rafta bekliyor? | Yaşlanan stok |
| Süresi geçen / yaklaşan parti var mı? (**GEÇTİ / YAKLAŞTI**) | Son kullanma |
| **Kontrol** | |
| Sayımda hangi rafta ne fark çıktı, kim onayladı? | Sayım farkları |
| Hangi işlemler neden geri alındı? | Geri alma nedenleri |

> **İpucu:** Ayda bir *Değişim sıklığı* ve *Eksik / sipariş listesi* raporlarına bakmak, arızadan önce
> parçayı hazır etmenin en kolay yoludur. *Kullanım* raporları ancak tüketimde **makine** doğru seçildiyse anlamlıdır.

Haftalık Excel raporu e-postayla da gönderilebilir (*Ayarlar → Bildirim ve arka plan*).

### Denetim kaydı

![Denetim kaydı](guide/tr/17_audit.png)

Yönetici için **Kullanıcılar → Denetim kaydı** sekmesi; mühendis *Kayıtlar → Denetim kaydı*'nda görür. Kim, ne zaman, ne yaptı: giriş, kullanıcı değişikliği, sayım onayı / reddi, kural önerisi uygulama vb. Bu kayıt
silinemez ve değiştirilemez.

---

## 17. Eksik listesi (satın alma)

![Kritik stoktan satın almaya](flow/07_purchase.svg)

Uygulamada sipariş takibi yoktur; satın alma firmanızın kendi sürecindedir. Neyin alınması gerektiğini
**Raporlar → Eksik / sipariş listesi** gösterir: min seviyenin altındakiler, önerilen miktar ve tahmini bitiş.
Üstteki uyarı bandındaki **Eksik listesi** düğmesi de bu raporu açar. Listeyi Excel'e aktarıp satın almaya
iletin. Mal geldiğinde doğrudan **1 · Mal geldi** kullanılır.

---

## 18. Tanımlar: Ürünler, Stok kuralları, Adresler, Makineler, Listeler

Menüde en sık kullanılan *Ürünler* en üsttedir. İlk kurulumda ise önce adresleri, sonra ürünleri, stok kurallarını ve makineleri tanımlayın ([Bölüm 21](#21-ilk-kurulum-yönetici)).

### Adresler

![Adresler](guide/tr/18_locations.png)

- **Toplu adres üret:** depo (*Ana depo* / *Küçük depo*), raf harfleri (ör. `A,B,C`), bölme sayısı ve kat sayısını
  girin. Önizlemeyi kontrol edip **Adresleri üret** düğmesine basın.
- **Tek adres ekle:** depoyu seçin, raf kodunu yazın (ör. `E1-1`), **Ekle**.
- Üstteki **Tümü / Ana depo / Küçük depo / Ekipman alanı** düğmeleri listeyi süzer; seçilen depo formlarda da seçili gelir.
- **Düzenle / sil…** (rafa çift tıklamak da açar):
  - **Kodu değiştir:** stok, tanımlı ürünler ve geçmiş rafta kalır. Raf etiketini yeniden basın.
  - **Bu rafa tanımlı ürünler:** ürün ekleyin veya kaldırın. Stoğu bu rafta olan ürün kaldırılamaz.
  - **Adresi sil:** raf boş olmalı, üründe tanımlı olmamalı ve açık sayımı bulunmamalıdır. Daha önce kullanılmış raf
    silinmez, **kullanımdan kaldırılır**: listelerden kalkar, geçmişi korunur. Aynı kodla eklerseniz yeniden açılır.
- Adım adım anlatım: [Adım adım](#adım-adım-adres-kategori-ürün-makine).
- Soldaki listede her adresin ürün çeşidi ve adedi görünür.

### Ürünler

![Ürünler](guide/tr/19_products.png)

- **Ürün bilgisi (çift tıklama veya düğme):** ürünün ayrı bilgi sayfası. Üstte ad, teknik bilgiler ve fotoğraf;
  altında ana depo, küçük depo, ekipman alanı ve toplam miktar. **Depodaki stok** sekmesi her adresi ve partiyi
  (SKT ile) akış sırasıyla gösterir; **Kurallar ve makineler** tanımlı rafları, min / hedefi ve kullanıldığı
  makineleri; **Son hareketler** son işlemleri. Değişiklik için **Düzenle**.
- **Yeni ürün:** yalnız **ürün adı** ve **kategori** zorunludur. Marka, model ve özelliklerden bilmediklerinizi boş
  bırakın. **Stok kodunu** kaydedince sistem verir (ör. `RLM-0009`); herkes bu kodla çalışır ve kod değişmez.
  - **Teknik özellikler:** kategorinin özellikleri kendiliğinden gelir. Listeden başka özellik ekleyebilir ya da
    **Kategoriye yeni özellik…** ile bütün kategoriye ekleyebilirsiniz.
  - **Benzer üründen doldur…** kategori, marka, birim ve özellikleri başka üründen alır. **Kaydet ve yeni** aynı
    marka, kategori ve birimle sıradaki ürünü açar.
  - **Diğer bilgiler** düğmesi raf, stok sınırı, fotoğraf, tedarikçi, barkod ve SKT alanlarını açar.
- **IFS kodu (isteğe bağlı):** herkese görünür. Yönetici dışında biri yazarsa ya da Excel'den gelirse kod
  **yönetici onayı** bekler; yönetici **Ürünler → IFS onayı**'ndan onaylar veya reddeder. IFS kodu olmayan ürünün
  hücresi talep listesinde sarı görünür. **Yalnız yönetici** Gösterge paneli'nin en üstünde eksik ve
  bekleyen kod sayısını, işlemlerde de **kritik uyarıyı** görür; işlem yine kaydedilebilir. Yönetici birden çok kodu birlikte onaylayabilir. Eski IFS kodlu etiketler okunmaya devam eder.
  - **Kritik uyarı:** onaylanmayan kod sipariş listesine girmez. Onay bekleyen kodlar ve sipariş gerektiği hâlde onaylı
    IFS kodu olmayan ürünler **Gösterge paneli**'nde kırmızı görünür. Onay bekleyen kodlar yöneticiye zilde de
    bildirilir. Talep listesinde onay bekleyen hücrede kırmızı zeminde **ONAY BEKLİYOR** yazar.
- **Tedarikçi barkodu ve raf ömrü:** bir ürüne birden çok barkod girilebilir; bir barkod tek bir ürüne aittir.
  Raf ömrü ay olarak girilir; yağ, gres ve yapıştırıcı gibi ürünler için son kullanma uyarısı verir.
- **Tanımlı adresler:** ürünün konabileceği raflar. Ürünün rafı değişecekse burası güncellenir.
- **Muadil parçalar ve fotoğraf:** aynı işi gören parçaları bağlayın; fotoğraf ürün bilgisi kartında görünür.
- **Excel'den aktar / Dışa aktar**, **Kategoriler**.
  - **Toplu düzeltme:** *Ayarlar → Veri ve yedek → Kayıtlı ürünleri indir* ürünleri aktarım şablonunda verir. Excel'de
    düzeltip **Excel'den ürün aktar** ile geri yükleyin. Ürünler **Stok kodu** ile bulunur: bu sütuna dokunmayın, yeni
    üründe boş bırakın. Ürün kodu, marka ve ad değiştirilebilir. Boş hücre bilgiyi silmez, stok değişmez. IFS kodları
    yalnız yöneticinin dosyasında bulunur.
  - **Yeni ürün:** yalnız ürün adı ve kategori zorunludur. Ürün kodu yoksa aynı ad, kategori ve markadaki modelsiz ürün
    güncellenir; bulunamazsa yeni ürün eklenir.
  - **Kontrol:** kaydetmeden önce satırdaki bütün hatalar ve güncellenecek her alanın eski ve yeni değeri görünür.
    Masaüstünde **Listeyi Excel'e kaydet** ile dosyayı bu listeye göre düzeltebilirsiniz.
  - **Resimler:** *Ürün görseli*, *Ürün etiketi* ve *Tedarikçi etiket görseli* sütunlarına eklenen resimler (hücrenin
    içinde veya üstünde) ürünün üç fotoğrafı olur. Kayıtlı fotoğraf değişmez, yalnız boş yerler dolar. Alınamayan
    resimler satır numarasıyla bildirilir.
  - **Resimler klasörü (masaüstü):** resimleri Excel'e eklemek yerine dosyanın yanındaki **Resimler** klasörüne ürün
    koduyla koyabilirsiniz: `KOD.jpg` (ürün), `KOD_etiket.jpg`, `KOD_tedarikci.jpg`. Koddaki `/ \ : * ? " < > |`
    işaretleri yerine `-` yazın. Adı farklıysa dosya adını resim sütununa yazın (ör. `foto12.jpg`). Boş şablon
    oluşturunca klasör de açılır. Birden çok ürüne uyan resim alınmaz; ürünü bulunamayan dosyalar listelenir.
  - **Dosya boyutu:** Dosya en çok 800 MB olabilir (web'de 20 MB).
  - **Dikkat:** uygulamanın yedeği fotoğrafları içermez; veri klasöründeki **foto** klasörünü de kopyalayın.
- **Pasife al:** hareketi olan ürün silinmez, pasife alınır. Neden listeden seçilir (*Tedarikçi değişti*,
  *Ürün değişti*…); *Diğer* seçilirse açıklama zorunludur.
- **Sarf malzeme türü:** sürekli tüketilen parçaları (kayış, bağlama plastiği, kimyasal…) işaretleyin; Ürünler'de
  *Yalnız sarf* süzgeci bunları gösterir.
- **Tanımlı adresler:** rafları işaretleyerek seçin; *Raf ara* kutusuna `a4` ya da `z12` yazınca liste süzülür.

### Stok kuralları

![Stok kuralları](guide/tr/20_stock_rules.png)

Her ürün için ana depo ve küçük depo **min / max** değerleri. Değerleri tabloda düzenleyip
**Değişiklikleri kaydet** düğmesine basın.

**Kullanıma göre öner…** son 6 ayın kullanımından, tedarik süresi ve emniyet stoğuyla min / max hesaplar.
İşaretlediğiniz önerileri **İşaretlileri uygula** ile kaydedin.

### Makineler

![Makineler](guide/tr/21_machines.png)

Kullanım kayıtlarında makine yalnız bu listeden seçilir. Böylece aynı makine farklı yazılıp raporlar bölünmez.
Sağda makineye uyan parçalar görünür. Bu liste elle eklenir ve bir parça makineye verildikçe kendiliğinden
öğrenilir. Ayrıca her parçanın depodaki miktarı, kullanımı, son değişimi ve ortalama değişim aralığı gösterilir.

- **Etiket bilgileri:** makine penceresinde plakadaki bilgiler satır satır girilir: özellik listeden seçilir
  (Gerilim, Frekans, Maks. güç…), ölçüler sayı olarak girilir. **Etiket fotoğrafı** eklenebilir; tıklayınca büyür.
- **Planlı değişim aralığı:** parçayı seçip *Değişim aralığı…* ile her kaç günde bir değişeceğini girin. Süre
  yaklaşınca ve geçince bildirim (zil) ve gösterge panelindeki işler uyarır.

### Listeler ve tanımlar

**Tanımlar → Listeler.** Formlarda seçilen her şey burada tanımlanır. Soldaki menü üç gruptan oluşur; grubun adı
listenin nerede kullanıldığını söyler. Bir bölümü seçince ne işe yaradığı üstte yazar:

| Grup | Bölüm | Ne için |
|---|---|---|
| **Ürün formunda seçilenler** | **Kategoriler ve teknik özellikler** | Ürün türleri ve her türün teknik özellikleri: satır satır özellik adı, tür (Metin / Sayı) ve birim; altta ürün formunun önizlemesi. |
| | **Markalar, Tedarikçiler, Sarf malzeme türleri** | Ürün formundaki listeler. Yeni ad eklerken benzer yazımlar kontrol edilir. |
| | **Teknik değer seçenekleri** | Metin türündeki özelliklerin seçilebilir değerleri (ör. Malzeme: NBR, Viton). |
| **Makine ve ekipmanda seçilenler** | **Makine etiketi (plaka) özellikleri** | Etiket özellik adları ve değer listeleri (ör. Frekans: 50 Hz). |
| | **Ekipman türü, kişi ve yer** | Ekipman türleri, kişiler (kullanıcılar + eklenen adlar) ve yerler. |
| **Kontrol ve düzeltme** | **Eksik ürün bilgileri** | Eksik / hatalı ürün bilgileri; ürüne çift tıklayıp formda tamamlayın. |
| | **Benzer yazımları birleştir** | Aynı şeyin farklı yazımlarını tek yazımda birleştirir; kullanan ürünler de güncellenir. |

> **İpucu:** listeye yeni ad eklemek için bölümü seçip **Yeni ekle**'ye basın; yazımı düzeltmek için satırı seçip
> **Düzelt** deyin — o adı kullanan bütün kayıtlar yeni yazımı gösterir. Kullanılmayan bir adı **Pasif yap** ile
> listeden kaldırırsınız; eski kayıtlarda kalır.

---

## 19. Ekipman

**Kayıtlar → Ekipman.** Depoda ve sahada kullanılan ekipmanın kaydı: ölçü aletleri, el aletleri, setler (alyan seti,
tornavida seti), falçata, transpalet, el terminali… **Kimde ne var, nerede ne var** tek bakışta görülür.
Yalnız bilgi amaçlıdır; **stoğu ve hareketleri etkilemez**.

![Ekipman](guide/tr/24_equipment.png)

| Görünüm | Ne gösterir |
|---|---|
| **Tümü** | Bütün ekipman; tür süzgeci ve arama (kod, ad, seri no, model). |
| **Kimde ne var** | Kişiye bağlı ekipman; bir kişi seçince yalnız onun üzerindekiler. |
| **Nerede ne var** | Yere göre: ana depo, küçük depo, bakım atölyesi, alet arabası, hat / makine. |
| **Kalibrasyon** | Kalibrasyonu olanlar, sonraki tarihe göre sıralı; geçen kırmızı, 30 gün içinde olan sarı. |

- **Her ekipman ayrı kayıttır:** etiket kodu (boş bırakılırsa `EKP-0001` gibi verilir), ad, tür, marka, model,
  seri no, adet, durum (Kullanımda / Arızalı / Bakımda / Hurda), alış / teslim tarihi ve en fazla 4 fotoğraf.
  Aynı şeyden birden fazla varsa (ör. 4 alyan seti) tek kayıtta adet yazılır.
- **Kimde:** uygulamanın kullanıcıları listede hazır gelir; uygulamaya girmeyen teknisyenin adı **+** ile eklenir.
  **Nerede:** hazır yerler, hatlar ve makineler; yeni yer **+** ile eklenir. Tür, kişi ve yer serbest yazılmaz,
  listeden seçilir (**Tanımlar → Listeler → Ekipman türü, kişi ve yer**).
- **Kalibrasyon:** *Kalibrasyonu var* işaretlenince yapıldığı tarih, sonraki tarih (**+6 ay / +1 yıl** düğmeleri) ve
  sertifika no girilir. Sonraki tarih 30 gün kala ve geçince **zil** uyarır; gösterge panelinde *ekipmanın
  kalibrasyonu yaklaştı / geçti* işi çıkar.
- **Etiket:** ekipmanı seçip **Etiket bas**'a basın: küçük bir etiket çıkar (QR + barkod: ekipman kodu; kod, ad ve
  varsa sonraki kalibrasyon tarihi). Etiket yazıcısı tanımlıysa onun etiket boyutunda, değilse A4'te küçük
  etiketler (3 × 8) basılır.
- **Bulmak:** ekipmanın etiketini arama kutusuna okutun; kayıt seçilir. Üstteki genel arama da ekipman kodunu ve
  adını bulur.
- **Geçmiş:** kimde / nerede / durum / tarih değişiklikleri kim, ne zaman yaptı diye sağda listelenir.
- **Yetki:** mühendis ve yönetici ekler / düzenler; diğerleri yalnız görür. Web'de (telefon) liste, ayrıntı ve
  fotoğraflar görülür; kayıtlar masaüstünde düzenlenir. Operatörün menüsünde varsayılan olarak yoktur; yönetici
  *Açık sayfalar*dan açabilir.

---

## 20. Sistem: Kullanıcılar ve Ayarlar

### Kullanıcılar

![Kullanıcılar](guide/tr/22_users.png)

- **Yeni kullanıcı:** kullanıcı adı, ad soyad, rol, geçici parola. Kullanıcı ilk girişte parolasını değiştirir.
- Seçili kullanıcı için: **Düzenle**, **Parola sıfırla**, **Kilidi aç** (çok sayıda hatalı girişten sonra),
  **Pasife al**, **Sil**.
- **Rol yetkileri** sekmesi, [Roller](#roller--kim-ne-yapabilir) tablosundaki yetkileri gösterir.

> Herkes kendi kullanıcısıyla çalışmalıdır. Ortak hesap kullanılırsa kimin ne yaptığı izlenemez ve operatörler
> birbirinin işlemini geri alabilir.

- **Açık sayfalar:** kullanıcı penceresinde, kullanıcının menüsünde hangi sayfaların olacağını işaretleyin.
  İşaretlenmeyen sayfa menüde çıkmaz ve açılamaz. Varsayılan: operatör *Gösterge paneli, Stok durumu, İşlemler,
  Sayım, Saha terminali*; diğer roller yetkili oldukları her sayfa; yönetici her şey. *Rol varsayılanına dön*
  seçimi sıfırlar.
- **Tek oturum:** bir kullanıcı aynı anda tek yerden girer (masaüstü ya da web). Başka yerden girerken *"Bu
  kullanıcı şu anda başka bir yerde açık"* uyarısı çıkar; *Diğer oturumu kapatıp buradan gir* seçilirse diğer taraf
  en geç bir dakikada kapanır. Aynı cihazdan yeniden giriş sorusuzdur. Yönetici sınırsızdır.

### Ayarlar

![Ayarlar](guide/tr/23_settings.png)

| Bölüm | İçerik |
|---|---|
| **Genel** | Hesabım (parola), görünüm: tema (açık, koyu, Office, VS), vurgu rengi ve **dil** (Türkçe / English, yeniden başlatınca uygulanır) |
| **Stok ve denetim** | **Para birimi** (maliyet: ₺ / $ / €; yalnız maliyet yetkisi olanlara görünür, tutarlar çevrilmez — fiyatları seçilen para biriminde girin); uyarı eşiği çarpanı; son kullanma uyarısı (gün); **oturum zaman aşımı** (bilgisayar kullanılmazsa oturum kendiliğinden kapanır, varsayılan 30 dk); **stok tutarlılığını kontrol et**, **olası hataları denetle** |
| **Veri ve yedek** | Excel'den **ürün** (stok değişmez) ve **makine** aktarımı; **toplu yükleme** (raflar, ürünler, resimler ve stok tek Excel'den, yalnız bir kez); ürün ve makine için **boş şablon**; **günlük otomatik yedek** (son 14 gün), elle yedek / geri yükleme; **yedek kopyası** (ağ klasörü veya USB — önerilir) |
| **Bildirim ve arka plan** | Pencere kapalıyken arka planda çalışma, Windows açılışında başlatma; günlük e-posta özeti ve haftalık Excel raporu |
| **Web sunucusu** | Telefon / tablet erişimi: başlat / durdur, port, adres ve QR, sertifika (*Bu bilgisayara güven*), açık oturumlar, erişim kaydı ([Bölüm 14](#14-saha-terminali)) |
| **Destek** | Sistem bilgisini kopyala, destek paketi oluştur, işlem günlüğünü aç |
| **Hakkında** | Sürüm; **Cihaz kilidi:** bu bilgisayarın durumu, **Kayıtlı** (koddaki ad), cihaz kodu, *Etkinleştirme kodu gir…*; **Güncelleme:** ağ klasöründeki yeni sürümü denetler, **Güncelle** düğmesi önce yedek alır, kurulum dosyasının imzasını denetler ve kurulumu başlatır (imzasız ya da değiştirilmiş dosya çalıştırılmaz); **Lisans ve sözleşmeler** (MIT lisansı, kullanım bilgileri ve KVKK metni) |

> **Yedek kopyası mutlaka ayarlanmalı.** Resimler de kopyalanır; son 30 yedek ve son 12 ayın birer yedeği saklanır.
> Geri yüklerken resimleri kopyadaki `foto` klasöründen veri klasöründeki `foto` klasörüne kopyalayın. Ayarlanmazsa yedekler yalnız bu bilgisayarda durur; disk bozulursa veri
> kaybolur. Uygulama bu konuda bildirimle uyarır.
>
> **Veri güvenliği:** Her hareket bir öncekine bağlı bir mühürle kaydedilir. Veritabanı uygulama dışından
> değiştirilirse *Stok tutarlılığını kontrol et* ve saatlik arka plan denetimi bunu bildirir.
>
> **Bilgisayar değişince:** yeni bilgisayar kendi cihaz koduyla yeniden etkinleştirilir. Verileri taşımak için
> eski bilgisayarda yedek alıp yenisinde *Veri ve yedek → Geri yükle* kullanın.

---

## 21. İlk kurulum (yönetici)

Uygulamayı yeni kurduysanız şu sırayı izleyin; her adım bir sonrakinin ön koşuludur.

| # | Adım | Nerede |
|---|---|---|
| 1 | Bilgisayarı etkinleştirin, yönetici hesabını oluşturun | İlk açılış |
| 2 | **Yedek kopyası** klasörünü (ağ / USB) ayarlayın | Ayarlar → Veri ve yedek |
| 3 | Raf adreslerini üretin, raf etiketlerini basıp yapıştırın | Adresler → Toplu adres üret; Etiketler → adres etiketleri |
| 4 | Kategorileri ve ürünleri tanımlayın (veya Excel'den aktarın) | Ürünler |
| 5 | Makineleri ve hatları girin | Makineler |
| 6 | Min / max kurallarını girin (kullanım geçmişi oluşunca *Kullanıma göre öner*) | Stok kuralları |
| 7 | Kullanıcıları ekleyin; herkese kendi rolünü verin | Kullanıcılar |
| 8 | Mevcut stoğu sayıp **toplu yükleme** ile sisteme alın (3, 4, 5 ve 6. adımlardaki raf, ürün, makine ve min / hedef bilgileri de aynı Excel'e yazılabilir). Önce hiç stok işlemi yapmayın | Ayarlar → Veri ve yedek → Toplu yükleme |
| 9 | İsterseniz e-posta özeti ve güncelleme klasörünü ayarlayın | Ayarlar → Bildirim, Hakkında |

### Toplu yükleme (kurulumdan sonra bir kez)

**Ayarlar → Veri ve yedek → Toplu yükleme.** Raflar, ürünler, resimler, başlangıç stoğu, min / hedef miktarlar ve
makineler tek Excel'den yüklenir. Yalnız yönetici, hiç stok hareketi yokken yapabilir. **Stok yalnız bir kez yüklenir.**
Hiç miktar yazılmamış dosya yalnız rafları ve bilgileri kaydeder; toplu yükleme **açık kalır**.

1. **Yükleme Excel'ini indir**'e basın. Uygulamada kayıtlı ürünler varsa dosya onlarla dolu gelir.
2. Dosyayı doldurun:

| Sayfa | Ne yazılır |
|---|---|
| **Veri Girişi** | Her satır bir ürün: bilgileri, ana / küçük depo rafı, miktarı, min ve hedefi. Yazdığınız raf kendiliğinden açılır. |
| **Ek stok** | Yalnız ürün birden çok raftaysa veya **SKT**'si varsa. Ürünün stok kodunu, ürün kodunu ya da tam adını yazın. |
| **Adresler** | İsteğe bağlı: henüz ürünü olmayan raflar. |
| **Makineler, Kategoriler** | İsteğe bağlı. |

3. Resimleri satırdaki resim sütunlarına ya da Excel'in yanındaki **Resimler** klasörüne koyun.
4. **Excel'i yükle…** ile dosyayı seçin. Önce yalnız kontrol edilir; hatalar sayfa ve satır numarasıyla gösterilir.
   **Tek bir hata varsa hiçbir şey yüklenmez.** Listeyi Excel'e kaydedip dosyayı ona göre düzeltin.
5. **Yükle…** deyip parolanızı girin. Uygulama önce bir kopyada prova yapar, iki yere tam yedek alır, sonra yükler
   ve Excel'deki her miktarı stok ve hareket defteriyle karşılaştırır. Fark olursa hepsi geri alınır.
6. Bitince **Etiketler → Stoktaki partiler** ve **Adres etiketleri**'nden etiketleri toplu basın.

> - **Boş miktar 0 değildir:** "bilinmiyor" demektir, stok girilmez ve ürün listelenir. Stok yoksa `0` yazın.
>   Stok yüklendikten sonra kalanlar yalnız *Mal geldi* ile girilir; yüklemeden önce miktarları tamamlayın.
> - Rafı boş, miktarı dolu ürün **giriş alanına** konur (uyarı çıkar); sonra *Rafa koy* ile yerleştirin.
> - **Parti kodu:** farklı ürünler farklı kod alır. Aynı ürün başka raftaysa aynı kodun alt partisi olur (`…01`);
>   SKT'si farklıysa ayrı kod alır. Aynı ürün, raf ve SKT iki kez yazılamaz; toplamı tek satıra yazın.
> - Aynı rafı iki türlü yazmayın (`A-1-2` ve `A1-2`); uygulama bunu hata sayar.
> - **SKT'yi yüklemeden önce yazın:** yüklenen partiye sonradan eklenemez.
> - Yüklemeden sonra Excel stoğu değiştirmez; stok yalnız işlemlerle ve sayımla değişir. Aynı Excel'i güncel
>   bilgilerle her zaman indirebilirsiniz (*Resimlerle* seçilirse resimler de gelir). Fiyat, kullanıcılar, ekipman
>   kayıtları, makine resimleri ve geçmiş hareketler bu dosyada yoktur; tam kopya için yedek kullanın.

---

## 22. Yönetici kontrol listesi

**Her gün**

- Gösterge paneli → *Yapılacaklar* boş mu? Adreslenmeyi bekleyen paket kalmasın.
- Onay bekleyen sayım farklarını onaylayın veya yeniden saydırın.
- Zil simgesindeki bildirimlere (yedek, tutarlılık) bakın.

**Her hafta**

- *Eksik / sipariş listesi*'ni satın almaya iletin.
- Birkaç rafı sayıma açın (en uzun süredir sayılmayanlar listenin üstündedir).
- *Geri alma nedenleri* raporuna bakın; aynı hata tekrarlanıyorsa ekiple konuşun.

**Her ay**

- *Son kullanma* ve *parti yaşı* raporları: süresi geçen ve atıl stoğu ayıklayın.
- *Kullanıma göre öner* ile min / max değerlerini güncelleyin.
- Yedek kopyası klasöründe güncel yedek olduğunu kontrol edin.

---

## 23. Sık karşılaşılan durumlar

| Durum | Ne yapmalı |
|---|---|
| "… yalnız tanımlı adresine konabilir" | Ürünü mesajda yazan rafa koyun. Raf değişecekse mühendis ürün kartından tanımlı adresi değiştirir. |
| "Yetersiz stok" | Seçtiğiniz adreste / partide yeterli miktar yok. Ürün bilgisi kartındaki partilere bakın. Başka bir bilgisayar aynı anda işlem yapmış olabilir; ekran güncel stokla yenilenir. |
| Ürün listede çıkmıyor | Listeler yalnız o işlemde geçerli olanları gösterir. Örneğin Rafa koy adımında yalnız girişte bekleyenler, Küçük depoya gönder adımında yalnız raftakiler çıkar. |
| Parça girişte bekliyor, kullanıma veremiyorum | Önce adresleyin; giriş alanındaki stok kullanılamaz. |
| Etiket kayboldu / okunmuyor | *Etiketler → Son baskılar*'dan aynı etiketi yeniden basın. |
| Yanlış işlem kaydettim | Kaydın hemen ardından **Geri al** düğmesine basın veya *Hareketler → Seçili işlemi iptal et*. Bkz. [Yanlış işlemi geri almak](#15-yanlış-işlemi-geri-almak). |
| "Geri alınamaz" uyarısı | Stok o işlemden sonra hareket görmüş. Önce sonraki işlemi geri alın. |
| Sayımda fark çıktı | Gönderin; fark mühendis onayına gider. Mühendis onaylar veya rafı yeniden saydırır. |
| Sayım listesi boş | Raf sayıma açılmamış. Mühendis / yönetici *Sayım → Sayım aç* ile rafı açmalı. |
| Sayım onayında "uygulanmadı" | Sayımdan sonra rafta hareket olmuştur. Rafı yeniden sayın. |
| Aynı teslimatı iki kez girme uyarısı | Gerçekten ikinci bir teslimatsa düğmeye bir kez daha basın; değilse vazgeçin. |
| "Veritabanı meşgul" | Başka bir bilgisayar o an kayıt yapıyordur. Birkaç saniye sonra tekrar deneyin; hiçbir şey yarım kaydedilmez. |
| Kritik stok uyarısı sürüyor | *Raporlar → Eksik / sipariş listesi* ile satın almayı başlatın. Küçük depo uyarısında **Transfer et** düğmesine basın. |
| Hesabım kilitlendi | Çok sayıda hatalı parola girildi. Birkaç dakika bekleyin veya yönetici *Kullanıcılar → Kilidi aç* der. |
| Açılışta etkinleştirme penceresi çıkıyor | Bu bilgisayar etkin değil. Penceredeki cihaz kodunu satıcınıza iletin, gelen kodu girin. |

Sorun sürerse **Ayarlar → Destek → Destek paketi oluştur** ile oluşan dosyayı destek sorumlusuna gönderin.

---

## 24. Kısa yollar

| Tuş | İşlev |
|---|---|
| **Ctrl+K** | Genel arama (menü, işlem, ürün, adres, rapor) |
| **Ctrl+1 … Ctrl+9** | Menüdeki sayfalara geç (menü sırasıyla) |
| **Ctrl+B** | Kenar menüsünü daralt / genişlet |
| **F5** | Sayfayı ve uyarıları yenile |
| **F1** | Klavye kısayolları penceresi |
| **F11** | Saha terminalinde tam ekran |
| **Enter** | Okutulan / seçilen kaydı aç, formu kaydet |
| **↑ ↓ / Esc** | Arama sonuçlarında gezin / aramayı kapat |
| **Ctrl+C** | Tabloda seçili satırları kopyala (Excel'e yapıştırılabilir) |
| **Sağ tık (tablo)** | Satırı / tabloyu kopyala, Excel'e aktar, sütunları sığdır |

---

## 25. Sözlük

| Terim | Anlamı |
|---|---|
| **Rafa koy (adresleme)** | Giriş alanındaki paketi rafa yerleştirme. |
| **Alan** | Makineye verilmiş, henüz tüketilmemiş parçaların tutulduğu yer. |
| **Alt parti** | Bölünen partinin ayrılan kısmı; koda parça numarası eklenir (`…01`, `…02`; 99'dan sonra `…00000100`). |
| **Kör sayım** | Sayan kişiye sistemdeki miktarın gösterilmediği sayım. |
| **Kritik stok** | Kullanılabilir miktarın min seviyesine indiği durum. |
| **Parti kodu** | Her mal kabul kaydına verilen 14 haneli benzersiz kod. |
| **SKT** | Son kullanma tarihi. |
| **Tanımlı raf** | Bir ürünün konabileceği raf(lar). |
| **Ters kayıt** | Yanlış işlemi silmeden etkisini kaldıran kayıt. |

---

*Ekran görüntüleri `tools/guide_screenshots.py` ile yeniden üretilebilir.*
