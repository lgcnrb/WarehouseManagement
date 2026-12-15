# Sürüm notları

**Sürüm 2.5.0**

## 2.5.0

- Ekip notu veya uyarı gönderin, mesajı alıntılayarak yanıtlayın ve okunmamış mesajları filtreleyin.
- Dönem hareketlerini masaüstü ve telefonda inceleyin. Stok düzeltmelerini ve birim bazında toplamları ayrı görün.
- Onaylı IFS kodlarını ürün etiketlerinde, stok ekranlarında, aramada ve sayımda kullanın. Parti etiketleri parti barkodunu korur.
- Etiketi okutarak sayım satırını açın ve gördüğünüz miktarı girin. Kamerayı Kapat düğmesiyle veya tarayıcının geri tuşuyla kapatın.
- Haftalık Excel raporunun bir kopyasını e-posta göndermeden bilgisayara kaydedin.

## 2.0.23

- Mal Geldi ekranında Excel (.xlsx), CSV, PDF ve fotoğraf fatura / paket listelerinden malzemeleri doğrudan tek tıkla toplu mal kabul yapın (masaüstü ve web/mobil).
- IFS kodu, stok kodu, barkod ve normalize üretici kodu eşleştirmesi, eşleşmeyen satırlar için ürün eşleştirme / yeni ürün açma, Gemini Vision ve yapıştırılan tablo desteği eklendi.
- Aynı belgenin tekrar mal kabul edilmesini önleyen 3 kademeli mükerrer belge güvencesi (dosya SHA-256 parmak izi, belge/irsaliye no, aynı gün çoklu kalem kontrolü; Geri al ile uyumlu) eklendi.
- Mal kabul PDF öz denetimi Windows ve GitHub Actions’ta aynı örnek belgeyi kullanır.
- Test başarısız olursa öz denetim raporu GitHub Actions günlüğünde görünür.

## 2.0.22

- Mal Geldi ekranında irsaliye, packing list ve faturaları önizleyin. PDF metnini okuyun ve desteklenen Windows bilgisayarlarda fotoğraftaki yazıyı tanıyın.
- Eşleşen ürün kodunu ve belge miktarını kontrol edip normal mal kabul formuna aktarın. Stok, mal kabulü kaydedince değişir.
- Ürün araştırması için API anahtarı olmadan tarayıcıda ChatGPT veya Google AI Arama’yı açın.

## 2.0.21

- Yönetici hesabıyla webden parti stoklarını düzeltin. Kaydetmeden önce farkı görün ve gerekçeyi girin.
- Mobil stok kartlarında depo miktarlarını görün. Listeye geri dönünce filtreler ve kaydırma konumu korunur.
- Mobil depo işlemlerinde uygun ürünü adı veya koduyla arayın. Pencereler ekran klavyesine göre uyarlanır.

## 2.0.20

- Google AI Arama yanıtında kaynak bağlantısı yoksa kaynak bölümü görünmez.
- Web bağlantı kesintisi testi yeni ürün araştırma uçlarıyla uyumlu hale getirildi.

## 2.0.19

- Ürünleri tarayıcıda Google AI Arama ile araştırın. API anahtarı gerekmez.
- Hazır sorgu tam üretici kodunu, kategoriye göre eksik teknik alanları, birimleri, malzemeyi ve üretici belgesini ister.
- Yanıtı yapıştırın, kaynakları inceleyin ve kaydetmeden önce aktarılacak alanları seçin. Masaüstü ve web üzerinden ürünleri sırayla araştırabilirsiniz.

## 2.0.18

- Malzemeyi ve özellikleri sor ekranı, teknik alanların anlamını, doğrulama kaynaklarını ve seçim ölçütlerini gösterir.
- Soruları tarayıcıda veya isteğe bağlı Gemini bağlantısıyla araştırabilirsiniz. Teknik önerileri kaydetmeden önce seçip inceleyebilirsiniz.

## 2.0.17

- Web arayüzü telefona uygulama gibi kurulabilir (PWA) hale getirildi; büyük dokunmatik alanlar, sayısal klavye, canlı rozetli alt menü (`Alana ver` dahil) ve parola kurtarma eklendi.
- Masaüstü ve webde hızlı veri girişi güçlendirildi: miktar artırma/azaltma ve `Tümü` düğmeleri, hızlı SKT ve tarih seçimleri, son kullanılan ürünler çipleri ve canlı kategori araması.
- Rezervasyonlar ve Hareketler ekranlarına özet kartlar, hızlı tarih aralığı seçici ve tek tık ürün bilgisi açma eklendi.

## 2.0.16

- Kart alanları düğmesi sütun ve fotoğraf kontrolleriyle aynı hizada. Düğme metni kesilmiyor ve dar pencerelerde alt satıra geçiyor.

## 2.0.15

- Parça stokları kartlarında IFS kodu ve onay durumu görünür. Kartta gösterilecek alanları seçebilirsiniz.
- Windows Açık ve Windows Koyu temalarında kartlar, tablolar ve üst çubuk daha belirgin. Masaüstü ve webde her tema kendi vurgu rengini hatırlar.
- Gösterge paneli grafikleri daha okunaklı. Masaüstünde tema değiştirirken kartlar üst üste görünmüyor.

## 2.0.14

- Mobil webde yetkiye göre Özet, Stok, Parçalar ve İşlemler kısayolları görünüyor.
- Stok ekranında Küçük depo filtresi ve daha ferah kartlar var. Web uygulaması ana ekran simgesini kullanıyor.

## 2.0.13

- Parça stokları filtreleri hizalandı. Sütun sayısı ve fotoğraf boyutu ayarlanabiliyor.
- Ürün formu, ürün bilgisi ve parça kartındaki model araması doğrudan tarayıcıda açılıyor.

## 2.0.12

- Temalar önizlemeli ve adları daha belirgin. Windows Açık ve Windows Koyu vurgu rengini ayrı hatırlar.
- Web sunucusunun ana bağlantısı ve QR kodu yerel ağ IP adresini kullanır.

## 2.0.11

- Standart koyu tema web ve masaüstünde Windows tarzı nötr gri tonlar kullanır. Açık temaya dönünce kayıtlı vurgu rengi geri gelir.

## 2.0.10

- Ortak koyu temanın yüzeyleri daha nötr antrasit tonlarına taşındı.
- Windows 11’de ana pencerenin yerleşik başlık çubuğu açık ve koyu temada uygulama üst çubuğuyla aynı rengi kullanır.

## 2.0.9

- Web ve masaüstünün ortak renkleri, menüleri, kartları ve formları yenilendi. Sistem teması cihazın açık veya koyu modunu izler.
- Parça stoklarında kategori, marka, fotoğraf kaydı ve her depo için en az miktar filtreleri iki uygulamada aynı çalışır. Sayfa başına en çok 40 kart gösterilir.
- Mobil webde kart olarak görünen tablolar sütuna göre artan veya azalan sıralanabilir.

## 2.0.8

- Web ana panelinde kullanıcı yetkilerine uygun hızlı işlem kısayolları bulunur.
- Parça stoklarında adla veya stok koduyla arama, depo filtresi, miktara göre sıralama ve sayfalama yapılabilir. Ürün bilgisi doğrudan karttan açılır.
- Web ve masaüstündeki Hakkında ekranında proje deposunu ve geliştirici profilini açan bir GitHub kartı bulunur.

## 2.0.7

- Web ve masaüstü temalarında başlıklar, kartlar, menüler ve klavye odak göstergeleri iyileştirildi.
- Web ana paneli yenilenirken dönem ve depo seçimi korunur. Bağlantı kesildiğinde son yüklenen bilgiler uyarıyla gösterilir.
- Bir web kayıt işleminin sonucu doğrulanamazsa, yeniden denemeden önce kayıtların kontrol edilmesi istenir.

## 2.0.6

- **Parça stokları** kartlarında parça adı, stok kodu, varsa ürün fotoğrafı ve iki deponun kullanılabilir miktarları ayrı ayrı görünür.

## 2.0.5

- Stok verisi varken web ana panelinin açılmasını engelleyen kategori grafiği hatası giderildi.
- Web ve masaüstüne **Parça stokları** sayfası eklendi. Parça adına göre arayın ve iki deponun kullanılabilir miktarını ayrı sütunlarda görün.

## 2.0.4

- **Menü:** Mal kabul, taşıma ve etiketler **Depo işlemleri** altında. Alana ver ve saha terminali **Saha işlemleri**, sayım ve rezervasyonlar **Stok kontrolü** altında.
- **Alana ver:** Üretici koduyla arama eklendi. Tablo sıralandığında kategori ve marka filtreleri doğru ürünleri gösterir.
- **Kılavuz ve Hakkında:** Üç saha adımı güncel görsellerle anlatılır. Hakkında'dan kaydı bulunan bütün sürümler ve değişiklikleri açılır.

## 2.0.3

- Min ve hedef birlikte 0 ise ürün için o depoda stok hedefi izlenmez. Bu değerler tabloda 0 olarak görünür. Bu kural kritik stok, sipariş veya transfer önerisi oluşturmaz.

## 2.0.2

- **Hakkında:** Kurulu sürüm ve sürüm notları için ayrı alan.
- **Kılavuz:** Türkçe ve İngilizce ekran görüntüleri güncel arayüzle yeniden alındı. Stok kuralı ve başlangıç eşiği anlatımı güncellendi.

## 2.0.1

- **Ürün bilgisi:** İnternetten araştır düğmesi, kayıtlı marka ve tam üretici modeliyle tarayıcıda teknik belge araması açar. Model boşsa ürün adı kullanılır.
- **Doğrudan stok düzeltme:** Yönetici depo, parti, doğru miktar ve gerekçe seçer. Düzeltme Hareketler'de görünür. Geri alma da yöneticiye özeldir.
- **Kategoriler:** Tek bir arama listesi, düzenlenebilir ad ve kod öneki, otomasyon, elektrik, elektronik ve diğer ürün türleri için teknik şablonlar.
- **Kılavuz:** İşlem adımları ve sürüm geçmişi ayrı ekranlarda, Türkçe ve İngilizce.

## 2.0.0

- Noktalı kategori ve stok kodu önekleri, endüstriyel kategori şablonları ve Excel ile kategori yükleme.
- Ayrı **Alana ver** sayfası, çoklu filtreli ürün ve stok listeleri.
- Yenilenen giriş ekranı ve yönetici doğrulamalı parola kurtarma.

## 1.9.8

- **Kullanımda makine ve hat saklanır:** *Kullanım geçmişi* her tüketimde o anki makine adını, hattı, birimi, birim
  fiyatı ve para birimini gösterir. Makinenin adı sonradan değişse de geçmişi kaybolmaz.
- **Fiyat geçmişi:** ürün kartındaki birim fiyatın her değişikliği saklanır, değiştirilemez ve silinemez. Maliyet
  yetkisi olanlar *Fiyat geçmişi* raporunda görür.
- **Yedeği sına:** *Ayarlar → Veri ve yedek → Yedeği sına…* bir yedeği gerçek veriye dokunmadan geçici bir kopyada
  açar ve stokları ve kayıt mühürlerini kontrol eder. Geri yükleme de önce bu provadan geçer; başka açık oturum
  varsa yapılmaz.
- **Ölçüyle arama:** Ürünler'de *12,5 mm* ya da *1,25 cm* yazınca teknik özelliği o ölçüde olan ürünler bulunur.
- **Raporlar:** tabloda arama yaptıktan sonra *Yalnız görünen satırları aktar* ile Excel, CSV, PDF ve yazdırma
  yalnız görünen satırları alır.

## 1.9.7

- **Sayımdaki raf kilitlidir:** sayım açıkken ya da onay beklerken o rafa stok girmez, o raftan stok çıkmaz. Stoğu
  yalnız sayımın kendi onayı değiştirir.
- **Sayım kapatılabilir:** gerek kalmayan sayımı *Sayım aç* sekmesinde *Sayımı kapat* ile, sayılmış olanı *Farkları
  işlemeden kapat* ile kapatın. Stok değişmez.
- **Ürün hiçbir zaman silinmez:** *Pasife al* ürünü listeden kaldırır; ürün bilgileri, fotoğrafları ve geçmişiyle
  *Pasife alınanlar* bölümünde durur ve yeniden aktifleştirilebilir.
- **Daha anlaşılır maliyet:** fiyatı girilmemiş parçanın tutarı 0 değil **—** görünür; toplamın başlığında *(eksik)*
  yazar. Yeni *Maliyet özeti* raporu: kategoriye göre harcama, önceki dönemle karşılaştırma, makineye göre maliyet.

## 1.9.6

- Türkçe ve İngilizce ekranlar 1482, 1280 ve 1100 pikselde kontrol edildi. Tutarlar sığacak boyuta iner, düğmeler ve filtreler alt satıra geçer. Etiketler, Raporlar ve Web sunucusu kaydırılabilir.

## 1.9.5

- 209.130 örnek hareketle uzun kullanım denendi. Parti 99'dan fazla bölünebilir ve eski etiketler geçerli kalır. Parti kodu ile son kullanma aramaları indekslenir.
- İkinci konuma fotoğraflar da kopyalanır. Son 12 ayın birer yedeği ve veri kaybında en dolu yedek korunur.

## 1.9.4

- Listeler'de seçili satır yenileme sonrası korunur. Eylemler seçimle açılır. Kategori formu eski alanları temizler, taslağı korur ve başka oturumda yapılan değişikliğin üzerine yazmaz.

## 1.9.3

- Yönetici gösterge panelinde eksik ve onay bekleyen IFS kodları görünür. İşlemlerdeki IFS uyarıları da yöneticiye gösterilir.

## 1.9.2

- IFS kodu listelerde ve işlemlerde görülebilir ve aranabilir. Excel'den gelen kodlar yönetici onayına düşer. Toplu onay ve ret eklendi.

## 1.9.1

- Miktar içermeyen toplu yükleme raf ve ürün bilgilerini kaydeder, tek seferlik açılış stoğu hakkını kullanmaz. Yükleme geri alınabilir.

## 1.9.0

- Raflar, ürünler, fotoğraflar, raf eşleştirmeleri, açılış stoğu, stok kuralları, son kullanma tarihleri ve makineler tek Excel'den yüklenebilir. Ön kontrol, prova ve doğrulanmış tam yedek alınır. Sonuç stok ve hareketlerle karşılaştırılır.
- Mal kabulde her kayıt toplam miktara sahip tek parti açar. Yedek geri yüklemede yönetici parolası istenir.

## 1.8.6

- **Ürün etiketi yeniden kart düzeninde:** stok kodu, QR, ürün adı, marka ve model, miktar ve barkod (şablona göre).
  Adres ve ekipman etiketleri değişmedi. İçeriği her etiket türü için yine siz seçersiniz.

## 1.8.5

- **Kolay ürün girişi:** yalnız ad ve kategori zorunludur; stok kodunu sistem verir. *Benzer üründen doldur…*, *Kaydet
  ve yeni* ve *Kategoriye yeni özellik…* ile daha az yazarsınız.
- **IFS kodu isteğe bağlıdır:** yönetici onaylayınca kaydedilir; yalnız yönetici ve sipariş listesi gösterir.
  Onaylanmayan kodlar ve sipariş gereken ürünlerdeki eksik kodlar kritik uyarı verir.
- **Excel:** *Kayıtlı ürünleri indir* → düzelt → *Excel'den ürün aktar*. Kaydetmeden önce bütün hatalar ve her değişikliğin
  eski ve yeni değeri görünür. Hücredeki veya *Resimler* klasöründeki resimler ürüne eklenir (klasör yalnız masaüstünde).
- **Adresler:** kodu değiştirin, ürün tanımlayın veya adresi silin. Kullanılmış raf geçmişiyle kullanımdan kalkar.
- **Etiketler:** QR ile birlikte ne basılacağını her etiket türü için siz seçersiniz. Üründe **üç fotoğraf** olabilir.

## 1.8.4

- **Lisans ve sözleşmeler:** *Ayarlar → Hakkında* sayfasında *Lisans ve Kullanım Bilgileri* ile *Kişisel Veriler
  (KVKK)* metni açılır (masaüstü ve web). Kurulumda gösterilen metinlerle aynıdır.
- **MIT lisansı:** uygulamanın kendi kodu artık MIT lisansıyla sunulur.

## 1.8.3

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

## 1.8.2

- **Kılavuz güncel:** bütün ekran görüntüleri yenilendi; menü yolları, roller, Ayarlar bölümleri ve gösterge
  panelindeki işler şimdiki ekranlarla aynı.

## 1.8.1

- **Telefonda kamerayla okutma her telefonda:** Android'de de iPhone'da (Safari) da *Kamera* düğmesi etiketi okur;
  okunan kod okutma kutusunda görünür ve Enter'a basılmış gibi işlenir. İzin verilmediyse ya da kamera başka
  uygulamada açıksa ne yapılacağı ekranda yazar.
- **Web sayfaları kendi kendine yenilenmez:** sayfa yalnız gerçekten bir kayıt yapıldığında güncellenir; bir şey
  yazarken ya da pencere açıkken beklenir, kaldığınız yer korunur. Telefonda listeyi aşağı çekmek sayfayı yeniden
  yüklemez.
- **Telefonda düzen:** yardım simgesi başlığın yanında, uyarılar alt alta, adım düğmeleri kesilmeden alt satıra
  geçer, kartlar birbirinin üstüne binmez.
- **Ayarlar:** maliyet para birimi (₺ / $ / €) seçilebilir; ekipmana küçük etiket basılabilir.

## 1.8.0

- **Ekipman (yeni menü):** kimde ne var, nerede ne var; etiket kodu, tarihler, kalibrasyon ve fotoğraflar. Yalnız
  bilgi amaçlıdır, stoğu etkilemez.
- **Daha sade menü:** Adres transferi *İşlemler*'in, Denetim kaydı *Kullanıcılar*'ın, Web sunucusu *Ayarlar*'ın
  içinde bir sekme; Ekipman *Kayıtlar*'da, Tanımlar Ürünler ile başlar.
- **Listeler sayfası:** bölümler kullanıldıkları yere göre gruplandı, adları ne işe yaradıklarını söylüyor.
- **Daha hızlı:** Stok durumu ve Stok kuralları sayfaları çok daha hızlı açılır (binlerce üründe de).
- **Eğitim:** Bölüm 4 baştan sona adım adım bir paketin yolculuğu.

## 1.7.0

- **İşlem adları sadeleşti:** Mal kabul → **Mal geldi**, Adresleme → **Rafa koy**, Depolar arası transfer →
  **Küçük depoya gönder**, Tüket → **Kullanıldı**, Alandan iade →
  **Kullanılmayanı geri getir**. Kurallar değişmedi.
- **Önce okut:** İşlemler'de etiketi okutun; partinin bulunduğu yere göre doğru adım kendiliğinden açılır.
- **Bugün yapılacaklar:** operatörün açılış ekranı yalnız kendi işlerini gösterir; uyarı bantları yalnız gösterge
  panelinde ve işi o olana görünür.
- **Açık sayfalar:** yönetici her kullanıcının menüsünde hangi sayfaların olacağını seçer.
- **Tek oturum:** bir kullanıcı aynı anda tek yerden (masaüstü ya da web) girer; yönetici sınırsızdır.
- **Listeler ve tanımlar:** kategoriler, markalar, tedarikçiler, sarf türleri, teknik değerler ve makine etiketi
  tek sayfada.
- **Makineler:** etiket (plaka) bilgileri ve fotoğrafı, parçaya planlı değişim aralığı ve bildirimi.
- **Ürünler:** sarf malzeme türü, pasife alma nedeni, tanımlı raflarda arama.
- **Küçük depoya gönder:** öneriler formun altında; raf her zaman tanımlı ya da önerilen boş raf.
- **Web:** cihaz başına bir kez sertifika kurulunca "bağlantı gizli değil" uyarısı çıkmaz.

## 1.6.0

- Telefon, tablet ve bilgisayar için HTTPS web arayüzü. Ortak seçim listeleri, maliyet yetkisi, PDF raporlar ve son kullanma tarihli ürünler.

## 1.5.x

- Roller, kör sayım, rezervasyon, raf ömrü, kılavuz, imzalı güncelleme, dört aşamalı depo akışı, ürün bilgisi ve kullanım raporları.

## 1.4.x

- Tema, vurgu rengi, bölümlere ayrılan ayarlar, genel arama, bildirim paneli ve klavye kısayolları.

## 1.3.x

- Arka planda çalışma, veritabanı korumaları, saatlik tutarlılık kontrolü ve eşzamanlı işlem testleri.

## 1.2.x

- Makineler, muadiller, fotoğraflar, siparişler, saha terminali, raporlar, yedek kopyası, e-posta özeti ve kurulum programı.

## 1.1.x

- Mal kabul, adresleme, tanımlı raflar, partiyle işlem, adres transferi, stok düzeltme ve denetim.
