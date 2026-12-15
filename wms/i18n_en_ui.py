# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""English dictionary — user-interface texts (see i18n_en.py for the format)."""

DATA = r"""
dk || min
Yedek sunucudaki backups/manual klasörüne kaydedilir. || The backup is saved in the server's backups/manual folder.
Haftalık Excel raporu || Weekly Excel report
Gönderim günü || Delivery day
Sürüm || Version
Sertifika parmak izi || Certificate fingerprint
Sertifika bitişi || Certificate expiry
Tüm oturumları kapat || End all sessions
Sorun bulunamadı || No issues found
Uygulama bilgileri || Application information
Hareket defteri || Movement ledger
Sistem bilgisi || System information
Geçersiz uyarı eşiği || Invalid warning threshold
Geçersiz ayar || Invalid setting
Aynı sayım satırı birden fazla kez gönderildi || The same count row was submitted more than once
Raftaki bütün satırları sayın. Raf içeriği değiştiyse sayımı yenileyin. || Count every row on the shelf. Refresh the count if the shelf contents have changed.
Bulunan ürün bu rafa eklenemez || This found product cannot be added to this shelf
Birden çok parti var; parti etiketini okutun || Several lots match. Scan the lot label.
Bu ürün veya parti rafta kayıtlı değil || This product or lot is not listed on this shelf
Etiketi okutun, gördüğünüz miktarı yazın. Rafta yoksa 0 yazın. || Scan the label and enter the quantity you see. Enter 0 if it is missing.
Raf, IFS, ürün veya parti kodunu okutun || Scan a shelf, IFS, product or lot code
Küçük depo stok kurallarına göre şu anda transfer önerisi yok. || No current transfer suggestions based on the line-side stock rules.
Ürünün ana depo raflarında aktarılabilir stoğu yok. Girişteki ürünü önce rafa koyun. || No stock is available on the main warehouse shelves. Put away goods from receiving first.
Satır kopyalandı || Row copied
Birim bazında toplamlar || Totals by unit
Depo hareketleri || Warehouse movements
Mal kabul, tüketim, transfer, iade, sayım farkı ve stok düzeltmesi || Receipts, consumption, transfers, returns, count differences and stock corrections
Mal kabulü olan ürün || Products received
Tüketimi olan ürün || Products consumed
Küçük depoya gönderilen ürün || Products sent to the line-side store
Sayım farkı olan ürün || Products with count differences
Stoğu düzeltilen ürün || Products with stock corrections
En çok hareket kaydı olan ürünler || Products with the most movement records
Hareket kaydı || Movement records
Fazla çıkan ürün || Products with a surplus
Eksik çıkan ürün || Products with a shortage
Miktarlar iptaller düşüldükten sonra gösterilir. Net değişim depo dışına giriş ve çıkışları içerir. Depolar arası hareket toplam stoğu değiştirmez. || Quantities are shown after reversals. Net change covers receipts from and issues to outside the warehouse system. Transfers between warehouses leave total stock unchanged.
Onaylanıp stoğa işlenen farklar ürün bazında netleştirilir. Yönetici stok düzeltmeleri Dönem hareket özetindedir. || Approved count differences posted to stock are netted by product. Administrator corrections appear in the period movement summary.
Dönemdeki mal kabul, tüketim, transfer, iade ve düzeltmeleri ürün bazında gösterir. Tarihi, partiyi ve işlemi yapan kişiyi görmek için Hareketler sayfasını açın. || Review receipts, consumption, transfers, returns and corrections by product. Open Movements for the time, lot and operator.
Parti yaşı en az (gün) || Minimum lot age (days)
Parti yaşı için 7 ile 3650 arasında gün girin. || Enter a lot age between 7 and 3650 days.
Rapor nasıl hesaplandı? || How was this report calculated?
Excel ve PDF, rapor filtrelerine uyan tüm satırları içerir. || Excel and PDF include all rows matching the report filters.
Satır ayrıntıları || Row details
Rapor satırları || Report rows
Rapor filtreleri || Report filters
Başlangıç tarihi || Start date
Bitiş tarihi || End date
Ekip mesajları || Team messages
Sohbet || Chat
Sohbet ayarları || Chat settings
Sohbet bildirim sesi || Chat notification sound
Sohbeti aç || Open conversation
Barkod okut || Scan barcode
Sonraki etiketi okut || Scan next label
Aynı kaydı tekrar dene || Retry the same submission
Kayıt sunucuya gönderiliyor… || Sending the submission…
Kayıt sonucu henüz bilinmiyor. Miktar korundu. Bağlantı gelince aynı işlemi tekrar deneyin. || Submission status is unknown. The quantity was kept. Retry the same submission when the connection returns.
Web: telefon kamerasıyla barkod ve QR okuma || Web: barcode and QR scanning with the phone camera
Ürün ayrıntıları ve stok listesi || Part details and stock list
Elle ürün seç · parti ve alan || Choose a part manually · lot and area
Küçük depoda kullanılabilir || Available in the line-side store
En eski parti || Oldest lot
Stok kodu, IFS veya parti || Stock code, IFS or lot
{done} / {total} satır sayıldı || {done} / {total} lines counted
Sayım kaydedildi || Count saved
Başka raf seç || Choose another shelf
Barkod içeriği || Barcode content
Parti barkodu için stoktaki bir partiyi seçin. || Choose a lot in stock to print its barcode.
Etiket seç || Select labels
Önizle ve bas || Preview and print
Etiket önizlemesi || Label preview
Etikette görünen alanlar || Fields shown on the label
{n} etiket · {pages} sayfa || {n} labels · {pages} pages
Firma logosu || Company logo
Seçmek veya seçimi kaldırmak için satıra tıklayın. || Click a row to select or deselect it.
Seçmek veya seçimi kaldırmak için satıra dokunun. || Tap a row to select or deselect it.
Sonuçları seç || Select results
Daha fazla sonuç var. Aramayı daraltın. || More results are available. Narrow your search.
Seçili {selected} · Sonuç {results} || Selected {selected} · Results {results}
Seçili || Selected
Bir baskıda en çok 10000 etiket seçilebilir || Up to 10,000 labels can be selected for one print job
Logo seç… || Choose logo…
Logoyu kaldır || Remove logo
Logo şablona eklendi. || Logo added to the template.
Logo seçilmedi. || No logo selected.
PNG veya JPEG logo seçin. Dosya en çok 2 MB olabilir. || Choose a PNG or JPEG logo up to 2 MB.
Logo okunamadı. PNG veya JPEG dosyası seçin. || Could not read the logo. Choose a PNG or JPEG file.
Üstte hizalama || Top alignment
Logo genişliği (mm) || Logo width (mm)
Logo genişliği || Logo width
Logo etiket alanına orantılı sığdırılır. || The logo is scaled proportionally to fit the label.
Görsel (PNG veya JPEG) || Image (PNG or JPEG)
Sol || Left
Orta || Center
Sağ || Right
Sohbet listesine dön || Back to conversations
Son mesaja git || Jump to latest message
Bildirimi kapat || Dismiss notification
Konuşmalar || Conversations
Notlar ve uyarılar || Notes and alerts
Genel sohbet || General chat
Özel mesajlar || Private messages
Dosya ekle || Attach a file
Eki kaldır || Remove attachment
Eki kaydet || Save attachment
Fotoğrafı gör || View photo
Dosya adı geçersiz. || Invalid file name.
Dosya 5 MB sınırını aşamaz ve boş olamaz. || The attachment must be nonempty and no larger than 5 MB.
Fotoğraf 12 megapiksel sınırını aşamaz. || The image must be no larger than 12 megapixels.
Fotoğraf okunamadı. || The image could not be read.
Dosya okunamadı. || The file could not be read.
Dosya bulunamadı. || File not found.
Ekip panosu || Team board
Görevler || Tasks
Bitenler || Completed
Açık görev yok. || No open tasks.
Henüz ekip notu yok. || No team notes yet.
Tamamlanan görev yok. || No completed tasks.
Ekip için bir not yazın… || Write a note for the team…
Yapılacak işi yazın… || Describe what needs to be done…
Tamamla || Complete
Yeniden aç || Reopen
Tamamlayan || Completed by
Panoyu kapat || Close board
En yeni || Newest
Daha eski || Older
Geçersiz liste. || Invalid list.
Not veya görev 1–500 karakter olmalı. || A note or task must be 1–500 characters.
Yapılacak iş bulunamadı. || Task not found.
Bu sohbeti tüm ekip üyeleri görebilir. || Everyone on the team can see this chat.
Size gönderilen notlar ve uyarılar burada görünür. || Notes and alerts sent to you appear here.
Özel konuşma || Private conversation
Kişi ara… || Search people…
Eşleşen kişi yok. || No matching people.
Önceki mesajlar || Earlier messages
Gönder || Send
Konuşma kişisi || Conversation contact
Konuşma kişisi seçin || Choose a contact
Sen || You
Gönderilen || Sent
Alıcı || Recipient
Alıcı seçin || Choose a recipient
Mesaj || Message
Mesajınızı yazın… || Write your message…
Mesaj gönder || Send message
Okundu işaretle || Mark as read
Okumak için bir mesaj seçin. || Select a message to read it.
Henüz mesaj yok. || No messages yet.
Mesaj gönderildi. || Message sent.
Yeni mesaj || New message
Okunmadı || Unread
Kullanıcı hesabı etkin değil. || The user account is inactive.
Geçersiz posta kutusu. || Invalid mailbox.
Etkin bir alıcı seçin. || Choose an active recipient.
Geçersiz mesaj türü. || Invalid message type.
Mesaj 1–1500 karakter olmalı. || Enter a message of 1–1,500 characters.
Mesaj bulunamadı. || Message not found.
Yanıtlanacak mesaj bulunamadı. || The message to reply to was not found.
Mesajlarda ara… || Search messages…
Tüm mesajlar || All messages
Notlar || Notes
Uyarılar || Warnings
Yalnız okunmamışlar || Unread only
Yanıtla || Reply
Yanıtlanan mesaj || Replying to
Yanıtı iptal et || Cancel reply
Bu filtrelere uyan mesaj yok. || No messages match these filters.
Haftalık Excel'i kaydet || Save weekly Excel report
E-posta ekinin bir kopyasını bilgisayara kaydeder || Save a local copy of the email attachment
Haftalık Excel kaydedildi. || The weekly Excel report was saved.
Günlük özet her gün, haftalık Excel seçilen günde aynı saatten sonra gönderilir. Uygulama bildirim alanında açıkken de gönderim çalışır. || The daily summary and the weekly workbook on the selected day are both sent after the configured hour. Sending also works while the app runs in the notification area.
Son günlük özet || Last daily summary
Son haftalık rapor (yıl–hafta) || Last weekly report (year–week)
Henüz gönderilmedi || Not sent yet
SMTP sunucusunu, alıcıları ve gönderim saatini masaüstü uygulamasındaki Bildirim ayarlarından yapılandırın. || Configure the SMTP server, recipients and send time in the desktop notification settings.
IFS / stok kodu || IFS / stock code
Ana depo rafında yok || No stock on main warehouse shelves
Stok kodu, IFS, ürün, parti veya adres ara… || Search by stock code, IFS, product, lot or location…
Stok kodu, IFS, ürün, parti, adres veya ekipman ara… || Search by stock code, IFS, product, lot, location or equipment…
Yine de vermek için düğmeye tekrar basın. || Press the button again to issue anyway.
✓ Sorun bulunmadı || ✓ No problems found
Olası hata denetimi || Possible error audit
Yeniden denetle || Audit again
Excel'e aktar || Export to Excel
Kapat || Close
Hareket defteri ve anlık stok taranır: girişte stok beklerken rafa yeni kabul (stok çift sayılır), mükerrer kayıt, adreslenmemiş giriş stoğu, kapatılmamış alan, aynı partinin iki adreste olması, defter ↔ stok farkı. Hiçbir şey değiştirilmez; geri alınmış kayıtlar şüphe sayılmaz. || The movement ledger and current stock are scanned for: a new receipt to a shelf while stock waits in receiving (double counting), duplicate entries, receiving stock not put away, unclosed areas, the same lot in two locations, ledger ↔ stock differences. Nothing is changed; undone entries are not flagged.
Önem || Severity
Konu || Topic
Ayrıntı || Detail
Ne yapmalı || What to do
Denetim sonucu Excel'e aktarıldı || Audit result exported to Excel
{} — arka planda çalışıyor || {} — running in the background
Aç || Open
Şimdi kontrol et (yedek · stok · e-posta) || Check now (backup · stock · email)
Çıkış (arka plan görevleri de durur) || Exit (background tasks stop too)
ana depoda kritik || critical in main warehouse
kritik / düşük seviyede || at critical / low level
Arka planda çalışmaya devam ediyor (yedek, e-posta özeti, stok uyarıları). Açmak için simgeye tıklayın; tamamen kapatmak için sağ tık → Çıkış. || Still running in the background (backup, email summary, stock alerts). Click the icon to open; to quit completely right-click → Exit.
Sayfa || Page
Kayıt yok || No records
Yardım — {} || Help — {}
HTML olarak kaydet… || Save as HTML…
Sütunları sığdır || Fit columns
Tablo || Table
Kılavuzu kaydet || Save guide
Satırı kopyala || Copy row
Seçili satırları kopyala || Copy selected rows
Liste bölümü || List section
Dosya kaydedilemedi: başka bir programda (ör. Excel) açık olabilir. Kapatıp tekrar deneyin. || File could not be saved: it may be open in another program (e.g. Excel). Close it and try again.
Dosya kaydedilemedi: {} || File could not be saved: {}
Bu sayfa nasıl kullanılır? || How to use this page?
Tabloyu kopyala ({} satır) || Copy table ({} rows)
Excel'e aktar… || Export to Excel…
Oluştur || Generate
Göster || Show
örn. Delta, SKF, NSK || e.g. Delta, SKF, NSK
Üretici parça kodu (zorunlu) || Manufacturer part code (required)
Üreticinin parça kodu. Sistemdeki benzersiz stok kodu (ör. KNV-0001) ayrıca otomatik verilir. || The manufacturer's part code. The unique stock code in the system (e.g. KNV-0001) is assigned automatically as well.
Kısa tanım, örn. Servo motor 0,4 kW || Short description, e.g. Servo motor 0.4 kW
— Kategorisiz — || — No category —
Nerede / hangi makinede kullanılır, muadili vb. || Where / on which machine it is used, equivalents etc.
Teknik özellikler || Technical specifications
Kategoriye özel alanlar yok. Teknik bilgileri aşağıya yazın. || No category-specific fields. Write technical details below.
Kritik stok kuralları (min = kritik seviye, max = hedef seviye) || Critical stock rules (min = critical level, max = target level)
Tanımlı adresler (ürün yalnız bu raflara konabilir) || Assigned locations (the product can only go on these shelves)
Raf seçilirse ürün yalnız seçili raflara konabilir. || When shelves are assigned, the product can only be placed on those shelves.
örn. ANA:A1-1, KUCUK:K1-2 — boşsa her depodaki ilk adresleme tanımı oluşturur || e.g. ANA:A1-1, KUCUK:K1-2 — if empty, the first putaway in each warehouse creates it
Tedarikçi barkodu ve raf ömrü || Supplier barcode and shelf life
Kutudaki üretici / tedarikçi barkodları, virgülle (okutunca bu ürün bulunur) || Manufacturer / supplier barcodes on the box, comma-separated (scanning finds this product)
— süresiz || — no expiry
Kabulden itibaren kullanım süresi (conta, yağ, kayış…). Süresi yaklaşan partiler uyarılır. || Usable life from receipt (seals, oil, belts…). Lots nearing expiry are flagged.
Muadil parçalar ve fotoğraf || Equivalent parts and photo
Muadil stok kodları, örn. KNV-0003, KNV-0007 (iki yönlü bağlanır) || Equivalent stock codes, e.g. KNV-0003, KNV-0007 (linked both ways)
Fotoğraf seç… || Choose photo…
Kaldır || Remove
Ürün fotoğrafı || Product photo
Resim (*.jpg *.jpeg *.png *.bmp *.webp) || Image (*.jpg *.jpeg *.png *.bmp *.webp)
Kategoriler ve özellik şablonları || Categories and spec templates
Yeni kategori || New category
Boş bırakılırsa addan üretilir (Konveyör bandı → KNV) || If left empty it is derived from the name (Konveyör bandı → KNV)
Bu kategorideki yeni ürünlerin stok kodu: ÖNEK-0001. Değiştirmek mevcut kodları değiştirmez. || Stock code of new products in this category: PREFIX-0001. Changing it does not change existing codes.
Her satıra bir alan:  Etiket | tip | birim || One field per line:  Label | type | unit
Sil || Delete
Kaydet || Save
Kurala uyan rastgele geçici parola üret || Generate a random temporary password that meets the rules
Panoya kopyala || Copy to clipboard
örn. ayse.k  (harf, rakam, . veya _ · en az 3) || e.g. jane.d  (letters, digits, . or _ · at least 3)
Ad soyad || Full name
Hesap aktif (giriş yapabilir) || Account active (can sign in)
Bir sonraki girişte parolasını değiştirsin || Must change password at next sign-in
Kullanıcı adı || Username
Rol || Role
Vazgeç || Cancel
Parola sıfırla || Reset password
En az 8 karakter, harf ve rakam · Oluştur ile üretebilirsiniz || At least 8 characters, letters and digits · use Generate
Sıfırla || Reset
Ürün bilgileri || Product details
Stok kodu: {} || Stock code: {}
Stok kodu: kaydedince kategoriye göre otomatik verilir || Stock code: assigned automatically by category on save
Kullanım yeri / açıklama || Where used / description
Diğer teknik bilgiler — her satıra bir özellik: <b>Özellik: değer</b> || Other technical details — one per line: <b>Property: value</b>
Adresleme, taşıma, iade ve sayım ürünü yalnız bu adreslere koyar. Stoğu duran bir adres tanımdan çıkarılamaz. || Putaway, moves, returns and counts only place the product at these locations. A location holding stock cannot be removed.
Barkodlar || Barcodes
Raf ömrü || Shelf life
Muadil || Equivalent
Fotoğraf || Photo
fotoğraf yok || no photo
Kategoriler || Categories
Ad || Name
Stok kodu öneki || Stock code prefix
Teknik özellik alanları || Technical spec fields
tip: sayı veya metin. Birim isteğe bağlıdır. Mevcut ürünlerin değerleri alan etiketi değişmedikçe korunur. || type: sayı (number) or metin (text). Unit is optional. Existing products keep their values unless the field label changes.
{}   {}   ·   {} ürün || {}   {}   ·   {} products
Kullanıcıyı düzenle || Edit user
Yeni kullanıcı || New user
Geçici parola || Temporary password
{} ({}) için geçici parola || Temporary password for {} ({})
Hesap kilitliyse kilit de açılır. Kullanıcı bir sonraki girişte yeni parolasını belirler. || If the account is locked it is unlocked too. The user sets a new password at next sign-in.
Ürünü düzenle || Edit product
Yeni ürün || New product
Üretici kodu * || Manufacturer code *
sayı || number
sayı ({}) || number ({})
Diğer teknik bilgiler {}. satır 'Özellik: değer' biçiminde olmalı || Other technical details line {} must be in 'Property: value' form
Max değer min değerden küçük olamaz || Max cannot be less than min
Kendi hesabınızı pasife alamazsınız || You cannot deactivate your own account
Kullanıcı ilk girişte parolasını değiştirmek zorunda kalır. Geçici parolayı kullanıcıya güvenli bir yoldan iletin. || The user must change the password at first sign-in. Pass the temporary password to the user securely.
{} tanımlı adres: {} || {} assigned location: {}
'{}' alanı sayı olmalı || Field '{}' must be a number
Stok ekle (mal kabul) || Add stock (goods receipt)
Tüketime ver || Issue to consumption
Menü || Menu
Ayar || Setting
Gelen ürünü giriş alanına al, giriş etiketini bas || Take incoming goods into receiving, print the receiving label
Giriş alanından rafa yerleştir, raf etiketini bas || Shelve from receiving, print the shelf label
Depolar arası transfer || Transfer between warehouses
Ana ↔ küçük depo, raf değiştir || Main ↔ line-side store, change shelf
Makineye / hatta kullanım || Usage on a machine / line
Alana ver || Give to area
Ekipman alanına ver || Issue to equipment area
Alandan geri al || Return from area
Kullanılanı düş, artanı depoya al || Deduct what was used, return the rest
Kullanılmadan dönen || Unused return
Kullanılmayan parça depoya döner || An unused part comes back to store
Bir adresteki ürünleri toplu taşı, raf boşalt || Move all items at a location, empty a shelf
Adresi say (kör sayım), farkları düzelt || Count a location (blind count), correct differences
İş emrine parça ayır || Reserve parts for a work order
Kim neyi değiştirdi || Who changed what
Sayılması gereken raflar (A/B/C) || Shelves due for counting (A/B/C)
Sayım onayları || Count approvals
Büyük sayım farklarını onayla / reddet || Approve / reject large count differences
Tek ürün / parti sayımı || Single product / lot count
Teknik bilgileriyle ürün tanımla || Define a product with technical details
Yeni sipariş (eksikler) || New order (shortages)
Siparişi verilmemiş eksik parçalarla sipariş aç || Open an order with unordered shortages
Rafın başında okut → miktar → kaydet || At the shelf: scan → quantity → save
Makine × parça: kaç günde bir değişiyor, gecikenler || Machine × part: replacement interval, overdue ones
Uzun süredir depoda duran partiler || Lots in store for a long time
37 kalem kayış / bant, teknik bilgileriyle || 37 belts with technical details
Excel'den aktar || Import from Excel
Ürün + stok aktarımı || Product + stock import
Veritabanı yedeği || Database backup
Yedek al || Back up
Parolamı değiştir || Change my password
Hesabım || My account
Ara: menü, işlem, rapor, ürün, adres… || Search: menu, operation, report, product, location…
Ana {} || Main {}
Küçük {} || Line-side {}
Stok durumunda bu adresi göster || Show this location in Stock status
Alan {} || Area {}
Sayfayı aç || Open page
{} {} rapor || {} {} report
Son kullanılanlar || Recent
Hızlı işlemler || Quick actions
“{}” için sonuç yok — stok kodu, üretici kodu veya ad deneyin || No results for “{}” — try a stock code, manufacturer code or name
Etiket şablonu tasarla || Design label template
Hazır şablon: değiştirip yeni bir adla kaydedin. || Built-in template: modify and save under a new name.
Kendi şablonunuz. || Your own template.
A4 yapışkan etiket kâğıdı || A4 adhesive label sheet
Etiket yazıcısı (rulo, termal) || Label printer (roll, thermal)
Kâğıt || Paper
QR ve barkod || QR and barcode
Yazı ve firma adı || Typography and company name
Firma adını etikette göster || Show company name on the label
Etikette göster || Show on label
Baskı || Print
A4 tabaka || A4 sheet
Izgara (sütun × satır) || Grid (columns × rows)
Kenar (sol, üst) || Margins (left, top)
Aralık (yatay, dikey) || Gap (horizontal, vertical)
Kaydırma (sağa, aşağı) || Offset (right, down)
Parti etiketi alanları || Lot label fields
Termal mod || Thermal mode
Etiket (mm) || Label (mm)
A4 yerleşimi || A4 layout
Izgara || Grid
Kenar (mm) || Margin (mm)
Aralık (mm) || Gap (mm)
Ortala || Center
Görünüm || Appearance
örn. ABC Makine · Ana depo || e.g. ABC Machinery · Main store
Çerçeve çiz || Draw frame
Yazı (punto) || Text (pt)
Firma adı || Company name
Etiket yazıcısı || Label printer
Termal mod (yalnız siyah, keskin kenar) || Thermal mode (black only, sharp edges)
Windows sürücüsü (tüm yazıcılar) || Windows driver (all printers)
Zebra ZPL — doğrudan, sürücüsüz (en keskin) || Zebra ZPL — direct, driverless (sharpest)
Çözünürlük || Resolution
Döndür || Rotate
Kaydırma || Offset
Yöntem || Method
ZPL yazıcısı || ZPL printer
Ayar etiketi bas || Print calibration label
ZPL kaydet… || Save ZPL…
Etikette gösterilecekler || Shown on the label
A4 tabakada yerleşim || Layout on A4 sheet
Kaydet ve kullan || Save and use
ZPL kaydet || Save ZPL
{} (kopya) || {} (copy)
sütun × || columns ×
satır || rows
üst || top
Kenar boşluklarını etiketler sayfaya ortalanacak şekilde hesapla || Calculate margins so the labels are centered on the page
başlık || heading
203 dpi (8 nokta/mm) — çoğu masaüstü termal || 203 dpi (8 dots/mm) — most desktop thermal printers
300 dpi (12 nokta/mm) || 300 dpi (12 dots/mm)
600 dpi (24 nokta/mm) || 600 dpi (24 dots/mm)
sağa || right
aşağı || down
Çerçeveli test etiketi: kayma / dönme / boyut kontrolü || Framed test label: check offset / rotation / size
Örnek etiketin ZPL komutları (.zpl) — yazıcıya elle gönderilebilir || ZPL commands of the sample label (.zpl) — can be sent to the printer manually
Önizleme (gerçek orana göre) || Preview (true proportions)
Şablonu sil || Delete template
Ayar etiketi || Calibration label
Ayar etiketi etiket yazıcısı (rulo) şablonları içindir. || The calibration label is for label printer (roll) templates.
ZPL dosyası kaydedildi || ZPL file saved
A4 sayfada {} etiket ({} × {}). Etiket kâğıdınızın kutusundaki ölçüleri girin; ilk baskıyı düz kâğıda alıp etiket kâğıdının üstüne tutarak kontrol edin. || {} labels per A4 page ({} × {}). Enter the sizes from your label sheet box; print the first one on plain paper and hold it over the label sheet to check.
ZPL: komutlar yazıcıya sürücüsüz gider; QR ve yazılar yazıcının kendisinde üretilir. Zebra (ve ZPL öykünmeli TSC / Godex / Honeywell) yazıcılar içindir. || ZPL: commands go to the printer without a driver; QR and text are generated by the printer itself. For Zebra (and ZPL-emulating TSC / Godex / Honeywell) printers.
Windows sürücüsü: yazıcı tercihlerinde etiket boyutunu {} × {} mm, ortamı 'aralıklı etiket (gap)' seçin. || Windows driver: in printer preferences set the label size to {} × {} mm and the media to 'gap label'.
Etiket yazıcısı: her etiket ayrı sayfa. {} QR karesi ≈ {} mm ({} dpi). İlk kurulumda 'Ayar etiketi bas' ile kayma ve yönü kontrol edin. || Label printer: each label is a separate page. {} QR square ≈ {} mm ({} dpi). On first setup check offset and orientation with 'Print calibration label'.
'{}' şablonu silinsin mi? || Delete template '{}'?
Ayar etiketi gönderildi: çerçeve dört kenarda tam görünmeli; kayıksa 'Kaydırma'yı ayarlayın || Calibration label sent: the frame must be fully visible on all four sides; if shifted, adjust 'Offset'
Yazdırılamadı: {} || Could not print: {}
Etiketle || Label
Yeni partinin etiketlerini basıp kutulara yapıştırın — sonraki her işlem QR ile || Print the new lot's labels and stick them on the boxes — every later operation uses the QR
Düzenle… || Edit…
— (tek etiket, tüm miktar) || — (one label, full quantity)
Kutu başına miktar. Girilirse her kutu için ayrı etiket basılır. || Quantity per box. If entered, a separate label is printed for each box.
Etiketleri yazdır || Print labels
PDF kaydet || Save PDF
Şablonun ölçü, QR ve alanlarını düzenle || Edit the template's size, QR and fields
Kutu başına || Per box
{} etiket · şablon: {} || {} labels · template: {}
{} '{}' ile sayılıyor; kutu başına miktar tam sayı olmalı || {} is counted in '{}'; quantity per box must be a whole number
· {} etiket/A4 || · {} labels/A4
Etiket {}x{} || Label {}x{}
{} — Giriş || {} — Sign in
Ekipman stoklarınız tek yerde: || All your equipment stock in one place:
servo, motor, kayış, rulman ve daha fazlası. || servos, motors, belts, bearings and more.
Parolayı göster || Show password
Parola değiştir || Change password
Mevcut parola || Current password
Sunucuya bağlanılıyor… || Connecting to the server…
Kullanıcı adı ve parola girin. || Enter a username and password.
Sayfa yüklenemedi || Could not load the page
Giriş yapılıyor… || Signing in…
Parolayı göster || Show password
Parolayı gizle || Hide password
İçeriğe geç || Skip to content
Menüyü kapat || Close menu
Bu süzgeçlere uyan stok yok. Aramayı temizleyin veya başka bir depo seçin. || No stock matches these filters. Clear the search or select another warehouse.
Bu süzgeçlere uyan hareket yok. Tarih aralığını genişletin veya süzgeçleri temizleyin. || No movements match these filters. Broaden the date range or clear the filters.
Eşleşen ürün yok. Aramayı temizleyin veya başka bir kategori seçin. || No products match. Clear the search or select another category.
Dosya kaydedilemedi. Dosya Excel'de açıksa kapatın veya yazma izniniz olan başka bir klasör seçin. || Could not save the file. Close it if it is open in Excel, or choose a folder you can write to.
Windows paketi || Windows package
Geliştirici || Developer
Geliştirme sürümü || Development build
Etkin || Active
Lisans sahibi || License holder
Cihaz kodu || Device code
Kontrol ediliyor… || Checking…
Lisans ve cihaz || License and device
Cihaz kodunu kopyala || Copy device code
Cihaz kodu panoya kopyalandı || Device code copied to clipboard
Destek araçları || Support tools
Veritabanı şeması || Database schema
Klasör ayarlanmamış || Folder not configured
Klasöre ulaşılamıyor || Folder unavailable
Ağ bağlantısını ve güncelleme klasörüne okuma izninizi kontrol edin. || Check your network connection and read permissions for the update folder.
Yeni sürüm var || Update available
Yeni sürüm bulunamadı || No newer version found
Etkinleştirme gerekiyor || Activation required
SKT yok · SKT'siz || No expiry date
SKT var || Expiry tracked
SKT'siz || No expiry date
SKT takibi || Expiry tracking
Girilen son kullanma tarihi geçmiş. || The entered expiry date has passed.
Excel tüm eşleşmeleri içerir || Excel includes all matching rows
Güncellemeyi sunucu bilgisayardaki masaüstü uygulamasından başlatın. || Start the update from the desktop app on the server computer.
Tarih gir || Enter date
— tarih partide girilir || — Enter the date on the lot
Arama ve depo süzgecine uyan tüm stok satırlarını aktarır || Export all stock rows matching the search and warehouse filter
Süzgeçlere uyan tüm hareketleri aktarır || Export all movements matching the filters
Son 30 güne ve tüm kullanıcılara dön || Reset to the last 30 days and all users
Süzgeçleri temizle || Clear filters
Açık sayfada ara || Search the current page
Windows cihaz koruması kullanılamıyor; etkinleştirme güvenli biçimde kaydedilemedi. || Windows device protection is unavailable. Activation could not be saved securely.
Yeni parola || New password
Yeni parola (tekrar) || New password (again)
QR ile hızlı yerleştirme ve çıkış || Fast putaway and issue with QR
Ana depo ve küçük depo transferi || Main warehouse and line-side store transfers
Kritik stok uyarıları ve öneriler || Critical stock alerts and suggestions
Rol bazlı yetki ve işlem geçmişi || Role-based permissions and operation history
Parola || Password
Parola (tekrar) || Password (again)
Yönetici hesabı oluştur || Create administrator account
Giriş yap || Sign in
Parolanızı değiştirin || Change your password
İlk kurulum || First setup
Tekrar hoş geldiniz || Welcome back
Yönetici hesabınızı oluşturun || Create your administrator account
Devam etmek için hesabınızla giriş yapın || Sign in with your account to continue
Parola tekrar || Password again
Devam etmek için yeni bir parola belirlemelisiniz. || You must set a new password to continue.
Yeni parolalar eşleşmiyor || The new passwords do not match
Parolalar eşleşmiyor || Passwords do not match
Ocak || January
Şubat || February
Mart || March
Nisan || April
Mayıs || May
Haziran || June
Temmuz || July
Ağustos || August
Eylül || September
Ekim || October
Kasım || November
Aralık || December
Adresler || Locations
Makineler || Machines
Depo işlemleri || Warehouse operations
Saha işlemleri || Field operations
Parça stokları || Stock by part
Önceki sayfa || Previous page
Sonraki sayfa || Next page
Parça adına göre ara… || Search by part name…
Parça adı, stok veya IFS kodu ara… || Search by part name, stock code or IFS code…
Parça, stok kodu veya IFS ara… || Search part, stock code or IFS…
Kart alanları || Card fields
Stok filtresi || Stock filter
Depo filtresi || Warehouse filter
Mobil kısayollar || Mobile shortcuts
Saha || Field
Gelişmiş filtreler || Advanced filters
Tüm markalar || All brands
Fotoğraf durumu || Photo status
Fotoğraf kaydı var || Has a photo record
Fotoğraf kaydı yok || No photo record
Ana depo en az || Main store minimum
Küçük depo en az || Line-side store minimum
Ana depoda stok var || In stock in the main store
Küçük depoda stok var || In stock in the line-side store
İki depoda da stok var || In stock in both stores
İki depoda da stok yok || Out of stock in both stores
Ana depo: çoktan aza || Main store: highest quantity first
Küçük depo: çoktan aza || Line-side store: highest quantity first
Parça adına göre || By part name
Parça stokları güncellenemedi. Son yüklenen miktarlar gösteriliyor. || Stock by part could not be refreshed. Showing the last loaded quantities.
Parça adı || Part name
Parça kodu || Part code
Aramaya uyan parça yok. || No matching parts.
Depo akışı || Warehouse flow
Mal geldi ile ürünü kabul edin. Rafa koy ile ana depodaki rafa yerleştirin. Küçük depoya gönder ile depolar arasında taşıyın. Adres transferi ile raflar arasında birden çok kalem taşıyabilirsiniz. || Use Goods arrived to receive the product. Use Put on shelf to put it away in the main warehouse. Use Send to line-side store to move it between warehouses. Address transfer can move multiple items between shelves.
Parçayı alana vermek, kullanılanı kaydetmek ve artanı iade etmek için Alana ver sayfasını açın. || Open Give to area to issue a part, record consumption or return unused stock.
Stok kontrolü || Stock control
Soldaki listede ürün adı, stok kodu, marka veya üretici kodu arayın. Kategori ve Marka filtrelerinde birden çok değer seçebilirsiniz. Ürünü tıklayın veya sağdaki kutuda parti etiketini okutun. || Search the left-hand list by product name, stock code, brand or manufacturer code. You can select more than one category or brand. Click the product or scan the lot label in the box on the right.
İade adresi || Return location
Küçük depoya dönen parça ortak stok alanına eklenir. Ana depoya dönen parçayı giriş alanından Rafa koy ile adresleyin. || Parts returned to the line-side store enter shared stock. Use Put on shelf for parts returned to receiving in the main warehouse.
Parça küçük depodan ekipman alanına geçer. Toplam stok korunur. Ana depodaki parçayı önce İşlemler → Küçük depoya gönder ile taşıyın. || The part moves from the line-side store to the equipment area. Total stock stays the same. For parts in the main warehouse, use Operations → Send to line-side store first.
Artan parça küçük deponun ortak stok alanına veya ana deponun giriş alanına döner. || Unused parts return to the shared line-side stock or to receiving in the main warehouse.
Makineyi ve kullanılan miktarı kaydedin. Bu miktar alandaki veya seçtiğiniz raftaki stoktan düşer. || Record the machine and quantity used. The quantity is deducted from the equipment area or selected shelf.
Ürün, stok kodu, marka veya model ara… || Search name, stock code, brand or model…
Ürünü seçin veya kategori ve markaya göre süzün. || Select a product or filter by category and brand.
Ürünü seçin. Ekipman alanı forma aktarılır. || Select a product to fill in the equipment area.
Tanımlar || Definitions
Sistem || System
Ekipman deposu || Equipment store
Klavye kısayolları || Keyboard shortcuts
Kullanım kılavuzu || User guide
Çıkış yap || Sign out
Genel arama (menü, işlem, rapor, ürün, adres) || Global search (menu, operation, report, product, location)
Menüdeki sayfalara geç || Go to menu pages
Sayfayı ve uyarıları yenile || Refresh page and alerts
Bu pencere || This window
Okutulan / seçilen kaydı aç, formu kaydet || Open the scanned / selected entry, save the form
Arama sonuçlarında gezin || Navigate search results
Aramayı / açılır pencereyi kapat || Close search / popup
Tabloda seçili satırları kopyala || Copy selected table rows
Açık / koyu tema || Light / dark theme
ürün giriş alanında adreslenmeyi bekliyor || products waiting in receiving for putaway
Ürün / parti QR içeriği || Product / lot QR content
İşlem QR’ı (ürün, parti ve miktar) || Operation QR (product, lot and quantity)
IFS kodu (yoksa stok kodu) || IFS code (stock code if missing)
Özel metin veya bağlantı || Custom text or link
Özel QR içeriği || Custom QR content
Barkod genişliği || Barcode width
Barkod yüksekliği || Barcode height
Barkod genişliği (mm) || Barcode width (mm)
Barkod yüksekliği (mm) || Barcode height (mm)
Barkod ölçülerinde 0 otomatik boyut demektir. || Set a barcode dimension to 0 to size it automatically.
Barkod yalnız parti kodunu içerir. Ölçüler, etikete sığacak şekilde ayarlanır. || The barcode contains the lot code only. Dimensions are adjusted to fit the label.
Özel QR metni depo işlemlerinde ürün veya parti olarak tanınmayabilir. || A custom QR may not be recognized as a product or lot in warehouse operations.
Ürün etiketi · Barkod için stoktaki partiyi seçin || Product label · Select an existing lot to print a barcode
Parti etiketi · Barkod parti kodunu içerir || Lot label · The barcode contains the lot code
Windows yazıcı sürücüsü || Windows printer driver
Geçersiz QR içeriği || Invalid QR content
Özel QR içeriği tek satır olmalı ve 160 baytı geçmemeli. || Custom QR content must be a single line of at most 160 bytes.
Parti barkodu etikete sığmıyor. Daha geniş bir etiket seçin. || The lot barcode does not fit. Choose a wider label.
Açık temaya geç || Switch to light theme
Koyu temaya geç || Switch to dark theme
Parolanız güncellendi || Your password was updated
Transfer et || Transfer
Sipariş listesi || Order list
Sayfa ve uyarılar güncellendi || Page and alerts refreshed
Yenilendi || Refreshed
Ana depoda kritik stok || Critical stock in main warehouse
Küçük depoda düşük stok || Low stock in line-side store
Ana depoda transfer edilecek stok yok; önce satın alma gerekli || No stock to transfer in the main warehouse; purchase first
Ayrıntıları gör || View details
Eksik raporunu aç || Open shortage report
kritik seviyede — satın alma gerekli || at critical level — purchase needed
uyarı seviyesinin altında || below warning level
Yedekler yalnız bu bilgisayarda; disk bozulursa veri kaybolur. Ağ klasörü veya USB seçin. || Backups are only on this computer; if the disk fails, data is lost. Choose a network folder or USB.
Yedek kopyası ayarlı değil || Backup copy not set up
İşlem yapılamadı || Operation failed
Dikkat || Attention
şimdi || now
{} dk önce || {} min ago
{} sa önce || {} h ago
Bildirimler || Notifications
Tümü okundu || Mark all read
Temizle || Clear
Bildirim ayarları || Notification settings
Bu bildirimi kaldır || Remove this notification
{} bildirim · bu oturumda || {} notifications · this session
Henüz bildirim yok || No notifications yet
İşlem sonuçları, stok uyarıları ve arka plan || Operation results, stock alerts and background
görevlerinin sonuçları burada listelenir. || task results are listed here.
BUGÜN || TODAY
DAHA ÖNCE || EARLIER
·  {} yeni || ·  {} new
Bir adresteki ürünleri tek işlemde başka adrese taşı · raf boşaltma, raf değişimi, depolar arası || Move all items at a location to another in one operation · emptying a shelf, changing shelves, between warehouses
{} satır {} → {} || {} rows {} → {}
1 · Kaynak adres ve taşınacaklar || 1 · Source location and items to move
Adresi seçin / okutun; taşınacak satırları işaretleyin, kısmi taşımada miktarı değiştirin || Select / scan the location; tick the rows to move, change the quantity for a partial move
Kaynak adres (ör. ANA:GIRIS, ANA:A1-1) || Source location (e.g. ANA:GIRIS, ANA:A1-1)
Tümünü seç || Select all
Hiçbiri || None
2 · Hedef adres || 2 · Target location
Hedef adres — kaynak adres listede yer almaz || Target location — the source is not listed
Not (isteğe bağlı): ör. raf A1 boşaltıldı || Note (optional): e.g. shelf A1 emptied
Taşı || Move
Adreste stok yok || No stock at location
Kaynak adresi seçin veya okutun || Select or scan the source location
· {} boşalacak || · {} will be emptied
{} taşındı || {} moved
Geri alındı: {} || Undone: {}
Taşınacak || To move
Kaynak adresi seçin veya adres QR'ını okutun. || Select the source location or scan its QR.
{} adresinde stok yok. || No stock at {}.
Taşınacak satırları işaretleyin (veya ürün etiketini okutun). || Tick the rows to move (or scan a product label).
Hedef adresi seçin. || Select the target location.
Stok zaten <b>{}</b> adresinde; aynı adrese ikinci kez adreslenemez. Başka bir hedef seçin. || Stock is already at <b>{}</b>; it cannot be put away to the same location again. Choose another target.
'{}' seçili ürünlerin tanımlı adresi değil (ya da raf değil). Listede yalnız seçili ürünlerin konabileceği raflar var. || '{}' is not an assigned location of the selected products (or not a shelf). The list only has shelves where the selected products can go.
{} → <b>{}</b>: {} satır taşınacak || {} → <b>{}</b>: {} rows will be moved
· {} kısmi (alt parti oluşur, etiket basılır) || · {} partial (a sub-lot is created, a label printed)
{} / {} satır seçili || {} / {} rows selected
Bu sayfada adres, parti kodu veya ürün / parti etiketi okutun || Scan a location, lot code or product / lot label on this page
{} alt parti oluştu: etiketleri basıp kutulara yapıştırın || {} sub-lots created: print the labels and stick them on the boxes
{}   ({} kalem) || {}   ({} items)
{}   (boş) || {}   (empty)
· {} tam || · {} full
{} partisi rafta / girişte yok || Lot {} is not on a shelf / in receiving
bu adreste yok ({}) || not at this location ({})
Taşınamadı || Could not move
Geri alınamadı || Could not undo
ana → küçük || main → line-side
küçük → ana || line-side → main
QR okunamadı || QR could not be read
{} listede yok || {} is not in the list
{} partisi {} adresinde; seçili kaynak {}. Önce bu adresin işini bitirin. || Lot {} is at {}; the selected source is {}. Finish this location first.
ADRES {} || LOCATION {}
(stoksuz adres kaynak olamaz) || (a location without stock cannot be the source)
kaynak seçilmedi || no source selected
Giriş || Sign-in
Hatalı giriş || Failed sign-in
Kullanıcı eklendi || User added
Kullanıcı değişti || User changed
Ürün kaydı || Product saved
Min/max önerisi || Min/max suggestion
Sayım onayı || Count approval
Sayım reddi || Count rejection
Geri yükleme || Restore
Yedek || Backup
Sıfırlama || Reset
Kullanıcı, ayar ve tanım değişiklikleri · silinemez, değiştirilemez || User, setting and definition changes · cannot be deleted or changed
Kullanıcı, işlem veya ayrıntı ara… || Search user, operation or detail…
7 gün || 7 days
30 gün || 30 days
1 yıl || 1 year
Tümü || All
Adresi sayın · küçük farklar hemen işlenir, büyük farklar onaya gider · döngüsel sayım planı || Count a location · small differences are applied immediately, large ones go for approval · cycle count plan
<b>{} satırda fark</b> ({}) || <b>Differences in {} rows</b> ({})
Stoklu raf yok || No shelves with stock
Onay bekleyen fark yok || No differences awaiting approval
Son 90 günde sayım yok || No counts in the last 90 days
Sayılan adres || Counted location
Adresi seçin / okutun. Ürün etiketi okutmak o satırın sayımını 1 kutu artırır. || Select / scan the location. Scanning a product label adds 1 box to that row's count.
Adres (ör. ANA:A1-1) — boş raflar da sayılabilir || Location (e.g. ANA:A1-1) — empty shelves can be counted too
Kör sayım (sistem miktarı gizli) || Blind count (system quantity hidden)
Satır ekle || Add row
Sayımı sıfırla || Reset count
Not (isteğe bağlı): ör. yıl sonu sayımı, hasarlı kutu bulundu || Note (optional): e.g. year-end count, damaged box found
Sayımı kaydet || Save count
Adreste sistemde stok yok — bulunan ürünü aşağıdan ekleyin || No system stock at the location — add found products below
Sayılacak adresi seçin veya okutun || Select or scan the location to count
Döngüsel sayım planı || Cycle count plan
Raflar kullanım sıklığına göre A (sık) · B · C (seyrek) sınıfında; süresi gelen raflar üstte. Çift tıklayınca rafı sayarsınız. || Shelves are classed A (frequent) · B · C (rare) by usage; shelves that are due are on top. Double-click to count a shelf.
Seçili rafı say || Count selected shelf
Onay bekleyen büyük farklar || Large differences awaiting approval
Stok onaylanana kadar değişmez. Onaylayan, sayan kişi olamaz. Sayımdan sonra stok değiştiyse fark uygulanmaz, raf yeniden sayılmalı olur. || Stock does not change until approved. The approver cannot be the counter. If stock changed after the count, the difference is not applied and the shelf is flagged for recount.
Karar notu (isteğe bağlı): ör. yeniden sayıldı, doğru || Decision note (optional): e.g. recounted, correct
Reddet || Reject
Onayla ve işle || Approve and apply
Sayım geçmişi || Count history
Son 90 gün || Last 90 days
Say || Count
Geçmiş || History
Operatörler her zaman kör sayar || Operators always count blind
Kapatılırsa sistem miktarı ve fark görünür || If off, system quantity and difference are shown
Sayılan || Counted
Fark || Difference
Bütün satırları yeniden 'sayılmadı' / sistem miktarı yap || Reset all rows to 'not counted' / system quantity
Adreste bulunan ama listede olmayan ürün (yalnız bu rafa tanımlı olanlar)… || Product found at the location but not in the list (only those assigned to this shelf)…
Önce adres seçin || Select a location first
Listeden bir ürün seçin || Choose a product from the list
Ürün adı veya stok kodu yazın, ya da barkod okutun || Type a product name or stock code, or scan a barcode
Ürün bulunamadı || Product not found
Önce sayılan adresi seçin || Select the counted location first
{} için yeni satır zaten var || A new row already exists for {}
Adres, parti kodu veya ürün / parti etiketi okutun || Scan a location, lot code or product / lot label
Sayılan adresi seçin veya adres QR'ını okutun. || Select the counted location or scan its QR.
Adreste sistemde stok yok. Rafta ürün bulduysanız aşağıdan satır ekleyin. || No system stock at the location. If you found products on the shelf, add rows below.
{} satır sayıldı ({}). Kaydedince küçük farklar hemen işlenir, büyük farklar onaya gider. || {} rows counted ({}). On save, small differences are applied immediately and large ones go for approval.
Sayılan miktarlar sistemle aynı — sayım farksız kaydedilir ({}). || Counted quantities match the system — the count is saved without differences ({}).
Sayılanları sisteme eşitle || Set counted to system
{} sayımı ({} satır) kaydedilsin mi? || Save count of {} ({} rows)?
{} sayımı kaydedildi (#{}): || Count of {} saved (#{}):
{} satırda büyük fark: stok, başka bir mühendis / yönetici onaylayınca değişecek (Sayım → Onay bekleyenler) || Large difference in {} rows: stock will change when another engineer / administrator approves (Counting → Pending approval)
{} yeni parti oluştu (bulunan ürün): Etiketler → Stoktaki partiler'den etiketini basın || {} new lots created (found products): print their labels from Labels → Lots in stock
Kalem || Items
Son sayım || Last count
Sonraki || Next
Son 90 gün sayım doğruluğu: %{} ({} satır) || Count accuracy in the last 90 days: {}% ({} rows)
Henüz sayım yok || No counts yet
Sayan || Counted by
Onay bekleyenler ({}) || Pending approval ({})
Onay bekleyenler || Pending approval
Listeden bir satır seçin || Select a row from the list
Sayımdan sonra bu stok değişmiş: fark uygulanmadı. Rafı yeniden sayın. || This stock changed after the count: the difference was not applied. Recount the shelf.
No || No.
Tür || Type
Farksız || No difference
Onayda || In approval
Yeniden say || Recount
— sayılmadı || — not counted
{} tanımlı bir adres değil || {} is not a defined location
{} bu adreste || {} at this location
Sayım kaydedilemedi || Count could not be saved
{} farksız || {} without difference
{} onay bekliyor || {} awaiting approval
Sayım #{} geri alındı || Count #{} undone
Karar verilemedi || Decision could not be saved
Fark onaylandı ve stoğa işlendi || Difference approved and applied to stock
Fark reddedildi (stok değişmedi) || Difference rejected (stock unchanged)
yeni (bulunan) || new (found)
{} partisi stokta yok || Lot {} is not in stock
birden çok partide; parti etiketini okutun || in several lots; scan the lot label
yok — aşağıdan satır ekleyin || not here — add a row below
{} düzeltildi || {} corrected
Kör || Blind
{} partisi kayıtlarda {} adresinde; önce bu sayımı bitirin. Parti bu rafta bulunduysa satır ekleyin. || Lot {} is recorded at {}; finish this count first. If the lot was found on this shelf, add a row.
Zamanı gelmedi || Not due
Hiç sayılmadı || Never counted
{} gün gecikti || {} days overdue
Bugün || Today
dış giriş || external in
çıkış || out
az önce || just now
{} gün önce || {} days ago
Merhaba, {} || Hello, {}
{} · depodaki güncel durum || {} · current warehouse status
Bekleyen işler — tıklayınca ilgili ekran açılır || Pending work — click to open the related screen
Giriş / çıkış trendi || In / out trend
Dışarıdan giren ve depodan çıkan adetler || Quantities received from outside and leaving the store
Kategori dağılımı || Category breakdown
Kullanılabilir stok || Available stock
Kritik stok uyarıları || Critical stock alerts
Min seviyesine yaklaşan ürünler || Products approaching min level
Transfer önerileri || Transfer suggestions
Küçük depo hedefinin altındakiler || Below line-side store target
En çok kullanılan parçalar || Most used parts
Son 30 gün, miktar || Last 30 days, quantity
Raf doluluk haritası || Shelf occupancy map
Göz bazında toplam adet || Total quantity per bay
Son hareketler || Recent movements
Depodaki canlı akış || Live warehouse feed
60 gündür hareket görmeyenler || No movement for 60 days
aktif kalem || active items
kullanılabilir || available
{} uyarıda || {} in warning
bugünkü işlem || operations today
30 gün · {} makine || 30 days · {} machines
Son 30 günde tüketime verilen kalem sayısı ve kullanıldığı makine sayısı || Items issued to consumption in the last 30 days and the number of machines used on
Ekipman alanına verilmiş, kullanım / iade bekleyen miktar || Quantity issued to equipment areas, awaiting use / return
Küçük depoda uyarı / kritik seviyedeki ürün sayısı || Products at warning / critical level in the line-side store
Küçük depoda {} / hedef {} · Ana depoda {} || Line-side {} / target {} · Main {}
Yenile || Refresh
Kalem sayısı || Items
Toplam adet || Total quantity
Kritik stok || Critical stock
Alanda || In area
Bugün işlem || Operations today
Depolara göre stok || Stock by warehouse
transfer gerekli || transfer needed
seviyeler yeterli || levels OK
kullanım bekliyor || awaiting use
alanda ürün yok || nothing in areas
kritik ürünün siparişi verilmedi || critical products not ordered
sipariş gecikti || orders overdue
ürün adreslenmeyi bekliyor || products awaiting putaway
ürün küçük depoya transfer bekliyor || products awaiting transfer to line-side store
parçanın değişimi gecikti || part replacements overdue
ürün alanda, kapatılmadı || products in areas, not closed
sayım farkı onay bekliyor || count differences awaiting approval
partinin son kullanma tarihi yaklaştı / geçti || lots near / past expiry
raf sayım bekliyor || shelves due for counting
✓ Bekleyen iş yok — giriş alanı boş, kritik / alan bekleyen ürün yok. || ✓ No pending work — receiving is empty, no critical / area items waiting.
hiç hareket yok || no movement ever
{} gündür || for {} days
90 gün || 90 days
Ana || Main
Küçük || Line-side
Tüm ürünler yeterli seviyede || All products at sufficient level
{} · {} · {} / min {} {} || {} · {} · {} / min {} {}
Küçük depo hedef seviyelerinde || Line-side store at target levels
{} {} çek || pull {} {}
Henüz hareket yok || No movements yet
Atıl stok bulunmuyor || No dead stock
Ana depoda yok || Not in main warehouse
Ürün (stok kodu + parti + miktar) ve adres QR etiketleri · A4 tabaka veya etiket yazıcısı || Product (stock code + lot + quantity) and location QR labels · A4 sheet or label printer
{} etiket PDF olarak kaydedildi || {} labels saved as PDF
1 · Ne basılacak? || 1 · What to print?
Birden fazla öğe seçebilirsin (Ctrl / Shift veya Tümünü seç) || You can select several items (Ctrl / Shift or Select all)
Stok kodu, ürün, parti veya adres ara… || Search stock code, product, lot or location…
2 · Etiket ve şablon || 2 · Label and template
Tasarla… || Design…
boş = partisiz || empty = no lot
Etikete yazılacak parti kodu. Varsayılan: sıradaki otomatik kod (YYAAGG-NN); tedarikçi lot no da yazılabilir. Kabul edilmiş stok için 'Stoktaki partiler'i kullanın. || Lot code printed on the label. Default: the next automatic code (YYMMDD-NN); a supplier lot no. can also be entered. For received stock use 'Lots in stock'.
— (miktarsız) || — (no quantity)
Etiketteki miktar. Okutulunca işlem miktarına yazılır. || Quantity on the label. Filled into the operation quantity when scanned.
Her öğe için kaç etiket basılacak (ör. 3 kutu → 3) || How many labels per item (e.g. 3 boxes → 3)
Yarım kullanılmış A4 tabakada ilk kaç etiket boş geçilsin || How many labels to skip on a partly used A4 sheet
Yazdır || Print
Son baskılar || Recent prints
Tam sayı ile sayılan ürünlerde küsuratlı miktar olmaz: {} || Products counted in whole numbers cannot have fractional quantities: {}
A4 · {} etiket/sayfa || A4 · {} labels/page
etiket yazıcısı · {}×{} mm || label printer · {}×{} mm
Etiket basıldı || Label printed
Stok kodu, parti veya adres ara… || Search stock code, lot or location…
Her etiket kaç kez basılsın (1 = geçmişteki gibi) || How many times to print each label (1 = as before)
Tekrar bas || Reprint
Ölçü, yerleşim, QR boyutu ve gösterilecek bilgileri ayarla || Set size, layout, QR size and shown fields
Etiketteki miktar || Quantity on label
Kopya || Copies
Tabakada boş geç || Skip on sheet
Baskı geçmişi: yırtılan / kaybolan etiketi aynen tekrar bas || Print history: reprint a torn / lost label exactly
Etiket şablonu kaydedildi || Label template saved
{} öğe || {} items
{} etiket · {} sayfa  ({}) || {} labels · {} pages  ({})
Şablon: {} || Template: {}
Önce soldan basılacak öğeleri seç || First select the items to print on the left
Etiket basılamadı || Label could not be printed
Yazıcıya ulaşılamadı: {} || Printer not reachable: {}
{} etiket yazıcıya gönderildi || {} labels sent to the printer
Yırtılan, kaybolan veya okunmayan etiketleri aynı içerikle (aynı QR) tekrar basın. Tek satır seçip yalnız belirli etiketleri de basabilirsiniz. || Reprint torn, lost or unreadable labels with the same content (same QR). You can also select a single row to print only certain labels.
Şablon || Template
Çıktı || Output
Adet || Qty
İçerik || Content
Henüz etiket basılmamış || No labels printed yet
Eşleşen baskı yok || No matching prints
Tekrar basmak için bir baskı seçin. || Select a print to reprint.
'{}' şablonu artık yok; '{}' ile basılacak || Template '{}' no longer exists; '{}' will be used
Şablon değişti || Template changed
Ürün etiketi || Product label
Stoktaki partiler || Lots in stock
Adres etiketleri || Location labels
QR içeriği: {} || QR content: {}
Örnek önizleme — soldan öğe seçin || Sample preview — select items on the left
{} / {} gösteriliyor — aramayı daraltın || Showing {} / {} — narrow the search
Raf adresleri (A1-1, B2-3…) ve özel alanlar || Shelf addresses (A1-1, B2-3…) and special areas
Tek adres ekle || Add single location
Biçim: DEPO:ADRES || Format: WAREHOUSE:ADDRESS
Ekle || Add
Toplu adres üret || Generate locations in bulk
Raf harfi × bölme × kat || Rack letter × bay × level
Raf harfleri || Rack letters
Bölme sayısı || Bays
Kat sayısı || Levels
Adresleri üret || Generate locations
{} adres: {} … {} || {} locations: {} … {}
Adres eklendi ({}) || Location added ({})
{} yeni adres oluşturuldu || {} new locations created
Ürün çeşidi || Product variety
{} adresi zaten kayıtlı || Location {} is already registered
En az bir raf harfi gir || Enter at least one rack letter
Makine / hat listesi · makineye uyan parçalar · değişim sıklığı || Machine / line list · parts that fit each machine · replacement frequency
Makine yok — 'Yeni makine' ile ekleyin || No machines — add one with 'New machine'
örn. Pres 3, Hat 1 konveyör || e.g. Press 3, Line 1 conveyor
Bölüm / hat (isteğe bağlı), örn. Montaj, Paketleme || Department / line (optional), e.g. Assembly, Packaging
Not (isteğe bağlı): seri no, konum… || Note (optional): serial no., position…
Kullanımda (pasif makine kullanım kaydında seçilemez) || In use (an inactive machine cannot be chosen in usage records)
Makine adı * || Machine name *
Bölüm / hat || Department / line
Makine / hat listesi || Machine / line list
Kullanım kayıtlarında makine yalnız bu listeden seçilir || In usage records the machine is chosen only from this list
Makine veya bölüm ara… || Search machine or department…
Makineye uyan parçalar || Parts that fit the machine
Elle eklenir; bir parça makineye verildikçe de öğrenilir || Added manually; also learned as parts are issued to the machine
Soldan bir makine seçin || Select a machine on the left
Makineye uyan parça ekle (stok kodu / ad)… || Add a fitting part (stock code / name)…
Ort. aralık: iki değişim arası ortalama gün (en az iki değişim gerekir). Raporlar → Değişim sıklığı'nda gecikmiş / yaklaşan değişimler listelenir. || Avg. interval: average days between two replacements (at least two needed). Overdue / upcoming replacements are listed in Reports → Replacement frequency.
Bu makineye henüz parça bağlanmadı || No parts linked to this machine yet
Parça makineye bağlandı || Part linked to the machine
Parça makineden çıkarıldı || Part removed from the machine
Makineyi düzenle || Edit machine
Etiket bilgileri || Nameplate details
Takip || Tracking
Makineyi kaldır || Remove machine
Önce aktif bir makine seçin || Select an active machine first
{} aktif listeden kaldırılsın mı? Geçmiş kayıtları korunur. || Remove {} from the active list? Its history will be preserved.
Makine pasife alındı || Machine deactivated
Yeni makine / hat || New machine / line
Ad değiştirilirse eski kayıtlardaki ad değişmez; raporlarda iki ayrı ad görünür. || If the name changes, old records keep the old name; reports will show two names.
Bölüm || Department
Parça || Part
Yeni makine || New machine
Düzenle || Edit
Son değişim || Last replaced
Ort. aralık || Avg. interval
Kaynak || Source
Çıkar || Remove
Makine eklendi || Machine added
Önce bir makine seçin || Select a machine first
Makine güncellendi || Machine updated
Makine ve listeden bir parça seçin || Select a machine and a part from the list
Çıkarılacak parçayı seçin || Select the part to remove
kullanımdan || from usage
Kullanımda || In use
Her stok değişikliği kayıt altındadır; hareketler silinemez, düzeltme ve geri alma yeni kayıt olarak yazılır || Every stock change is recorded; movements cannot be deleted, corrections and reversals are written as new entries
Stok kodu, parti, ürün, adres, referans ara… || Search stock code, lot, product, location, reference…
Tüm işlemler || All operations
{} kayıt || {} records
Hareket silinmez, ters yönü yazılır || The movement is not deleted; its reverse is written
Yalnızca kendi bugünkü işlemlerinizi geri alabilirsiniz || You can only undo your own operations from today
Seçili işlemi iptal et / geri al || Cancel / undo selected operation
Önce bir hareket seç || Select a movement first
Hareketler kaydedildi || Movements saved
Tüm kullanıcılar || All users
· geri alındı || · undone
Tedarikçiden yeni ürün geldiğinde. Ürün depo giriş alanına girer (parti kodu yok); sağdaki giriş etiketini basıp kutuya yapıştırın. Rafa koymak için sonra Adresleme. || When new goods arrive from a supplier. The product enters the receiving area (no lot code); print the receiving label on the right and stick it on the box. Then use Putaway to shelve it.
Giriş alanındaki ürünü rafa koyarken. Giriş etiketini okutun, rafı seçin / okutun: miktar girişten düşer, rafa parti koduyla girer; sağdaki raf etiketini basın. || When shelving a product from receiving. Scan the receiving label, choose / scan the shelf: the quantity leaves receiving and enters the shelf with a lot code; print the shelf label on the right.
Akışın 3. adımı: ana depodaki ürünü küçük depoya gönderin (alana yalnızca küçük depodan verilir). Küçük depodan ana depoya geri almak veya rafını değiştirmek için de kullanılır. Tek adımda tamamlanır. || Step 3 of the flow: send the product from the main warehouse to the line-side store (items are issued to an area only from the line-side store). Also used to bring it back to the main warehouse or to change its shelf. Completed in one step.
Ürün makineye / hatta / ekipman alanına verilirken. Henüz tüketilmiş sayılmaz. || When a product is handed to a machine / line / equipment area. Not counted as consumed yet.
Alandaki iş bitince: kullanılanı düşmek ve artanı depoya geri almak için. || When the job in the area is done: deduct what was used and return the rest.
Ürün üretimde / bakımda tüketildiğinde (alana vermeden doğrudan). || When a product is consumed in production / maintenance (directly, not via an area).
Depodan çıkmış ama kullanılmadan geri getirilen ürün için. || For a product that left the store but came back unused.
Sayımda rafta sistemdekinden farklı miktar bulunduğunda. Rafta saydığınız miktarı yazın. || When a count finds a different quantity on the shelf than in the system. Enter what you counted.
Mal kabulden iadeye tüm depo hareketleri · QR etiketi okutarak da çalışır || All warehouse movements from receipt to return · also works by scanning QR labels
Gelen ürünü depo giriş alanına al (parti kodu yok); sonra Adresleme ile rafa koy || Take incoming goods into receiving (no lot code); then shelve with Putaway
Gelen miktar || Received quantity
Giriş alanındaki ürünü rafa yerleştir; miktar girişten düşer, parti kodu burada verilir || Shelve a product from receiving; the quantity leaves receiving and the lot code is given here
Yerleştirilen miktar || Put-away quantity
Taşı / transfer || Move / transfer
Ürünü ana depodan küçük depoya gönder; gerekirse küçük depodan ana depoya geri al veya aynı depoda rafını değiştir || Send the product from the main warehouse to the line-side store; if needed bring it back to the main warehouse or change its shelf within a warehouse
Taşınan miktar || Moved quantity
Ürün depodan çıkar ve tüketilmiş sayılır (üretim / bakım) || The product leaves the store and counts as consumed (production / maintenance)
Çıkış miktarı || Issue quantity
Ürünü makine / hat / ekipman alanına ver; iş bitince 'Alandan geri al' ile kapatılır || Hand the product to a machine / line / equipment area; close it with 'Return from area' when the job ends
Verilen miktar || Issued quantity
Alanda kullanılanı düş, artanı depoya geri al || Deduct what was used in the area, return the rest
Kullanılan miktar || Used quantity
Tüketime verilmiş ama kullanılmamış ürünü depoya geri al || Return a product issued to consumption but not used
Dönen miktar || Returned quantity
Adreste saydığınız miktarı sisteme işle || Book the quantity you counted at the location
Sayılan miktar || Counted quantity
Depolar arası || Between warehouses
Okundu: {x} || Read: {x}
Web: telefon kamerasıyla QR okuma || Web: QR scanning with the phone camera
Kamera için güvenli bağlantı gerekli: bu cihaza sertifikayı bir kez kurun (giriş ekranındaki bağlantı ya da /ca) ve adresi https:// ile açın. || The camera needs a secure connection: install the certificate on this device once (the link on the sign-in screen or /ca) and open the address with https://.
Kameraya izin verilmedi. Adres çubuğundaki kilit / ayarlar simgesi → İzinler → Kamera → İzin ver, sonra yeniden deneyin. || Camera access was not allowed. Tap the lock / settings icon in the address bar → Permissions → Camera → Allow, then try again.
Bu cihazda kullanılabilir kamera bulunamadı. || No usable camera was found on this device.
Kamera başka bir uygulamada açık; o uygulamayı kapatıp yeniden deneyin. || The camera is in use by another app; close that app and try again.
Kamera açılamadı. || The camera could not be opened.
Etiket bas || Print label
Seçili ekipmana küçük QR etiketi; içeriği Etiketler sayfasında seçilir || A small QR label for the selected equipment; its content is chosen on the Labels page
Etiket yazıcıya gönderildi · {} || Label sent to the printer · {}
Etiket basılamadı: {} || The label could not be printed: {}
Kalibrasyon {} || Calibration {}
Para birimi || Currency
Birim fiyat, stok değeri ve kullanım maliyeti bu para biriminde gösterilir. Tutarlar çevrilmez: fiyatları bu para biriminde girin. || Unit price, stock value and usage cost are shown in this currency. Amounts are not converted: enter prices in this currency.
Türk lirası (₺) || Turkish lira (₺)
ABD doları ($) || US dollar ($)
Euro (€) || Euro (€)
Para birimi: {} || Currency: {}
Bilinmeyen para birimi: {} || Unknown currency: {}
Metin (listeden) || Text (from a list)
Makine ve ekipmanda seçilenler || Picked for machines and equipment
Ürün formunda seçilenler || Picked in the product form
Kategoriler ve teknik özellikler || Categories and technical properties
Sarf malzeme türleri || Consumable types
Teknik değer seçenekleri || Technical value options
Makine etiketi (plaka) özellikleri || Machine nameplate properties
Ekipman türü, kişi ve yer || Equipment type, person and place
Kontrol ve düzeltme || Check and correct
Eksik ürün bilgileri || Missing product data
Benzer yazımları birleştir || Merge similar spellings
Kimde · nerede || Who has it · where
Ekipman || Equipment
EKİPMAN || EQUIPMENT
Kimde ne var, nerede ne var · etiket kodu, tarihler, kalibrasyon, fotoğraf (yalnız bilgi, stoğu etkilemez) || Who has what, what is where · label code, dates, calibration, photo (information only, does not affect stock)
Kimde ne var || Who has what
Nerede ne var || What is where
Kalibrasyon || Calibration
Ekipman listesi || Equipment list
Etiketi okutun ya da arayın; çift tıklayınca düzenlenir || Scan the label or search; double-click to edit
Etiketi okutun ya da arayın || Scan the label or search
Kod, ad, seri no, model ara… || Search code, name, serial no, model…
Tüm kişiler || All people
Tüm yerler || All places
Tüm türler || All types
Hurdalar || Scrapped
Hurdaya ayrılanları da göster || Also show scrapped ones
{} kayıt · {} adet || {} records · {} pcs
{} tanesi kişilerde || {} with people
{} arızalı / bakımda || {} faulty / in maintenance
kalibrasyonu geçen {} || calibration overdue {}
kalibrasyonu yaklaşan {} || calibration due soon {}
{n} kayıt · {p} adet · {w} tanesi kişilerde || {n} records · {p} pcs · {w} with people
{n} arızalı / bakımda || {n} faulty / in maintenance
kalibrasyonu geçen {n} || calibration overdue {n}
kalibrasyonu yaklaşan {n} || calibration due soon {n}
{n} gün geçti || {n} days overdue
{} gün geçti || {} days overdue
{n} gün || {n} days
Kod || Code
Kimde || Who has it
Arızalı || Faulty
Bakımda || In maintenance
Hurda || Scrapped
Yeni ekipman || New equipment
Bilgiler, fotoğraflar ve geçmiş || Information, photos and history
Soldan bir ekipman seçin || Select equipment on the left
Değişiklik || Change
Alış / teslim || Bought / handed over
Son kalibrasyon || Last calibration
Sonraki kalibrasyon || Next calibration
Sertifika no || Certificate no
Ekipman yok — 'Yeni ekipman' ile ekleyin || No equipment — add it with 'New equipment'
Ekipman yok — masaüstünde Ekipman sayfasından eklenir || No equipment — it is added on the desktop Equipment page
Bu süzgece uyan ekipman yok || No equipment matches this filter
Kayıtlar masaüstünde düzenlenir || Records are edited on the desktop
Ekipman eklendi || Equipment added
Ekipman güncellendi || Equipment updated
Önce bir ekipman seçin || Select equipment first
Ekipmanı düzenle || Edit equipment
Etiket kodu || Label code
Boş bırakılırsa verilir, örn. EKP-0012 || Assigned when left empty, e.g. EKP-0012
Ekipmanın üzerindeki etiketin kodu; okutunca bu kayıt bulunur || The code on the equipment's label; scanning it finds this record
örn. Dijital kumpas 150 mm, Alyan seti, Falçata || e.g. Digital caliper 150 mm, Hex key set, Utility knife
Kalibrasyon sertifika no || Calibration certificate no
— kimsede değil — || — nobody —
Kullanıcılar ve eklenen kişiler; + ile listeye yeni ad eklenir || Users and added people; + adds a new name to the list
Depo, atölye, hat / makine; + ile yeni yer eklenir || Store, workshop, line / machine; + adds a new place
Alındığı / teslim edildiği tarih || Date bought / handed over
Son kalibrasyon tarihi || Last calibration date
Bu tarih yaklaşınca zil uyarır || The bell warns when this date is near
Kalibrasyonu var || Has calibration
Kimde / nerede || Who / where
Yapıldığı tarih || Done on
Sonraki tarih || Next date
+6 ay || +6 months
+1 yıl || +1 year
Son kalibrasyondan itibaren || From the last calibration
Fotoğraf {} || Photo {}
Ekipman fotoğrafı || Equipment photo
Ekipman bulunamadı || Equipment not found
Bilinmeyen ekipman alanı: {} || Unknown equipment field: {}
'{}' kodu başka bir ekipmanda ({}) || Code '{}' is on another equipment ({})
Ekipman adı boş olamaz || The equipment name cannot be empty
Adet bir sayı olmalı || The quantity must be a number
Adet en az 1 olmalı || The quantity must be at least 1
Sonraki kalibrasyon tarihi son kalibrasyondan önce olamaz || The next calibration date cannot be before the last calibration
En fazla {} fotoğraf eklenebilir || At most {} photos can be added
Kayıt oluşturuldu || Record created
Fotoğraflar güncellendi || Photos updated
Kimde: {} → {} || Who has it: {} → {}
Nerede: {} → {} || Where: {} → {}
Durum: {} → {} || Status: {} → {}
Adet: {} → {} || Qty: {} → {}
Ad: {} → {} || Name: {} → {}
Tür: {} → {} || Type: {} → {}
Marka: {} → {} || Brand: {} → {}
Model: {} → {} || Model: {} → {}
Seri no: {} → {} || Serial no: {} → {}
Kod: {} → {} || Code: {} → {}
Not: {} → {} || Note: {} → {}
Alış / teslim: {} → {} || Bought / handed over: {} → {}
Son kalibrasyon: {} → {} || Last calibration: {} → {}
Sonraki kalibrasyon: {} → {} || Next calibration: {} → {}
Sertifika no: {} → {} || Certificate no: {} → {}
Depoda ve sahada kullanılan ekipmanın kaydı: ölçü aletleri, el aletleri, setler, forklift… Kimde ne var, nerede ne var tek bakışta görülür. Yalnız bilgi amaçlıdır; stoğu etkilemez. || A register of the equipment used in the store and on the floor: measuring instruments, hand tools, sets, forklifts… Who has what and what is where at a glance. Information only; it does not affect stock.
Her ekipman ayrı kayıttır: etiket kodu, tür, marka, model, seri no, adet, kimde, nerede, alış tarihi, fotoğraflar. Tür, kişi ve yer listeden seçilir; listede olmayan kişi ya da yer + ile eklenir. || Each piece of equipment is its own record: label code, type, brand, model, serial no, quantity, who has it, where, purchase date, photos. Type, person and place are picked from lists; a person or place not in the list is added with +.
Kalibrasyonu olan ekipmanda son ve sonraki kalibrasyon tarihi ile sertifika no tutulur. Sonraki tarih 30 gün kala ve geçince zil uyarır. || For equipment with calibration the last and next calibration dates and the certificate no are kept. The bell warns 30 days before the next date and when it has passed.
Bulmak || Finding
Etiketi arama kutusuna okutun ya da kod, ad, seri no yazın. Kimde ne var / Nerede ne var görünümünde kişi ya da yer seçilir. Her değişiklik Geçmiş'te görünür. || Scan the label into the search box or type a code, name, serial no. In the Who has what / What is where view pick a person or a place. Every change is shown in History.
Ekipman listeleri || Equipment lists
Ekipman sayfasındaki Tür, Kimde ve Nerede listeleri. Kişilerde uygulamanın kullanıcıları hazır gelir; uygulamaya girmeyen kişiler buradan ya da ekipman penceresindeki + ile eklenir. || The Type, Who has it and Where lists of the Equipment page. People include the app's users; people who do not use the app are added here or with + in the equipment window.
Ekipman türleri || Equipment types
Kişiler || People
Yerler || Places
'{}' olan ekipman · {} || Equipment with '{}' · {}
Ekipman türü || Equipment type
Kişi || Person
Ekipman yeri || Equipment place
Ölçü aleti || Measuring instrument
El aleti || Hand tool
Alet seti || Tool set
Elektrikli el aleti || Power tool
Kaldırma / taşıma || Lifting / handling
Kaynak / kesme || Welding / cutting
İş güvenliği || Work safety
Bilgisayar / terminal || Computer / terminal
Temizlik ekipmanı || Cleaning equipment
Bakım atölyesi || Maintenance workshop
Alet arabası || Tool trolley
ekipmanın kalibrasyonu yaklaştı / geçti || equipment calibration due / overdue
Ekipman kalibrasyonu geçti || Equipment calibration overdue
Ekipman kalibrasyonu yaklaşıyor || Equipment calibration due soon
Ekipmanı aç || Open equipment
— SKT yok || — no expiry
Kutuda son kullanma tarihi yoksa boş bırakın || Leave empty if the box has no expiry date
Geri getir || Bring back
Bir adresteki ürünleri toplu taşı || Move all products of a location at once
Rafta gördüğünüzü yazın; farkı yönetici onaylar || Enter what you see on the shelf; the manager approves differences
Ürün, parti ve adres etiketleri || Product, lot and location labels
Her stok değişikliği; silinmez, geri alma yeni kayıttır || Every stock change; nothing is deleted, an undo is a new record
Kullanım, eksikler, sayım farkları · Excel / PDF || Usage, shortages, count differences · Excel / PDF
İş emri için parça ayır || Reserve parts for a work order
Etiketi okutun, doğru adım kendiliğinden açılır || Scan the label, the right step opens by itself
{} açıldı · Parti {} · {} || {} opened · Lot {} · {}
{} açıldı ·  || {} opened · 
Mal geldi || Goods arrived
Rafa koy || Put on shelf
Küçük depoya gönder || Send to line-side store
Kullanılmayanı geri getir || Bring back unused
1 · Mal geldi || 1 · Goods arrived
2 · Rafa koy || 2 · Put on shelf
3 · Küçük depoya gönder || 3 · Send to line-side store
4 · Makine || 4 · Machine
Gelen ürünü giriş alanına al, parti etiketini bas || Take the incoming product into receiving, print its lot label
Giriş alanındaki ürünü rafına yerleştir || Put the product from receiving on its shelf
Ana depodan küçük depoya; geri alma, raf değiştirme || Main store to line-side store; back, or shelf change
Kullanılan parçayı stoktan düş (makinedeki veya raftaki) || Take the used part out of stock (at the machine or on the shelf)
Makinede kullanılmayan parçayı depoya geri al || Take a part not used at the machine back into the store
Bugün yapılacaklar || Today's work
Size düşen işler — tıklayın, ilgili ekran açılır || Your work — click to open the screen
Açık sayfalar || Open pages
Kullanıcının menüsünde görünen sayfalar. İşaretlenmeyen sayfa menüde çıkmaz ve açılamaz. Yönetici her sayfayı görür. || Pages in the user's menu. An unticked page is not shown and cannot be opened. Administrators see every page.
Rol varsayılanına dön || Back to the role default
{}: açık sayfalar {} || {}: open pages {}
rol varsayılanı || role default
Formlarda seçilen her şey burada tanımlanır || Everything picked in the forms is defined here
Kullanan ürünler || Products using it
Veri kalitesi <b>%{}</b> · {} üründen <b>{}</b> tanesi eksiksiz. || Data quality <b>{0}%</b> · <b>{2}</b> of {1} products complete.
teknik özellik sorulmaz || no technical properties asked
Listeler ve tanımlar || Lists and definitions
Ürün ve makine tanımlarında kullanılan her şey burada: kategoriler, markalar, tedarikçiler, değer listeleri · formlarda yalnızca bu listelerden seçilir || Everything used in product and machine definitions: categories, brands, suppliers, value lists · forms only pick from these lists
ÜRÜN TANIMLARI || PRODUCT DEFINITIONS
MAKİNELER || MACHINES
KONTROL || CHECKS
Kategoriler ve özellikler || Categories and properties
Ürün türleri ve her türün teknik özellikleri (ör. Rulman: İç çap mm, Dış çap mm, Sızdırmazlık). Ürün formundaki Kategori listesi ve teknik bilgi alanları buradan gelir. || Product types and the technical properties of each (e.g. Bearing: inner diameter mm, outer diameter mm, sealing). The product form's Category list and technical fields come from here.
Ürün formundaki Marka listesi. Yeni marka eklerken benzer yazımlar (büyük / küçük harf, Türkçe harf, boşluk, nokta farkı) kontrol edilir. || The product form's Brand list. New brands are checked for look-alike spellings (case, Turkish letters, spaces, dots).
Ürün formundaki Tedarikçi listesi; eksik / sipariş listesinde tedarikçiye göre gruplanır. || The product form's Supplier list; the shortage / order list is grouped by supplier.
Sürekli tüketilen malzeme türleri (kayış, bağlama plastiği, kimyasal…). Ürün formunda Sarf malzeme türü bu listeden seçilir; Ürünler'de Yalnız sarf süzgeci buna göredir. || Types of material used up all the time (belts, cable ties, chemicals…). The product form's Consumable type is picked from this list; the Products page's Consumables only filter uses it.
Metin türündeki teknik özelliklerin seçilebilir değerleri (ör. Malzeme: NBR, Viton). Önce özelliği seçin. Sayı türündeki özellikler (çap, gerilim…) listeye girmez. || Selectable values of text-type technical properties (e.g. Material: NBR, Viton). Pick the property first. Number-type properties (diameter, voltage…) are not listed.
Makine etiket bilgilerindeki özellik adları ve her özelliğin değer listesi (ör. Frekans: 50 Hz, 50/60 Hz). Makineler → makine penceresinde bu listeden seçilir. || Property names of machine nameplates and each property's value list (e.g. Frequency: 50 Hz, 50/60 Hz). Picked from this list in Machines → machine window.
Eksik veya hatalı ürün bilgileri. Bir kontrolü seçin, sağdaki ürüne çift tıklayıp formda tamamlayın. || Missing or wrong product data. Pick a check, double-click a product on the right and complete it in the form.
Yazım birleştirme || Merge spellings
Aynı şeyin farklı yazımları (ör. 'Festo' / 'FESTO A.Ş.'). Bir grubu seçip Birleştir deyin: kalacak yazımı seçersiniz, kullanan ürünler de güncellenir. || Different spellings of the same thing (e.g. 'Festo' / 'FESTO A.Ş.'). Pick a group and choose Merge: you pick the spelling to keep, the products using it are updated too.
Bir kategori seçin ya da yeni ekleyin || Pick a category or add a new one
Kod öneki || Code prefix
ör. Rulman, Pnömatik, Sensör || e.g. Bearing, Pneumatics, Sensor
ör. RLM (boşsa addan üretilir) || e.g. BRG (made from the name if empty)
Kod öneki: yeni ürünlerin stok kodu bu önekle başlar (ör. RLM-0001). Önek değişirse yalnız yeni ürünler etkilenir. || Code prefix: the stock code of new products starts with it (e.g. BRG-0001). Changing it affects new products only.
Bu kategorideki ürünlerin formunda sorulacak bilgiler. Metin: değer listeden seçilir (listeyi Teknik değerler bölümünde düzenlersiniz). Sayı: yalnız sayı girilir, birim sabittir (ör. İç çap · Sayı · mm). || What the form asks for products in this category. Text: the value is picked from a list (edited under Technical values). Number: only a number is entered, the unit is fixed (e.g. Inner diameter · Number · mm).
Özellik || Property
birim || unit
Özellik ekle || Add property
Özellik adı (ör. İç çap, Malzeme) || Property name (e.g. Inner diameter, Material)
Özelliği kaldır || Remove property
Metin (listeden seçilir) || Text (picked from a list)
Sayı (birimli) || Number (with unit)
Ürün formunda: {} || In the product form: {}
Ürün formunda: teknik özellik sorulmaz || In the product form: no technical properties asked
{} (sayı) || {} (number)
Kategoriyi sil || Delete category
'{}' silinsin mi? || Delete '{}'?
Aynı özellik iki kez yazılmış || The same property is written twice
Kategori silindi || Category deleted
Liste || List
aynı cihazdan yeniden giriş || signed in again on the same device
Başka yerde açık || Open elsewhere
Bu kullanıcı şu anda başka bir yerde açık: {} (son etkinlik {}). Kullanıcı aynı anda yalnız bir yerden girebilir. || This user is open elsewhere right now: {} (last activity {}). A user can be signed in from one place at a time.
Diğer oturum kapatılıp buradan girilsin mi? (Oradaki kaydedilmemiş işlem kaybolur.) || Close the other session and sign in here? (Unsaved work there is lost.)
Kapat ve gir || Close and sign in
Oturumunuz kapatıldı: {}. Kullanıcı aynı anda yalnız bir yerden girebilir. || Your session was closed: {}. A user can be signed in from one place at a time.
başka bir yerden giriş yapıldı || signed in from another place
{} girişiyle kapatıldı || closed by a {} sign-in
süresi doldu || expired
Masaüstü || Desktop
Küçük depoya transfer önerileri || Transfer suggestions for the line-side store
Küçük depoya transfer önerileri · {} || Transfer suggestions for the line-side store · {}
Küçük depo hedefinin altındakiler · Çek'e basınca form dolar, raf kendiliğinden seçilir || Below the line-side target · Pull fills the form, the shelf is selected automatically
Küçük depoda {} / hedef {} · Ana depoda {} {} || Line-side {} / target {} · Main store {} {}
+{} ürün daha · Raporlar → Eksik / sipariş listesi || +{} more products · Reports → Shortage / order list
Açıklama (zorunlu): neden pasife alınıyor? || Explanation (required): why is it being deactivated?
{} bu ürünün {} tanımlı adresi olur; sonraki transferler yalnız buraya. || {} becomes this product's {} assigned location; later transfers go only there.
(önerilen boş raf) || (suggested free shelf)
küçük depo || line-side store
ana depo || main store
Raf ara (ör. A4, Z1-2) || Search shelves (e.g. A4, Z1-2)
Aramaya uyan raf yok || No shelf matches the search
Güvenli bağlantı — sertifika || Secure connection — certificate
Tarayıcı 'bağlantınız gizli değil' diyorsa bu cihaza Depo Yönetimi'nin yerel sertifikasını bir kez kurun. Sertifika yalnız bu ağdaki adreslerde geçerlidir; internet sitelerinde kullanılamaz. || If the browser says 'your connection isn't private', install Warehouse Management's local certificate on this device once. It is valid only for addresses on this network and cannot be used for internet sites.
Profili indir || Download the profile
Sertifikayı indir || Download the certificate
Profili indir'e dokunun ve İzin ver deyin (Safari ile açın; Chrome indirmez). || Tap Download the profile and choose Allow (use Safari; Chrome does not download profiles).
Ayarlar → Profil indirildi → Yükle (cihaz parolası istenir). || Settings → Profile Downloaded → Install (the device passcode is asked).
Ayarlar → Genel → Hakkında → Sertifika Güven Ayarları → bu sertifikanın anahtarını açın. || Settings → General → About → Certificate Trust Settings → turn this certificate on.
Safari'yi kapatıp web arayüzü adresini yeniden açın. || Close Safari and open the web UI address again.
Sertifikayı indir'e dokunun. || Tap Download the certificate.
Ayarlar → Güvenlik → Şifreleme ve kimlik bilgileri → Sertifika yükle → CA sertifikası → indirilen dosya. || Settings → Security → Encryption & credentials → Install a certificate → CA certificate → the downloaded file.
Chrome'u kapatıp adresi yeniden açın. || Close Chrome and open the address again.
Sunucunun çalıştığı bilgisayarda: Web sunucusu sayfasında Bu bilgisayara güven düğmesi yeterli. || On the computer running the server: the Trust this computer button on the Web server page is enough.
Başka bir bilgisayarda: dosyayı açın → Sertifikayı yükle → Geçerli kullanıcı → Tüm sertifikaları aşağıdaki depolamada sakla → Güvenilen Kök Sertifika Yetkilileri. || On another computer: open the file → Install Certificate → Current User → Place all certificates in the following store → Trusted Root Certification Authorities.
Tarayıcıyı kapatıp adresi yeniden açın. || Close the browser and open the address again.
Dosyayı açın: Anahtar Zinciri Erişimi açılır, sertifika Giriş anahtar zincirine eklenir. || Open the file: Keychain Access opens and adds the certificate to the login keychain.
Sertifikaya çift tıklayın → Güven → Bu sertifikayı kullanırken: Her Zaman Güven. || Double-click the certificate → Trust → When using this certificate: Always Trust.
Giriş sayfasına dön || Back to sign-in
Tarayıcı 'bağlantı gizli değil' mi diyor? Bu cihaza sertifikayı kurun || Browser says 'connection isn't private'? Install the certificate on this device
Bu bilgisayara güven || Trust this computer
Yerel sertifikayı bu Windows kullanıcısının güvenilen kök sertifikalarına ekler: bu bilgisayarın tarayıcıları artık 'bağlantı gizli değil' demez. || Adds the local certificate to this Windows user's trusted root certificates: browsers on this computer no longer say 'connection isn't private'.
Telefonda uyarı çıkmaması için cihaz başına bir kez: || So phones show no warning, once per device:
iPhone profili, Android / Windows / Mac dosyası. || iPhone profile, Android / Windows / Mac file.
Önce web sunucusunu bir kez başlatın (sertifika ilk açılışta üretilir) || Start the web server once first (the certificate is made on the first start)
Yalnız Windows'ta: diğer sistemlerde /ca sayfasındaki adımları izleyin || Windows only: on other systems follow the steps on the /ca page
Sertifika bu bilgisayara eklendi — tarayıcıyı kapatıp yeniden açın || Certificate added to this computer — close and reopen the browser
Sertifika eklenmedi (onay verilmedi ya da Windows izin vermedi) || Certificate not added (not confirmed, or Windows did not allow it)
Sayım #{} {}: {} fark işlendi || Count #{} {}: {} differences applied
Sayım #{} {} yeniden saydırıldı || Count #{} {} sent for recount
Sayım #{} sonrası stok değişti || Stock changed after count #{}
Yeniden sayım (#{}) || Recount (#{})
{} satır stok değiştiği için işlenmedi || {} rows not applied because the stock changed
sayan {} || counted by {}
örnek veri yüklendi || sample data loaded
fabrika örnek verisi: {} kalem, {} gün || factory sample data: {} items, {} days
{} dk hareketsizlik: oturum kendiliğinden kapandı || {} min idle: session closed automatically
{}: değişim aralığı {} || {}: replacement interval {}
belirtilmedi || not set
{} gün || {} days
son kullanma: {} || expiry: {}
e-posta özeti: {} || email summary: {}
firma adı: {} || company name: {}
güncelleme klasörü: {} || update folder: {}
oturum zaman aşımı: {} dk || session timeout: {} min
yedek kopyası klasörü: {} || backup copy folder: {}
yedek: {} || backup: {}
yedekten geri yükleme: {} || restore from backup: {}
sürüm {} (imza doğrulandı) || version {} (signature verified)
sürüm {}: {} || version {}: {}
{}: değişiklik yok || {}: no changes
{} eklendi: {} || {} added: {}
{} düzeltildi: {} → {} || {} corrected: {} → {}
{} aktif: {} || {} active: {}
{} pasif: {} || {} inactive: {}
{} birleştirildi: {} → {} ({} ürün) || {} merged: {} → {} ({} products)
açıldı || started
durduruldu || stopped
yeniden başlatıldı || restarted
— özellik seçin — || — pick a property —
özellik seçin || pick a property
Etikette yazan özelliği seçin; listede yoksa + ile ekleyin (benzer ad kontrol edilir) || Pick the property printed on the plate; if it is not listed, add it with + (look-alike names are checked)
Değerler listeden seçilir; ölçüler sayı olarak girilir (birim sabit), demirbaş no gibi kodlar etiketteki gibi yazılır. Boş satır kaydedilmez. || Values are picked from the list; measurements are entered as numbers (fixed unit), codes such as the asset no are written as on the plate. Empty rows are not saved.
Etiketteki gibi || As on the plate
Satırı kaldır || Remove row
Makine etiketi || Machine nameplate
Özellik adları || Property names
Makine etiketi özelliği || Nameplate property
Makine etiketi: özellik adları ve her özelliğin değer listesi (ör. Frekans: 50 Hz, 50/60 Hz). Ölçüler (güç, akım, ağırlık…) sayı olarak girilir, listeye girmez. || Machine nameplate: property names and each property's value list (e.g. Frequency: 50 Hz, 50/60 Hz). Measurements (power, current, weight…) are entered as numbers and are not listed.
'{}' kullanan makineler · {} || Machines using '{}' · {}
Makine etiketi ({}) || Machine nameplate ({})
{}: sayı girin (ör. 80) || {}: enter a number (e.g. 80)
Etiket fotoğrafı — büyütmek için tıklayın || Nameplate photo — click to enlarge
Etiket fotoğrafı || Nameplate photo
Plaka okunur şekilde çekilmiş fotoğraf || Photo with the plate readable
Etiketteki bilgiler fotoğraftan kontrol edilebilir; tıklayınca büyür. || The nameplate data can be checked on the photo; click to enlarge.
Büyütmek için tıklayın || Click to enlarge
Etiket fotoğrafı kaldırıldı || Nameplate photo removed
Etiket fotoğrafı kaydedildi || Nameplate photo saved
Makine bulunamadı || Machine not found
Yalnız sarf || Consumables only
Yalnızca sarf malzeme olarak işaretli ürünler (kayış, bağlama plastiği, kimyasal…) || Only products marked as consumables (belts, cable ties, chemicals…)
Sarf türleri || Consumable types
Sarf || Consumable
Sarf malzeme türü || Consumable type
Sarf malzeme türleri (kayış, bağlama plastiği, kimyasal…): ürün formunda 'Sarf malzeme türü' bu listeden seçilir. || Consumable types (belts, cable ties, chemicals…): the product form's 'Consumable type' is picked from this list.
— sarf değil — || — not a consumable —
Sürekli değişen / tüketilen malzeme (kayış, bağlama plastiği, kimyasal, elektronik sarf…). Ürünler listesinde 'Yalnız sarf' ile süzülür. || Material that is replaced / used up all the time (belts, cable ties, chemicals, electronic consumables…). Filter it with 'Consumables only' on the Products list.
Kayış / bant || Belt / band
Bağlama / sıkıştırma plastiği || Cable tie / clamp plastic
Conta / O-ring || Gasket / O-ring
Filtre || Filter
Yağ / gres || Oil / grease
Kimyasal || Chemical
Elektronik sarf || Electronic consumable
Kesici / aşındırıcı || Cutting / abrasive
Temizlik / bakım sarfı || Cleaning / maintenance consumable
Neden pasife alınıyor? || Why is it being deactivated?
Ürün listelerden kalkar; hareketi varsa pasife alınır (geçmiş korunur), hiç hareketi yoksa silinir. || The product leaves the lists; with movements it is deactivated (history kept), without any it is deleted.
Açıklama (neden pasife alınıyor?): || Explanation (why is it being deactivated?):
Diğer seçildiğinde açıklama yazılmalı || An explanation is required when Other is selected
Pasife alma nedenini seçin || Select the reason for deactivation
Neden pasife alınıyor? Hareketi varsa pasife alınır (geçmiş korunur), hiç hareketi yoksa silinir. || Why is it being deactivated? With movements it is deactivated (history kept), without any it is deleted.
Diğer seçildiyse açıklama || Explanation if Other is selected
Nedeni seçin (Diğer için açıklama yazın) || Select the reason (write an explanation for Other)
Tedarikçi değişti || Supplier changed
Ürün değişti / yeni model geldi || Product changed / new model
Üretimden kalktı, tedarik edilemiyor || Discontinued, cannot be supplied
Muadil ürüne geçildi || Switched to an equivalent product
Makine kaldırıldı / artık kullanılmıyor || Machine removed / no longer used
Hatalı veya mükerrer kayıt || Wrong or duplicate record
Pasif || Inactive
Etiket bilgileri (makinenin üzerindeki plakadan) || Nameplate data (from the plate on the machine)
Üretim yılı || Year of manufacture
Demirbaş no || Asset no
Güç || Power
Gerilim || Voltage
Akım || Current
Frekans || Frequency
Hava basıncı || Air pressure
Ağırlık || Weight
örn. 2019 || e.g. 2019
Fabrikanın demirbaş / varlık no || The company's asset number
örn. 7,5 kW || e.g. 7.5 kW
örn. 400 V 3~ || e.g. 400 V 3~
örn. 16 A || e.g. 16 A
örn. 50 Hz || e.g. 50 Hz
örn. 6 bar || e.g. 6 bar
örn. 850 kg || e.g. 850 kg
her {n} gün || every {n} days
{n} gün gecikti || {n} days overdue
{n} gün kaldı || {n} days left
ya da gün sayısı yazın || or type a number of days
parçanın değişimi yaklaştı || part replacements are due soon
Değişim aralığı || Replacement interval
Değişim aralığı… || Replacement interval…
Sonraki değişim || Next replacement
Değişim aralığı: parçanın kaç günde bir değişmesi gerektiği (ya da periyodik olmadığı). Son değişimden (hiç değişmediyse makineye bağlandığı günden) itibaren süre dolmak üzereyken ve geçince bildirim gelir. Ort. aralık: geçmiş değişimlerin ortalaması. || Replacement interval: every how many days the part must be replaced (or that it is not periodic). A notification comes when the time since the last replacement (or since the part was linked to the machine) is nearly up and when it has passed. Avg. interval: the average of past replacements.
periyodik değil || not periodic
her {} gün || every {} days
{} gün kaldı || {} days left
bugün || today
Belirtilmedi || Not set
Periyodik değişim yok || Not replaced periodically
Her 30 gün || Every 30 days
Her 60 gün || Every 60 days
Her 90 gün || Every 90 days
Her 180 gün || Every 180 days
Her 365 gün || Every 365 days
Başka gün sayısı… || Another number of days…
Bu parça kaç günde bir değişmeli? || Every how many days must this part be replaced?
Kaç günde bir değişmeli? || Every how many days?
Değişim aralığı kaydedildi || Replacement interval saved
Önce sağdaki listeden bir parça seçin || Select a part in the list on the right first
Son kullanma tarihi geçti || Expiry date passed
Son kullanma tarihi yaklaşıyor || Expiry date approaching
Parça değişimi gecikti || Part replacement overdue
Parça değişimi yaklaşıyor || Part replacement approaching
Raporu aç || Open report
Planlı aralık (gün) || Planned interval (days)
Makine değiştirdi || Changed a machine
Parça bu makineye bağlı değil || The part is not linked to this machine
Değişim aralığı 0 – 3650 gün olmalı || The replacement interval must be 0 – 3650 days
Makine parçasının planlı değişim aralığı || Planned replacement interval of machine parts
Aynı gün yapılan birden çok çıkış tek değişim sayılır. Makineler sayfasında planlı değişim aralığı girilen parçada durum o aralığa göredir (geçtiyse GECİKTİ, son 3 – 14 günde YAKLAŞIYOR); girilmeyenlerde son değişimden beri geçen süre ortalamanın %120'sini aştıysa GECİKTİ, %80'ine ulaştıysa YAKLAŞIYOR. Ortalama için en az iki değişim gerekir. || Several issues on the same day count as one replacement. For parts with a planned interval (Machines page) the status follows that interval (OVERDUE when passed, DUE SOON in the last 3 – 14 days); otherwise OVERDUE when the time since the last replacement exceeds 120% of the average, DUE SOON at 80%. The average needs at least two replacements.
Ürün (Stok kodu + parti + miktar) ve adres QR etiketleri · A4 tabaka veya etiket yazıcısı || Product (stock code + lot + quantity) and location QR labels · A4 sheet or label printer
Ürün (Stok kodu / ad) || Product (stock code / name)
Makineye uyan parça ekle (Stok kodu / ad)… || Add a fitting part (stock code / name)…
“{}” için sonuç yok — Stok kodu, üretici kodu veya ad deneyin || No results for “{}” — try a stock code, maker code or name
Ara: Stok kodu, ürün, parti, adres… || Search: stock code, product, lot, location…
Etkinleştirme bu bilgisayara ve Windows kurulumuna bağlıdır (Windows korumalı). Eski bir sürümden güncellemede, Windows yeniden kurulduğunda veya donanım değiştiğinde kodu bir kez yeniden girmeniz gerekebilir; verileriniz etkilenmez. Ayrıntı: program klasöründeki Lisans ve Kullanım Bilgileri.txt. || Activation is bound to this computer and its Windows installation (Windows-protected). When updating from an older version, after reinstalling Windows or changing hardware you may need to enter the code once again; your data is not affected. Details: Licence and Usage Information.txt in the program folder.
IFS kodu yok || IFS code missing
Aynı üretici kodu başka üründe || Same maker code on another product
Aynı parça iki kez tanımlanmış olabilir: birini pasife alın || The same part may be defined twice: deactivate one
Marka yok || Brand missing
Markayı listeden seçin || Pick the brand from the list
Ürün adı yok / çok kısa || Product name missing / too short
Satın almanın anlayacağı tanımı yazın (ör. ÖRNEK BURÇ) || Write the description purchasing understands (e.g. CELL ALIGNMENT BUSHING)
Kategori yok || Category missing
Kategori raporlarda ve teknik alanlarda kullanılır || The category is used in reports and technical fields
Tanımlı raf yok || No defined shelf
Ürünün konacağı rafları işaretleyin || Tick the shelves the product goes on
Kritik stok kuralı yok || No critical stock rule
Ana depo min / hedef girilmezse eksik listesinde çıkmaz || Without a main-store min / target it never appears on the shortage list
Tedarikçi yok || Supplier missing
Tedarikçiyi listeden seçin || Pick the supplier from the list
Sahada doğru parçayı tanımak için fotoğraf ekleyin || Add a photo so the right part is recognised on the floor
Birim fiyat yok || Unit price missing
Kullanım maliyeti ve stok değeri için birim fiyat girin || Enter a unit price for usage cost and stock value
Veri kalitesi || Data quality
Ürün sayısı || Products
düzeltilmeli || must be fixed
tamamlanmalı || should be completed
önerilir || recommended
tamam || OK
Ürünler || Products
Ürün yok || No products
Soldan bir satır seçin || Select a row on the left
'{}' kullanan ürünler · {} || Products using '{}' · {}
{} · {} ürün — {} || {} · {} products — {}
Çift tıklayın: ürün formu açılır, eksiği tamamlayın || Double click: the product form opens, complete what is missing
Veri kalitesi <b>%{}</b> · {} üründen <b>{}</b> tanesinde düzeltilecek / tamamlanacak eksik yok. Bir kontrolü seçin, sağdaki ürüne çift tıklayıp formda tamamlayın. || Data quality <b>{}%</b> · <b>{2}</b> of {1} products have nothing to fix / complete. Select a check, double click a product on the right and complete it in the form.
Veri kalitesi %{} — eksik: {} || Data quality {}% — missing: {}
Veri kalitesi %{} — eksiksiz || Data quality {}% — complete
Marka zorunlu: listeden seçin (listede yoksa + ile ekleyin) || Brand required: pick it from the list (add it with + if missing)
Üretici kodu (model) zorunlu || Maker code (model) required
Ürün adı zorunlu: satın almanın anlayacağı tanımı yazın (ör. ÖRNEK BURÇ) || Product name required: write the description purchasing understands (e.g. CELL ALIGNMENT BUSHING)
Aynı üretici kodu || Same maker code
Bu üretici kodu başka üründe de kayıtlı: || This maker code is also recorded on another product:
Aynı parça iki kez tanımlanmış olabilir. Yine de kaydedilsin mi? || The same part may be defined twice. Save anyway?
IFS KODU || IFS CODE
Satın almaya: NO · IFS KODU · MARKA · TANIM · MODEL · Talep Miktarı · BİRİM (ana depoda kritik / uyarıdakiler) || For purchasing: NO · IFS CODE · BRAND · DESCRIPTION · MODEL · Requested qty · UNIT (main-store items at critical / warning level)
Talep listesi || Purchase request
Satın alma talep listesi || Purchase request list
Talep listesi kaydet || Save purchase request
Talep listesi kaydedildi || Purchase request saved
Ana depoda kritik / uyarı seviyesinde ürün yok — talep listesi boş || No main-store item at critical / warning level — the purchase request is empty
Stok kodu: {} || Stock code: {}
Stok kodu öneki || Stock code prefix
Stok kodu, ürün, parti veya adres ara… || Search stock code, product, lot or location…
Stok kodu, parti veya adres ara… || Search stock code, lot or location…
Stok kodu, parti, ürün, adres, referans ara… || Search stock code, lot, product, location, reference…
Stok kodu, parti, ürün, adres, referans… || Stock code, lot, product, location, reference…
Stok kodu, ad, marka, üretici kodu… || Stock code, name, brand, maker code…
Stok kodu, üretici kodu veya ad yazarak ara… || Search by stock code, manufacturer code or name…
Stok kodu bulunamadı veya ürün pasif: {} || Stock code not found or product inactive: {}
Stok kodu, marka, üretici kodu, ad veya açıklama ara… || Search stock code, brand, manufacturer code, name or description…
Stok kodu, parti, ürün veya adres ara… || Search stock code, lot, product or location…
Stok kodu || Stock code
örn. 1-02-03-00000-00001 || e.g. 1-02-03-00000-00001
{} başka bir ürünün barkodu / eski kodu olarak kayıtlı ({}) || {} is recorded as another product's barcode / old code ({})
Sayfa {} / {} || Page {} / {}
Hazırlayan || Prepared by
GENEL TOPLAM || GRAND TOTAL
Tabloda ara (yazdıkça süzer)… || Search the table (filters as you type)…
Önizleme || Preview
Yazdır… || Print…
Önizleme · {} || Preview · {}
Stok ve sipariş || Stock and ordering
Kullanım || Usage
{} / {} satır gösteriliyor || {} / {} rows shown
Çift tıklayın: satırdaki ürünün bilgi sayfası açılır || Double click: opens the product info page of the row
Basılacak sayfaları olduğu gibi gösterir (sayfa başlığı, sayfa numarası) || Shows the pages exactly as printed (page header, page numbers)
Kurumsal rapor PDF'i: sayfa başlığı, öne çıkanlar, grafik, toplamlar, sayfa no || Corporate report PDF: page header, highlights, chart, totals, page numbers
Biçimli Excel: başlık, filtreli tablo, toplam, grafik, yazdırma ayarları || Formatted Excel: title, filtered table, total, chart, print setup
Yazdır, tüm raporlar tek Excel'de, CSV || Print, all reports in one Excel, CSV
Stok || Stock
Muadil parçalar ve makineler || Equivalent parts and machines
Yalnızca görüntüleme · değiştirmek için Düzenle || View only · to change it use Edit
PASİF ürün || INACTIVE product
{} ay || {} months
Fotoğraf yok — Düzenle ile eklenebilir || No photo — can be added with Edit
Ana fotoğraf || Main photo
İkinci fotoğraf || Second photo
Ürün adı || Product name
Birim || Unit
{} kullanılabilir || {} available
2 · Adresleme || 2 · Putaway
3 · Depolar arası transfer || 3 · Transfer between stores
Raflardaki stok || Stock on shelves
Bu depoda rafta stok yok || No stock on shelves in this warehouse
Satıra tıklayın: ürün, kaynak raf ve parti seçilir; sonra nereye gideceğini seçin. Arama yazdıkça süzer. || Click a row: product, source shelf and lot are selected; then choose where it goes. The search filters as you type.
Adres || Location
Üstteki adımlar parçanın yolunu soldan sağa izler: 1 · Giriş (Stok ekle) → 2 · Adresleme (ürünü ana depoda rafına koyma — depoya yalnızca böyle girilir) → 3 · Depolar arası transfer (ana → küçük depo; sağdaki Ana depo / Küçük depo sekmelerinden raftaki stok seçilir) → 4 · Alan (Alana ver, Tüket, Alandan iade). Alana yalnızca küçük depodan verilir. || The steps at the top follow the part from left to right: 1 · Receiving (Add stock) → 2 · Putaway (the product goes onto its shelf in the main store — the only way into a store) → 3 · Transfer between stores (main → line-side; pick the shelf stock from the Main / Line-side store tabs on the right) → 4 · Area (Issue to area, Consume, Return from area). Only the line-side store issues to the area.
Muadil parçalar || Equivalent parts
Fotoğraflar || Photos
1 · Ana fotoğraf || 1 · Main photo
2 · İkinci fotoğraf || 2 · Second photo
Seç… || Choose…
Muadil ürünü listeden seçin || Choose the equivalent product from the list
İki yönlü bağlanır: bu ürün de onun muadili olur. || Linked both ways: this product becomes its equivalent too.
Seçiliyi kaldır || Remove selected
Seçili: {} || Selected: {}
yok — ilk adresleme tanımı oluşturur || none — the first putaway defines it
Bu depoda raf yok — Adresler sayfasında oluşturun || No shelves in this warehouse — create them on the Locations page
Diğer fotoğraf || Other photo
Diğer fotoğraf ({}/{}) || Other photo ({}/{})
Ürünün ikinci fotoğrafı || Second photo of the product
30 gün kullanım: {} || 30-day usage: {}
Kullanım maliyeti || Usage cost
Maliyet || Cost
Tutar || Amount
Stok değeri || Stock value
Birim fiyat || Unit price
Maliyet ve fiyat görme || See cost and prices
Makineye göre maliyet || Cost per machine
{} parçada birim fiyat yok; bu kullanımların maliyeti 0 sayıldı (Ürünler → ürün kartı → Birim fiyat). || {} parts have no unit price; their usage cost counts as 0 (Products → product card → Unit price).
Maliyet = kullanılan miktar × kullanım anındaki birim fiyat (sonradan fiyat değişse de geçmiş maliyet değişmez). || Cost = quantity used × unit price at the time of use (a later price change does not change past cost).
Kullanılabilir stok × ürün kartındaki birim fiyat · son 30 günde kullanılan parçaların maliyeti (kullanım anındaki fiyatla) || Available stock × unit price on the product card · cost of the parts used in the last 30 days (at the price when used)
Birim fiyat: kullanım maliyeti ve stok değeri bununla hesaplanır. Değişirse yeni kullanımlar yeni fiyatla hesaplanır; geçmiş maliyet değişmez. || Unit price: usage cost and stock value are calculated with it. If it changes, new usage uses the new price; past cost does not change.
Birim fiyat: || Unit price:
Stok değeri: || Stock value:
Birim fiyat: girilmemiş || Unit price: not entered
Hareketlerde birim maliyet (kayıt anındaki fiyat) || Unit cost on movements (price at the time of the record)
Kaynak adresi listeden seçin veya okutun || Choose the source location from the list or scan it
Hedef adresi listeden seçin veya okutun || Choose the target location from the list or scan it
Neden (isteğe bağlı) || Reason (optional)
Raf boşaltma || Emptying a shelf
Raf değişimi || Shelf change
Yer düzenleme || Rearranging
Hasarlı raf / ambalaj || Damaged shelf / packaging
Sayım sonrası düzeltme || Correction after a count
Ortak listeler || Shared lists
Listeler || Lists
Marka, tedarikçi ve teknik değerler tek yerden · ürün formunda yalnızca bu listelerden seçilir || Brands, suppliers and technical values in one place · the product form picks only from these lists
Düzelt || Correct
Birleştir… || Merge…
Birleştir || Merge
Tedarikçiler || Suppliers
Markalar || Brands
Teknik değerler || Technical values
Benzer adlar || Similar names
Yeni ekle || Add new
Pasif yap || Deactivate
Yazımı düzelt; bu adı kullanan tüm ürünler yeni yazımı gösterir || Correct the spelling; every product using this name shows the new spelling
Yeni ürünlerde listede çıkmaz; kullanan ürünlerde kalır || Not offered for new products; products using it keep it
Seçili gruptaki adları tek yazımda birleştir (ürünler de güncellenir) || Merge the names of the selected group into one spelling (products are updated too)
Listeye ekle (benzer ad kontrol edilir) || Add to the list (similar names are checked)
Listeye yeni ekle (benzer ad kontrol edilir) || Add new to the list (similar names are checked)
Kullanan ürün || Products using
Grup || Group
Grup {} || Group {}
hazır seçenek || built-in choice
aktif || active
Teknik: {} || Technical: {}
Listede kayıt yok — Yeni ekle ile ekleyin || The list is empty — add with Add new
Benzer ad yok — liste temiz. || No similar names — the list is clean.
{} grup benzer ad bulundu. Bir satır seçip <b>Birleştir…</b> deyin: hangi yazımın kalacağını seçersiniz, o gruptaki ürünlerin hepsi o yazıma geçer. || {} groups of similar names found. Select a row and click <b>Merge…</b>: you choose the spelling to keep, every product of that group moves to it.
Ürün formundaki Marka listesi. Yeni marka eklerken benzer adlar kontrol edilir (büyük / küçük harf, Türkçe harf, boşluk, nokta farkı aynı sayılır). || The Brand list of the product form. Similar names are checked when a brand is added (letter case, Turkish letters, spaces and dots count as the same).
Ürün formundaki Tedarikçi listesi. || The Supplier list of the product form.
Seçili özelliğin değer listesi (ör. Sızdırmazlık: ZZ, 2RS). Sayısal özellikler (Gerilim, Akım…) listeye girmez: sayı + birim olarak yazılır. || The value list of the selected property (e.g. Sealing: ZZ, 2RS). Numeric properties (Voltage, Current…) are not listed: they are entered as number + unit.
Listeye ekle || Add to list
Listeye dön || Back to the list
Yeni ürün düğmesiyle ya da Ayarlar → Veri ve yedek → Excel'den aktararak ekleyin. Ürün adı ve kategori yeterlidir; stok kodunu sistem verir. IFS kodu isteğe bağlıdır ve yönetici onaylar. || Add one with the New product button or import from Excel in Settings → Data and backup. The product name and category are enough; the system gives the stock code. The IFS code is optional and approved by the administrator.
Stok kodunu kaydedince sistem verir (ör. KNV-0001). || The system gives the stock code when you save (e.g. KNV-0001).
Benzer üründen doldur… || Fill in from a similar product…
Kategori, marka, birim ve özellikleri seçtiğiniz üründen alır || Takes the category, brand, unit and properties from the product you choose
Benzer ürünü seçin || Choose the similar product
Bilgilerini kullan || Use its data
Stok kodu, marka, model, ürün adı ara… || Search stock code, brand, model, product name…
Ürün adı * || Product name *
Kategori * || Category *
Model / üretici kodu || Model / maker code
Bilmiyorsanız boş bırakın || Leave empty if you do not know it
Üreticinin parça kodu (model) || The manufacturer's part code (model)
örn. Servo motor 0,4 kW || e.g. Servo motor 0.4 kW
İsteğe bağlı, örn. {} || Optional, e.g. {}
İsteğe bağlı || Optional
Bilmediklerinizi boş bırakın. || Leave empty what you do not know.
Önce kategori seçin; özellikleri burada çıkar. || Choose the category first; its properties appear here.
Bu kategoride özellik yok. Aşağıdan ekleyebilirsiniz. || This category has no properties. You can add them below.
Başka özellik seçin… || Choose another property…
Seçilen özelliği yalnız bu ürüne ekler || Adds the chosen property to this product only
Kategoriye yeni özellik… || New property for the category…
Kategoriye yeni özellik || New property for the category
Bu kategorideki bütün ürünlerde sorulur || Asked for every product of this category
Bu özelliği üründen kaldır || Remove this property from the product
Önce listeden bir özellik seçin || Choose a property from the list first
Sayı (birimiyle) || Number (with its unit)
ör. İç çap || e.g. Inner diameter
ör. mm || e.g. mm
Önce kategori seçin || Choose the category first
Özellik adını yazın (en çok 40 karakter) || Enter the property name (at most 40 characters)
Bu kategoride '{}' özelliği zaten var || This category already has the property '{}'
Özellik kategoriye eklendi || Property added to the category
Diğer bilgiler (raf, stok sınırı, fotoğraf, barkod…) || Other data (shelf, stock limits, photo, barcode…)
Diğer bilgileri gizle || Hide the other data
Raflar, stok sınırları, fotoğraf, tedarikçi, barkod, SKT ve muadiller || Shelves, stock limits, photo, supplier, barcode, expiry and equivalents
Tedarik ve kullanım || Supply and use
Kullanım yeri || Where used
Stoğu duran bir adres tanımdan çıkarılamaz. || A location that still holds stock cannot be removed.
Kaydet ve yeni || Save and new
Kaydeder, marka, kategori ve birimi koruyarak yeni ürün açar || Saves, then opens a new product with the same brand, category and unit
Ürün adını yazın (en az 3 harf) || Enter the product name (at least 3 letters)
Kategori seçin: stok kodu kategoriye göre verilir || Choose the category: the stock code depends on it
Ürün adını veya üretici kodunu yazın || Enter the product name or the maker code
Stok kodu değiştirilemez; kodu sistem verir || The stock code cannot be changed; the system gives it
'{}' geçerli bir stok kodu değil (ör. KNV-0001) || '{}' is not a valid stock code (e.g. KNV-0001)
{} stok kodu zaten kullanılıyor || Stock code {} is already in use
Yeni ürünlere verilen stok kodunun öneki: ÖNEK-0001. Değiştirmek mevcut kodları değiştirmez. || Prefix of the stock code given to new products: PREFIX-0001. Changing it does not change existing codes.
Yönetici onayı bekleniyor. || Waiting for the administrator's approval.
IFS kodu kayıtlı. Yeni kod yazarsanız yönetici onayına gider. || An IFS code is saved. A new one you enter goes to the administrator for approval.
Yazarsanız yönetici onayına gider. || If you enter one, it goes to the administrator for approval.
Onay bekleyen kod: {} ({}). Ürünler → IFS onayı || Code waiting for approval: {} ({}). Products → IFS approval
IFS kodu || IFS code
IFS onayı || IFS approval
IFS onayı ({}) || IFS approval ({})
Uyarı || Warning
IFS kodu onaylanmadı, sipariş listesine girmez || IFS code not approved, left out of the order list
sipariş gereken üründe onaylı IFS kodu yok || products to order have no approved IFS code
{}  IFS kodu onaylanmadı, sipariş listesine girmez  › || {}  IFS code not approved, left out of the order list  ›
{}  sipariş gereken üründe onaylı IFS kodu yok  › || {}  products to order have no approved IFS code  ›
IFS kodu onay bekliyor || IFS code waiting for approval
Onaylanmayan kod sipariş listesine girmez; yönetici onaylamalı || A code that is not approved is left out of the order list; the administrator must approve it
Ürün kaydedilebilir, ama sipariş için onaylı IFS kodu gerekir || The product can be saved, but ordering needs an approved IFS code
Onay listesini aç || Open the approval list
Kayıtlı ürünleri indir || Download the stored products
Ürünleri aynı şablonda indirir; Excel'de düzeltip yeniden aktarın || Downloads the products in the same template; correct them in Excel and import them again
Kayıtlı ürünleri kaydet || Save the stored products
Ürünler Excel'e kaydedildi || Products saved to Excel
Listeyi Excel'e kaydet || Save the list to Excel
Satır numaralarıyla; dosyayı bu listeye göre düzeltin || With row numbers; correct the file by this list
Dosya kaydedilemedi. Excel'de açıksa kapatıp yeniden deneyin. || The file could not be saved. Close it if it is open in Excel and try again.
Aynı adda birden çok ürün var; stok kodunu yazın || Several products have this name; enter the stock code
Aynı marka ve ürün kodu {}. satırda da var || The same brand and product code is also in row {}
Aynı adda kayıtlı ürün var; bu satır yeni ürün olarak eklenir || A product with this name exists; this row is added as a new product
Ürünü bulunamayan resim dosyaları ({}) || Picture files without a product ({})
Resimler klasörü okunamadı || The Resimler folder could not be read
Resim dosyası bulunamadı: {} || Picture file not found: {}
Resim alınmadı, birden çok ürüne uyuyor: {} || Picture not taken, it fits more than one product: {}
Resim alınmadı, aynı yer için birden çok dosya var: {} || Picture not taken, several files for the same place: {}
Resim hem hücrede hem klasörde; hücredeki alındı: {} || A picture both in the cell and in the folder; the one in the cell was taken: {}
ONAY BEKLİYOR || WAITING FOR APPROVAL
Talep listesindeki {} üründe onaylı IFS kodu yok (kırmızı / sarı hücreler) || {} products on the request list have no approved IFS code (red / yellow cells)
Ürün etiketi || Product label
Tedarikçi etiketi || Supplier's label
2 · Ürün etiketi || 2 · Product label
3 · Tedarikçi etiketi || 3 · Supplier's label
Resim || Pictures
Resimler hazırlanıyor… || Preparing the pictures…
{} kayıt ve {} resim aktarıldı || {} records and {} pictures imported
Açılamayan resimler alınmadı. Excel satırları: {} || Pictures that could not be opened were left out. Excel rows: {}
Açılamayan resimler alınmadı. Excel satırları: {rows} || Pictures that could not be opened were left out. Excel rows: {rows}
Aktarım iptal edildi, hiçbir kayıt değişmedi || Import cancelled, no record changed
Excel'deki resimler okunamadı || The pictures in the Excel file could not be read
Excel'deki resimler okunamadı. Hiçbir şey aktarılmadı. || The pictures in the Excel file could not be read. Nothing was imported.
Dosya çok büyük (en çok 800 MB). Excel'de resimleri sıkıştırıp yeniden kaydedin. || The file is too large (at most 800 MB). Compress the pictures in Excel and save it again.
{} resim alınmadı: resim sütununda değil ya da hücrede birden çok resim var || {} pictures not taken: not in a picture column, or more than one picture in the cell
Yönetici onayı bekleyen IFS kodları || IFS codes waiting for the administrator's approval
Onay bekleyen IFS kodu yok || No IFS code is waiting for approval
Kayıtlı IFS || Saved IFS
Yeni IFS || New IFS
Giren || Entered by
Onayla || Approve
{} IFS kodu onaylandı || {} IFS code approved
{} IFS kodu reddedildi || {} IFS code rejected
{}: IFS kodu onaylandı || {}: IFS code approved
{}: IFS kodu reddedildi || {}: IFS code rejected
'{}' geçerli bir IFS kodu değil (rakam ve tire, ör. {}) || '{}' is not a valid IFS code (digits and dashes, e.g. {})
Bu IFS kodu başka üründe kayıtlı: {} || Another product has this IFS code: {}
Bu IFS kodu kullanılamıyor; yöneticiye sorun || This IFS code cannot be used; ask the administrator
Bekleyen IFS kodu yok; listeyi yenileyin || No IFS code is waiting; refresh the list
IFS kodu bu arada değişti; listeyi yenileyip yeniden kontrol edin || The IFS code has changed meanwhile; refresh the list and check it again
İsteğe bağlı: yalnız sipariş listesinde kullanılır, yönetici onaylar || Optional: used only on the order list, approved by the administrator
Dosyadaki IFS kodları yönetici onayına gönderilir. || The IFS codes in the file are sent to the administrator for approval.
IFS kodu alınmadı, hatalı: {} || IFS code not taken, it is wrong: {}
IFS kodu alınmadı, birden çok satırda: {} || IFS code not taken, it is on several rows: {}
IFS kodu alınmadı, başka üründe kullanılıyor || IFS code not taken, another product uses it
IFS kodu alınmadı, üründe başka bir kod kayıtlı. Ürün kartından düzeltin || IFS code not taken, the product has another one. Correct it on the product form
Stok kodu bulunamadı: {}. Yeni ürünlerde boş bırakın, kodu sistem verir || Stock code not found: {}. Leave it empty for new products, the system gives the code
Stok kodu ile ürün kodu farklı ürünleri gösteriyor: {} || The stock code and the product code belong to different products: {}
Düzenle / sil… || Edit / delete…
Raf kodu, rafa tanımlı ürünler ve silme (çift tıklama da açar) || Shelf code, products assigned to the shelf and delete (a double click opens it too)
Düzenlemek veya silmek için rafa dokunun. || Tap a shelf to edit or delete it.
Adresi düzenle || Edit location
Kodu değiştir || Change code
Stok, ürün tanımları ve geçmiş bu rafta kalır; etiketi yeniden basın || Stock, assigned products and history stay with this shelf; print its label again
Bu rafa tanımlı ürünler || Products assigned to this shelf
Bu rafa tanımlı ürün yok || No product is assigned to this shelf
Raftaki miktar || Quantity on the shelf
Ürün ekle… || Add product…
Seçileni kaldır || Remove selected
Stoğu bu rafta olan ürün kaldırılamaz || A product whose stock is on this shelf cannot be removed
Rafa eklenecek ürünü seçin || Choose the product to assign to the shelf
Rafa ekle || Assign to the shelf
Adresi sil || Delete location
{} adresi silinsin mi? || Delete location {}?
adresi silinsin mi? || – delete this location?
Adres silindi: {} || Location deleted: {}
Adres kullanımdan kaldırıldı: {} || Location taken out of use: {}
Adres değişti: {}. Raf etiketini yeniden basın || Location changed: {}. Print the shelf label again
Adres değiştirdi || Changed a location
{} bu rafa tanımlandı || {} assigned to this shelf
{} bu raftan kaldırıldı || {} removed from this shelf
{} adresi kullanımdan kaldırılmış || Location {} has been taken out of use
{} adresi kullanımdan kaldırılmış. Önce Adresler sayfasından aynı kodla yeniden ekleyin || Location {} has been taken out of use. Add it again with the same code on the Locations page first
Bu adres kullanımdan kaldırılmış; işlem yapılamaz || This location has been taken out of use; the operation is not possible
Stoğu olan adres kullanımdan kaldırılamaz || A location with stock cannot be taken out of use
{} sistem adresidir; değiştirilemez ve silinemez || {} is a system location; it cannot be changed or deleted
Raf başka depoya alınamaz; stoğu taşıyıp yeni raf ekleyin || A shelf cannot move to another warehouse; move the stock and add a new shelf
Raf kodu yalnız harf, rakam ve tireden oluşabilir (ör. A3-2) || A shelf code may contain only letters, digits and dashes (e.g. A3-2)
{} adresinin açık sayımı var; önce sayımı bitirin veya iptal edin || Location {} has an open count; finish or cancel it first
{} adresinde stok var ({} ürün). Önce stoğu başka rafa taşıyın || Location {} holds stock ({} products). Move the stock to another shelf first
{} adresi {} ürüne tanımlı. Önce ürünleri bu raftan kaldırın || Location {} is assigned to {} products. Remove the products from this shelf first
Bulunduğu adres || Current location
Barkod || Barcode
Depo adı || Warehouse name
Tanımlı ürünler || Assigned products
Ekipman kodu || Equipment code
Ekipman adı || Equipment name
Ürün etiketinde QR ile birlikte: || On the product label, with the QR code:
Parti etiketinde QR ile birlikte: || On the lot label, with the QR code:
Adres etiketinde QR ile birlikte: || On the location label, with the QR code:
Ekipman etiketinde QR ile birlikte: || On the equipment label, with the QR code:
Ekipman etiketleri || Equipment labels
Stok kodu, ürün, parti, adres veya ekipman ara… || Search stock code, product, lot, location or equipment…
Ek yazı (isteğe bağlı): bu tür etiketlerin hepsine basılır || Extra text (optional): printed on all labels of this kind
Varsayılan || Default
Bu etiket türünü varsayılan içeriğine döndür || Return this kind of label to its default content
Parti etiketinde gösterilecekler (diğerleri Etiketler sayfasında seçilir) || Shown on the lot label (the others are chosen on the Labels page)
Geçersiz etiket türü || Invalid label kind
Etiket şablonu bulunamadı || Label template not found
STOK KODU || STOCK CODE
Lisans ve sözleşmeler || Licence and agreements
Kurulumda gösterilen metinler || The texts shown during setup
Lisans ve Kullanım Bilgileri || Licence and Usage Information
Kişisel Veriler (KVKK) || Personal Data (KVKK)
Metin bulunamadı. Uygulamayı yeniden kurun. || The text was not found. Reinstall the application.
Excel'den aktarım || Import from Excel
Parçayı küçük depodan alana ver || Give a part from the line-side store to an area
Bu dosya ürün tanımı veya şablon dosyası. Bunun için Excel'den ürün aktar veya Excel'den makine aktar düğmesini kullanın; hiçbir şey kaydedilmedi. || This is a product definition or template file. Use the Import products from Excel or Import machines from Excel button for it; nothing was saved.
Boş şablonu doldurun, sonra aktarın. Kaydetmeden önce dosya kontrol edilir || Fill in the empty template, then import it. The file is checked before anything is saved
Ürünler (stok değişmez) || Products (stock does not change)
Ürünler ve başlangıç stoğu || Products and opening stock
Excel'den ürün aktar || Import products from Excel
Excel'den makine aktar || Import machines from Excel
Boş şablon oluştur || Create empty template
Ürün bilgileri, kategoriler ve teknik özellikler; stok değişmez || Product data, categories and technical properties; stock does not change
Makine adı, hat, istasyon ve plaka bilgileri || Machine name, line, station and nameplate data
Güncel kategori ve listelerle boş Excel dosyası || Empty Excel file with the current categories and lists
Yalnız hiç hareketi olmayan ürünlere başlangıç stoğu girilir || Opening stock is entered only for products without any movement
Dosya kontrol edildi, henüz hiçbir şey kaydedilmedi. Hatalı satırlar aktarılmaz; stok değişmez. || The file was checked; nothing has been saved yet. Rows with errors are not imported; stock does not change.
Güncellenecek || To be updated
Değişmeyecek || Unchanged
Eksik bilgili || Incomplete
Hatalı || With errors
Yeni kategoriler || New categories
Yeni markalar || New brands
Kullanılmayan sütunlar || Unused columns
Satır no || Row no
Sorun || Problem
Aktar || Import
{} kaydı aktar || Import {} records
Aktarılacak kayıt yok || Nothing to import
Aktarım yapılmadı || Nothing was imported
Aktarım yapılmadı, hiçbir kayıt değişmedi: {} || Nothing was imported, no record changed: {}
{} kayıt aktarıldı || {} records imported
{n} kayıt aktarıldı || {n} records imported
Boş şablonu kaydet || Save empty template
Şablon kaydedildi || Template saved
Ürün, makine ve başlangıç stoğu; boş şablonlar || Products, machines and opening stock; empty templates
Excel {} {}: {} kayıt || Excel {} {}: {} records
Excel bir değeri tarihe çevirmiş; hücreyi Metin biçimine alıp yeniden yazın || Excel turned a value into a date; set the cell format to Text and type it again
DOĞRU / YANLIŞ değeri kullanılamaz; metin yazın || TRUE / FALSE values cannot be used; type text
Hücrede Excel hatası var: {} || The cell has an Excel error: {}
{}: {} belirsiz; ondalık için virgül kullanın, binlik noktası yazmayın || {}: {} is ambiguous; use a comma for decimals and no thousands separator
{}: sayı olmalı ({}) || {}: must be a number ({})
Dosya okunamadı. Excel'de açıksa kapatıp yeniden deneyin. || The file could not be read. If it is open in Excel, close it and try again.
Dosya açılamadı. Geçerli bir .xlsx dosyası seçin. || The file could not be opened. Choose a valid .xlsx file.
Dosyada çok fazla satır var (en çok {}) || The file has too many rows (at most {})
Başlık satırı bulunamadı: 'Ürün kodu' ve 'Ürün adı' sütunları gerekli. Ürün şablonunu kullanın. || Header row not found: the 'Ürün kodu' and 'Ürün adı' columns are required. Use the product template.
Başlık satırı bulunamadı: 'Makine adı' sütunu gerekli. Makine şablonunu kullanın. || Header row not found: the 'Makine adı' column is required. Use the machine template.
{} çok uzun (en çok {} karakter) || {} is too long (at most {} characters)
'{}' kullanılamaz; Latin harfi veya rakam içermeli || '{}' cannot be used; it must contain a Latin letter or a digit
'{}' listedeki '{}' ile karışıyor (noktalama dışında aynı); yazımı düzeltin || '{}' is confused with '{}' in the list (the same except for punctuation); correct the spelling
'{}' kategorisi yok; Kategoriler sayfasına ekleyin || There is no category '{}'; add it to the Kategoriler sheet
Ürün kodu boş || The product code is empty
Ürün adı boş || The product name is empty
Kategori boş || The category is empty
Makine adı boş || The machine name is empty
Bu kodda birden çok ürün var; markayı yazın || Several products have this code; fill in the brand
Aynı ürün {}. satırda da var || The same product is also on row {}
Aynı makine {}. satırda da var || The same machine is also on row {}
Birim listede yok: {} ({}) || The unit is not in the list: {} ({})
Hareketi olan ürünün birimi değişemez: kayıtlı {}, dosyada {} || The unit of a product with movements cannot change: saved {}, in the file {}
'{}' özelliği '{}' kategorisinde yok; Kategoriler sayfasına ekleyin || There is no property '{}' in category '{}'; add it to the Kategoriler sheet
{}: birim farklı, kayıtlı {}, dosyada {} || {}: different unit, saved {}, in the file {}
'{}' özelliği iki kez yazılmış || Property '{}' is entered twice
Değer {} dolu, ama özelliğin adı yok || Value {} is filled in, but the property has no name
Eksik: {} || Missing: {}
{}. satır kaydedilemedi: {}. Hiçbir satır kaydedilmedi. || Row {} could not be saved: {}. No row was saved.
Excel'den ürün ve makine aktarımı, boş şablonlar, elle yedek alma ve geri yükleme. Otomatik yedek her gün alınır ve son 14 gün saklanır. || Product and machine import from Excel, empty templates, manual backup and restore. A backup is made automatically every day and the last 14 days are kept.
Klasör, sunucu bilgisayardaki masaüstü uygulamasında seçilir: Ayarlar → Hakkında → Güncelleme → Klasör seç. || The folder is chosen in the desktop application on the server computer: Settings → About → Update → Choose folder.
Uygulama || Application
İstatistik dönemi || Statistics period
Sistem istatistikleri || System statistics
API trafiği, yanıt süreleri ve bekleyen depo işleri || API traffic, response times and pending warehouse tasks
API isteği || API requests
Sorunlu istek || Problem requests
Ortalama süre || Average latency
Gözlenen uç nokta || Observed endpoints
istek || requests
sorunlu || with issues
İstek dağılımı || Request volume
Tamamlanan || Completed
Hatalı / kesilen || Errors / interrupted
Yol veya yöntem ara || Find path or method
Uç noktalarda ara || Search endpoints
Kesilen || Interrupted
Kaydı olmayan || No recorded traffic
Sonuç filtresi || Result filter
En çok sorun || Most issues
En yoğun || Most requests
En yavaş ortalama || Highest average latency
En uzun yanıt || Longest response
Sıralama || Sort
Tabloyu sırala || Sort table
Varsayılan sıra || Default order
Artan || Ascending
Azalan || Descending
Bu seçim için istek kaydı yok. || No requests match this selection.
Uç nokta || Endpoint
Ort. || Avg.
Maks. || Max.
Şu an bekleyen işler || Pending now
Uç nokta analizi || Endpoint analysis
Seçili dönemde erişim günlüğüne yazılan API istekleri. Başarılı sürüm yoklamaları kapsam dışıdır. || Logged API requests for this period. Successful version polls are excluded.
İstatistikler || Statistics
Diğer ağ kartları (sanal ağ veya VPN olabilir): || Other network cards (may be a virtual network or VPN):
Yeni ad: || New name:
Yeni {}: || New {}:
Benzer kayıt var || A similar record exists
Listede benzer kayıt var: {} || A similar record is in the list: {}
Aynı şeyse eklemeyin. '{}' gerçekten farklı mı, yine de eklensin mi? || If it is the same, do not add it. Is '{}' really different, add it anyway?
Aynı şeyse Hayır deyip listeden onu seçin. '{}' gerçekten farklı mı, yine de eklensin mi? || If it is the same, answer No and pick it from the list. Is '{}' really different, add it anyway?
'{}' listeye eklendi || '{}' added to the list
Yazımı düzelt || Correct the spelling
'{}' için doğru yazım ({} ürün güncellenir): || Correct spelling for '{}' ({} products are updated):
Düzeltildi || Corrected
Önce listeden bir satır seçin || Select a row in the list first
Önce birleştirilecek gruptan bir satır seçin || Select a row of the group to merge first
Hangi yazım kalsın? (diğerlerini kullanan ürünler bu yazıma geçer) || Which spelling stays? (products using the others move to it)
Bu adları kullanan ürünler '{}' olur ve diğer yazımlar listeden çıkar. Devam edilsin mi? || Products using these names become '{}' and the other spellings leave the list. Continue?
Birleştirildi: {} ürün '{}' yazımına geçti || Merged: {} products moved to '{}'
— seçin — || — choose —
Ad boş olamaz || The name cannot be empty
'{}' zaten listede — onu seçin || '{}' is already in the list — pick it
Benzer kayıt var: {}. Aynı şeyse onu seçin. || A similar record exists: {}. If it is the same, pick it.
'{}' zaten listede — ikisini birleştirmek için Benzer adlar sekmesini kullanın || '{}' is already in the list — use the Similar names tab to merge them
Hazır seçenekler değiştirilemez || Built-in choices cannot be changed
Hazır seçenekler pasif yapılamaz || Built-in choices cannot be deactivated
Birleştirilecek başka ad seçin || Choose another name to merge
Aynı üretici kodlu ürün iki markada da var, önce birini düzeltin: {} || A product with the same maker code exists under both brands, correct one first: {}
Liste değiştirdi || Changed a list
Marka listeden seçilir; listede yoksa + ile eklenir (benzer ad kontrol edilir). Liste: Tanımlar → Listeler || The brand is picked from the list; if missing, add it with + (similar names are checked). List: Definitions → Lists
Kategoriye özel alanlar yok. Teknik bilgileri şablondan ekleyin. || No category-specific fields. Add technical data from the template.
Seçili satırı kaldır || Remove selected line
Diğer teknik bilgiler — yalnızca şablondan eklenir (elle yazılmaz); kaldırmak için satıra tıklayıp <b>Seçili satırı kaldır</b> || Other technical data — added only from the template (not typed); to remove, click the line and <b>Remove selected line</b>
Şablondan özellik ekle… ile eklenir, örn. Gerilim: 24 V || Added with Add from template…, e.g. Voltage: 24 V
sayı, örn. 24 veya 0,75 || number, e.g. 24 or 0.75
Değeri listeden seçin (yoksa + ile ekleyin) || Pick the value from the list (add it with + if missing)
Değer || Value
Ölçü birimi || Unit of measure
Marka, tedarikçi ve teknik değerler (ör. Sızdırmazlık: ZZ / 2RS) tek listede tutulur. Ürün formunda bu alanlar elle yazılmaz, yalnızca listeden seçilir; böylece iki kişi aynı şeyi farklı yazamaz. || Brands, suppliers and technical values (e.g. Sealing: ZZ / 2RS) are kept in one list. In the product form these fields are not typed, only picked from the list, so two people cannot write the same thing differently.
Listede yoksa Yeni ekle (veya ürün formundaki +). Benzer bir ad varsa uyarır: büyük / küçük harf, Türkçe harf, boşluk, nokta ve tire farkı aynı ad sayılır. || If it is not in the list: Add new (or + in the product form). It warns about a similar name: letter case, Turkish letters, spaces, dots and dashes count as the same name.
Düzelt / Pasif || Correct / Inactive
Düzelt yazımı değiştirir, o adı kullanan ürünler de yeni yazımı gösterir. Pasif ad yeni ürünlerde listede çıkmaz, eski ürünlerde kalır. || Correct changes the spelling; products using that name show the new spelling too. An inactive name is not offered for new products and stays on old ones.
Verideki benzer yazımları gruplar (ör. SKF / Skf / S.K.F.). Birleştir ile hangi yazımın kalacağını seçin; o gruptaki ürünlerin hepsi o yazıma geçer. Her işlem denetim kaydına yazılır. || Groups similar spellings in the data (e.g. SKF / Skf / S.K.F.). With Merge choose the spelling to keep; every product of that group moves to it. Every action goes into the audit log.
Bu sayfa şimdilik yalnızca masaüstü uygulamasında kullanılabilir. || For now this page is available only in the desktop app.
Ortak listeler: marka, tedarikçi, teknik değer (serbest yazı yok) || Shared lists: brand, supplier, technical value (no free text)
Teknik değer ({}) || Technical value ({})
Marka || Brand
Tedarikçi || Supplier
Ürünü listeden seçin veya etiketini okutun || Choose the product from the list or scan its label
Listeden seçin || Choose from the list
Ürünü seçin: QR etiketini okutun veya listeden seçin. || Choose the product: scan its QR label or choose it from the list.
Uygun adres yok — Ürünler → ürün kartı → Tanımlı adresler || No suitable location — Products → product card → Defined locations
Boş raf yok — Adresler sayfasında raf oluşturun || No free shelf — create shelves on the Locations page
Bu ürünün rafı yok: önerilen boş raf seçildi; listeden başka bir boş raf seçebilirsiniz. Kaydedince ürünün tanımlı rafı olur. || This product has no shelf yet: a free shelf is suggested; you can choose another free shelf from the list. It becomes the product's defined shelf when saved.
Bu ürünün rafı yok ve boş raf kalmadı: önce Adresler sayfasında raf oluşturun. || This product has no shelf and no free shelf is left: first create shelves on the Locations page.
Bu ürünün rafı yok: Raf listesinden boş bir raf seçin || This product has no shelf: choose a free shelf from the Shelf list
 <b>Ürünün rafı yok</b>: Raf listesinden boş bir raf seçin (zorunlu). ||  <b>The product has no shelf</b>: choose a free shelf from the Shelf list (required).
Ürünün rafı yok: Raf listesinden boş bir raf seçin (zorunlu). || The product has no shelf: choose a free shelf from the Shelf list (required).
<b>Parti bölünür:</b> {} partisinden <b>{} {}</b> alınır (yeni alt parti kodu verilir, etiketini basın); <b>{} {}</b> {} partisiyle yerinde kalır. || <b>The lot is split:</b> <b>{1} {2}</b> is taken from lot {0} (a new sub-lot code is given, print its label); <b>{3} {4}</b> stays in place with lot {5}.
Parti bölünür: {lot} partisinden {take} alınır (yeni alt parti kodu verilir, etiketini basın); {rest} {lot} partisiyle yerinde kalır. || The lot is split: {take} is taken from lot {lot} (a new sub-lot code is given, print its label); {rest} stays in place with lot {lot}.
Bu işlem için uygun ürün yok || No product suits this operation
Boş raf yok || No free shelf
Miktar 0'dan büyük olmalı. || The quantity must be greater than 0.
Raf: {s} (tanımlı). || Shelf: {s} (defined).
Raf: {s} — kaydedince ürünün tanımlı rafı olur. || Shelf: {s} — becomes the product's defined shelf when saved.
Ürünün rafı yok: Raf alanından seçin veya yazın (zorunlu). || The product has no shelf: choose or type one in the Shelf field (required).
Üretici SKT: {d} (partiye geçer). || Manufacturer expiry: {d} (goes onto the lot).
{q} {p} → ANA:GIRIS (giriş alanı) girecek · bu kayıt için parti kodu şimdi verilir; etiketini basıp ürüne yapıştırın. || {q} {p} → ANA:GIRIS (receiving area) · the lot code for this record is given now; print its label and stick it on the product.
Önce parti etiketini okutun veya yandaki listeden partiyi seçin. Parti kodu olmadan adresleme yapılmaz. || First scan the lot label or choose the lot from the list. Putaway is not done without a lot code.
{frm} → {to}: {what} (parti {lot}) — partinin tamamı rafa yerleştirilecek; giriş alanından düşer. || {frm} → {to}: {what} (lot {lot}) — the whole lot goes onto the shelf; it leaves the receiving area.
Nereden alınacağını seçin. || Choose where to take it from.
{sku} zaten {to} adresinde; aynı adrese ikinci kez adreslenemez. Başka bir hedef adres seçin. || {sku} is already at {to}; it cannot be put at the same location twice. Choose another target location.
Hangi makine / hat için kullanılacağını seçin — kullanım raporları bu bilgiyle hazırlanır. || Choose the machine / line it is used for — usage reports are built from this.
'{m}' makine listesinde yok. Listeden seçin. || '{m}' is not in the machine list. Choose from the list.
Alanda yalnızca {have} var; daha fazlası girilemez. || Only {have} in the area; no more can be entered.
Alanda {rest} kalır. || {rest} stays in the area.
{frm} alanından {what} {wh} giriş alanına iade edilir. || {what} from area {frm} is returned to the {wh} receiving area.
{frm} alanından {what} tüketildi sayılır, stoktan düşer. || {what} from area {frm} counts as consumed and leaves stock.
{frm} adresinde yalnızca {have} var{b}; {q} istendi. || Only {have} at {frm}{b}; {q} requested.
Kalan: {rest}. || Remaining: {rest}.
(parti {lot}) || (lot {lot})
depolar arası transfer ({dir}) || transfer between warehouses ({dir})
{frm} → {to}: {what} taşınacak · {kind}, tek adımda. || {frm} → {to}: {what} will be moved · {kind}, in one step.
{frm} adresinden {what} depodan çıkacak (tüketim). || {what} leaves the store from {frm} (consumption).
{frm} adresinden {what} → {to} alanına verilecek; kullanılabilir stoktan düşer. || {what} from {frm} → given to area {to}; it leaves available stock.
Adresi seçin / okutun, taşınacak satırları işaretleyin, miktarı gerekirse değiştirin || Choose / scan the location, tick the rows to move, change the quantity if needed
Açık tema || Light theme
Koyu tema || Dark theme
Sistem teması || System theme
Sistemle eşleşen tema || Theme matching the system
Seçili tema || Selected theme
Windows Açık || Windows Light
Windows Koyu || Windows Dark
Visual Studio Açık || Visual Studio Light
Visual Studio Koyu || Visual Studio Dark
Nötr gri || Neutral gray
Bugün gizle || Hide for today
Diğer || Other
Elle eklenen ve kullanımdan öğrenilen parçalar || Parts added by hand and learned from usage
Excel aktarıldı || Excel imported
Geçici parola — kullanıcıya güvenli bir yoldan iletin || Temporary password — pass it on to the user securely
Hedef adres — kaynak adresi önce seçin || Target location — choose the source first
KAYDET || SAVE
Kategori adı || Category name
Kaynak adres seçin veya okutun || Choose or scan the source location
Kaynak adresi seçin veya adres QR'ını okutun || Choose the source location or scan its QR
Kullanım kayıtlarında makine yazı ile listeden seçilir || In usage records the machine is chosen from this list
Makine, hat, istasyon… || Machine, line, station…
Makineye uyan parça ekle… || Add a fitting part…
Merhaba, || Hello,
Muadil parçalar (stok kodları, virgülle) || Equivalent parts (stock codes, comma separated)
Planlı bakım / iş emri için gereken parçayı ayırın || Set aside the part needed for planned maintenance / a work order
QR içeriği: || QR content:
Raf ara (ör. ANA:A, KUCUK) || Search shelf (e.g. ANA:A, KUCUK)
Raf harfi + bölme + kat || Rack letter + bay + level
Raf kodu: sıra harfi + bölme + kat (ör. A3-2 → A sırası, 3. bölme, 2. kat). Önce Toplu adres üret ile rafların hepsini birden oluşturun; sonradan tek tük eklemek için Tek adres ekle. Giriş alanı, ekipman alanı, yolda ve karantina sistem adresleridir; elle oluşturulmaz. || Shelf code: row letter + bay + level (e.g. A3-2 → row A, bay 3, level 2). Create all shelves at once with Generate locations; add single ones later with Add one location. Receiving, equipment area, in transit and quarantine are system locations and are not created by hand.
Sayfalar || Pages
Seçin || Choose
Soldan bir kullanıcı seçin || Select a user on the left
Stok kodu, parti, ürün, adres, referans… || Stock code, lot, product, location, reference…
Sıra harfleri || Row letters
Tedarikçi barkodları (her satıra bir) || Supplier barcodes (one per line)
Temel bilgiler || Basic data
Depo ve stok || Warehouse and stock
adres: || locations:
birim: || unit:
depodaki güncel durum || current state of the store
gündür || days
hesap || accounts
kaydedilmemiş değişiklik || unsaved changes
kayıt || records
kritik || critical
makine || machines
oluşturma || created
pasif || inactive
satır sayılmadı. Her satırı sayın; rafta yoksa 0 yazın. || rows not counted. Count every row; enter 0 if it is not on the shelf.
uyarıda || in warning
Ürün seç || Choose product
Ürünü seçin veya etiketini okutun || Choose the product or scan its label
Ürünün bu depoda rafı yok: boş raf önerildi, değiştirilebilir || The product has no shelf in this warehouse: a free shelf is suggested, it can be changed
çek || pull
öğe || items
ürün düşük — transfer edin || products low — transfer them
ürün kritik — satın alma gerekli || products critical — purchasing needed
İş emri no || Work order no
Etiket önizlemesi bu sunucuda üretilemiyor || Label previews cannot be produced on this server
Bildirim ve arka plan → Web arayüzü: programın bütün menüsü tarayıcıda (telefon / tablet / PC); yalnız Ayarlar ve Web sunucusu masaüstündedir. Adresi veya QR'ı telefonda açın; yalnız Kullanıcılar ekranında web izni verilenler girer. || Notifications and background → Web UI: the program's whole menu in a browser (phone / tablet / PC); only Settings and Web server stay on the desktop. Open the address or scan the QR on the phone; only users given web access on the Users screen can sign in.
Gelen ürünü giriş alanına al; her kayıt bir parti kodu alır || Take the incoming product into receiving; every record gets a lot code
Parti etiketini okut, rafı seç: partinin tamamı rafa gider || Scan the lot label, choose the shelf: the whole lot goes to the shelf
Ürünün bu depoda rafı yok: bir raf seçin veya yazın (ör. ANA:A1-1) || The product has no shelf in this warehouse: choose or type one (e.g. ANA:A1-1)
Yeni partiler || New lots
Etiketleri yazdır (PDF) || Print labels (PDF)
Ürünün tanımlı rafı yok: ilk adresleme rafı tanımlar || The product has no assigned shelf: the first putaway assigns it
Parti, ürün ve adres etiketleri — PDF olarak || Lot, product and location labels — as PDF
Atlanacak etiket (A4) || Labels to skip (A4)
PDF oluştur || Create PDF
seçili || selected
Bir adresteki ürünleri seçip başka rafa taşıyın || Select products in a location and move them to another shelf
Getir || Load
Planlı bakım için ayrılan parçalar || Parts set aside for planned maintenance
Yeni rezervasyon || New reservation
Eldeki || On hand
Eksik || Short
Gecikmiş || Late
Kör sayım, sayım açma, fark onayı ve geçmiş || Blind count, opening counts, approving differences and history
Seçilenleri sayıma aç || Open the selected for counting
Sayım doğruluğu || Count accuracy
Sayımı iptal et || Cancel the count
Makine / hat başı: alana ver, tüket, iade || At the machine / line: issue to area, consume, return
Geri alma nedeni || Reason for undo
Kullanıcı, ayar ve tanım değişiklikleri · silinemez || User, setting and definition changes · cannot be deleted
Raf ve alan adresleri || Shelf and area locations
Adres ekle || Add location
Toplu adres oluştur || Create locations in bulk
Sıralar (ör. A B C) || Rows (e.g. A B C)
Bölme || Bays
Kat || Levels
Raf ömrü (ay) || Shelf life (months)
Barkodlar (her satıra bir) || Barcodes (one per line)
Tanımlı adresler || Assigned locations
Muadil stok kodları (virgülle) || Equivalent stock codes (comma separated)
Fotoğrafı kaldır || Remove photo
Kategori, stok kodu öneki ve teknik alanlar || Category, stock code prefix and technical fields
Önek || Prefix
Teknik alanlar (Etiket | tip | birim — her satıra bir) || Technical fields (Label | type | unit — one per line)
Min = kritik seviye, hedef = doldurma miktarı || Min = critical level, target = refill quantity
Kullanıma göre öneri || Suggestion from usage
Seçilenleri uygula || Apply the selected
Şimdiki || Current
Önerilen || Suggested
Kuralsız ürünler de || Also products without a rule
Makine / hat bilgisi ve uyan parçalar || Machine / line information and fitting parts
Parçalar || Parts
Parça ekle || Add part
Hesaplar, roller ve yetkiler || Accounts, roles and permissions
Web arayüzüne girebilir || May sign in to the web UI
İlk girişte parolasını değiştirsin || Must change the password at the first sign-in
Geçici parola (kullanıcıya iletin) || Temporary password (pass it on to the user)
Hesap aktif || Account active
Emin misiniz? || Are you sure?
Tamam || OK
Sayılıyor || Being counted
Sayfa verisi || Page data
Kayıt || Save
Excel indirildi || Excel downloaded
Etiket PDF'i || Labels PDF
Etiket PDF'i bu sunucuda üretilemiyor || Label PDFs cannot be produced on this server
Geri alma nedenini listeden seçin || Choose the reason for undo from the list
Rafı seçin || Choose the shelf
Fotoğraf en fazla 10 MB olabilir || The photo can be at most 10 MB
Excel dosyası boş veya 20 MB'tan büyük || The Excel file is empty or larger than 20 MB
Miktar sayı olmalı || The quantity must be a number
Ürün bulunamadı — masaüstünde Ürünler → Yeni ürün ile tanımlayın || Product not found — define it with Products → New product
{} giriş alanında değil (şu an {}); taşımak için Taşı / transfer || {} is not in receiving (now at {}); use Move / transfer to move it
Parti kodu verildi: {} || Lot code assigned: {}
Rezervasyon güncellendi || Reservation updated
Sayım iptal edildi || Count cancelled
Sayım onaylandı ve stoğa işlendi || Count approved and posted to stock
Raf yeniden sayıma açıldı || Shelf opened for recount
Adres eklendi: {} || Location added: {}
Fotoğraf kaldırıldı || Photo removed
Kural kaldırıldı || Rule removed
{} ürüne önerilen min / max uygulandı || Suggested min / max applied to {} products
Kullanıcı oluşturuldu · {} || User created · {}
Geçici parola verildi; kullanıcı ilk girişte değiştirir || Temporary password set; the user changes it at the first sign-in
Hesabın kilidi açıldı || Account unlocked
{} kullanılmadan döndü → {} || {} returned unused → {}
Kritik stok, kullanım ve son hareketler || Critical stock, usage and recent movements
Adres ve parti bazında anlık stok || Current stock by location and lot
Parçanın yolu: giriş → ana depo → küçük depo → alan || A part's path: receiving → main → line-side store → area
Bütün stok hareketleri (geri alınanlar üstü çizili) || All stock movements (undone ones struck through)
Kullanım, eksik, değişim sıklığı ve diğer raporlar || Usage, shortages, replacement frequency and other reports
Ekipman kataloğu ve depolardaki miktarlar || Equipment catalogue and the quantities in the stores
Bugün hareket || Movements today
Son 30 gün kullanım || Usage in 30 days
Son 30 gün makine || Machines in 30 days
Giriş / çıkış (14 gün) || In / out (14 days)
Kritik ve uyarıdaki ürünler || Products at critical / warning
Yok || None
Başlangıç || Start
Bitiş || End
Excel indir || Download Excel
ürün || products
Rapor Excel indirildi || Report Excel downloaded
min || min
Sunucu yönetimi || Server management
Açık oturumlar, erişim kaydı, başlat / durdur || Open sessions, access log, start / stop
Web sunucusu || Web server
Telefon / tablet / tarayıcı erişimi: durum, açık oturumlar ve erişim kaydı || Phone / tablet / browser access: status, open sessions and access log
Kapalı || Off
Bu oturumda kullanılamıyor || Not available in this session
Başlat ile açın || Turn it on with Start
Açık oturum || Open sessions
Bugün istek || Requests today
{} farklı IP · {} kullanıcı || {} different IPs · {} users
taşıma, alan, tüketim, iade, sayım || move, area, consume, return, count
Hatalı / reddedilen giriş (bugün) || Failed / refused sign-ins (today)
hatalı parola veya izinsiz hesap || wrong password or account without access
Bağlantı || Connection
Telefonda bu adresi açın veya QR'ı okutun. Port değişirse sunucu yeniden başlar. || Open this address on the phone or scan the QR. Changing the port restarts the server.
Portu uygula || Apply port
Kayıtlar {} gün saklanır. Sayfa dosyaları (görsel, stil) kaydedilmez. || Records are kept for {} days. Page files (images, styles) are not logged.
Web'e giriş yapmış cihazlar. Kapatılan oturumdaki cihaz yeniden giriş yapmak zorunda kalır. || Devices signed in to the web. A device whose session is ended must sign in again.
Oturumu kapat || End session
Tümünü kapat || End all
Yeniden başlat || Restart
Başlat || Start
Durdur || Stop
Girişler || Sign-ins
Hatalar || Errors
IP, cihaz, ayrıntı ara… || Search IP, device, detail…
Açık oturumlar || Open sessions
Erişim kaydı || Access log
Erişim kaydı · {} || Access log · {}
IP adresi || IP address
Cihaz || Device
İstek || Requests
Sonuç || Result
Süre (ms) || Time (ms)
Sunucu kapalı || Server is off
port {} · {} sa {} dk || port {} · {} h {} min
Sunucu kapalı. Başlat'a basın; ilk açılışta Windows güvenlik duvarı izin isterse 'Özel ağlar' için izin verin. || The server is off. Press Start; if the Windows firewall asks on first start, allow it for 'Private networks'.
Web sunucusunu durdur || Stop the web server
Açık oturumlar kapanır; cihazlar işlem yapamaz. Durdurulsun mu? || Open sessions end; devices cannot work. Stop it?
Oturumları kapat || End sessions
Bütün web oturumları kapatılsın mı? || End all web sessions?
Önce bir oturum seçin || Select a session first
{} oturum kapatıldı || {} sessions ended
Web sunucusu yeniden başlatıldı || Web server restarted
Sertifika: || Certificate:
geçerlilik || valid until
Sunucunun açık olup olmadığı, ne zamandan beri çalıştığı, bugünkü istek / işlem sayısı ve hatalı girişler. Başlat / Durdur ve Yeniden başlat buradadır; port değişince sunucu yeniden başlar. || Whether the server is on, since when, today's requests / operations and failed sign-ins. Start / Stop and Restart are here; changing the port restarts the server.
Telefonda açılacak adresler ve QR. İlk bağlantıda tarayıcı sertifika uyarısı verir: bu bilgisayarın kendi sertifikasıdır, parmak izi burada yazar. || The addresses to open on a phone, and the QR. On the first connection the browser warns about the certificate: it is this computer's own, its fingerprint is shown here.
Web'e giriş yapmış kullanıcılar: IP adresi, cihaz, giriş ve son etkinlik zamanı. Şüpheli bir oturumu seçip Oturumu kapat ile sonlandırın; cihaz yeniden giriş yapmak zorunda kalır. || Users signed in to the web: IP address, device, sign-in and last activity time. Select a suspicious session and end it with End session; the device must sign in again.
Girişler (hatalı ve reddedilenler dahil), işlemler ve hatalar; kim, hangi IP ve cihazdan, sonuç ve süre. Süzgeçler: dönem, Önemli / Girişler / Hatalar, kullanıcı, arama. 90 gün saklanır; Excel'e aktarılabilir. || Sign-ins (including failed and refused ones), operations and errors; who, from which IP and device, result and time. Filters: period, Important / Sign-ins / Errors, user, search. Kept for 90 days; can be exported to Excel.
Sayfa açıldı || Page opened
Giriş reddedildi (izin yok) || Sign-in refused (no access)
Oturum yönetici tarafından kapatıldı || Session ended by an administrator
Oturum kontrolü || Session check
Ürün arama || Product search
Etiket okutma || Label scan
Kaynak listesi || Source list
Hedef listesi || Target list
Makine listesi || Machine list
Sayım listesi || Count list
Sayım satırları || Count lines
Dil dosyası || Language file
Web girişi || Web sign-in
Web girişi reddedildi || Web sign-in refused
Web oturumu kapatıldı || Web session ended
Web arayüzü || Web UI
Açık. || On.
Telefonda / tablette bu adresi açın (veya QRı okutun): || Open this address on the phone / tablet (or scan the QR):
İlk bağlantıda tarayıcı bağlantının gizli olmadığını söyler: bu bilgisayarın kendi sertifikasıdır, Gelişmiş → Devam et ile geçin. || On the first connection the browser says the connection is not private: it is this computer's own certificate — continue with Advanced → Proceed.
Sertifika parmak izi (SHA-256): || Certificate fingerprint (SHA-256):
Uygulama açıkken çalışır; pencere kapalıyken de çalışması için Arka planda çalışma açık olmalı. || It runs while the app runs; to keep it running with the window closed, 'Run in background' must be on.
Web arayüzü (telefon / tablet / tarayıcı) || Web UI (phone / tablet / browser)
Bu bilgisayar aynı ağdaki cihazlara güvenli (https) bir web arayüzü sunar: taşıma, alana verme, tüketim, iade, stok sorgu ve sayım. Yalnız Kullanıcılar ekranında 'Web arayüzüne girebilir' işaretli kullanıcılar, kendi yetkileriyle girer. || This computer serves a secure (https) web UI to devices on the same network: move, issue to area, consume, return, stock lookup and counting. Only users marked 'May sign in to the web UI' on the Users screen can sign in, with their own permissions.
Kapalı. Açmak için kutuyu işaretleyip Uygula'ya basın. İlk açılışta Windows güvenlik duvarı izin isteyebilir: 'Özel ağlar' için izin verin. || Off. Tick the box and press Apply to turn it on. On first start the Windows firewall may ask for permission: allow it for 'Private networks'.
Web arayüzünü aç (bu bilgisayarda) || Turn on the web UI (on this computer)
Uygula || Apply
Web arayüzü açık || Web UI is on
Web arayüzü bu oturumda kullanılamıyor || The web UI is not available in this session
Web arayüzü başlatılamadı (port {}): {} || The web UI could not start (port {}): {}
Masaüstü uygulamadaki kullanıcı adı ve parolanız. Web izni Kullanıcılar ekranından verilir. || Your user name and password from the desktop app. Web access is granted on the Users screen.
Akış || Flow
Giriş ve adresleme masaüstünde yapılır. || Receiving and putaway are done on the desktop.
Ana depodan küçük depoya gönder; gerekirse geri al veya rafı değiştir || Send from the main warehouse to the line-side store; bring back or change the shelf if needed
Küçük depodan makineye / hatta ver (henüz tüketilmez) || Hand out from the line-side store to a machine / line (not consumed yet)
Kullanılan parçayı stoktan düş (makine seçilir) || Deduct the used part from stock (machine is chosen)
Stok sorgu || Stock lookup
Ürünü ara: nerede, ne kadar, fotoğraf || Find a product: where, how much, photo
Açık sayımları kör say || Blind-count the open counts
Sorgu || Lookup
Etiketi okutun veya kodu yazın, sonra Enter || Scan the label or type the code, then Enter
Kamera || Camera
Ürün ara || Find product
Stok kodu, ad, marka, üretici kodu… || Stock code, name, brand, maker code…
Makineyi seçin || Choose the machine
parti || lot
mevcut || available
Açık sayım yok. Yönetici sayım açtığında burada görünür. || No open counts. They appear here when a manager opens one.
Kör sayım: raftaki miktarı sayıp yazın. || Blind count: count what is on the shelf and enter it.
Bütün satırları sayıp yazın || Count and enter every line
Sayım gönderildi || Count submitted
fark || difference
Sonuç yok || No results
Bu tarayıcı kamerayla okumayı desteklemiyor — Chrome / Edge kullanın veya el okuyucu ile okutun. || This browser cannot scan with the camera — use Chrome / Edge or a handheld scanner.
Kamera için güvenli bağlantı (https) gerekli. || The camera needs a secure (https) connection.
Etiketi çerçeveye getirin || Bring the label into the frame
Bağlantı hatası — sunucuya ulaşılamıyor || Connection error — the server cannot be reached
Sunucuya ulaşılamıyor. Ekrandaki bilgiler güncel olmayabilir. || The server is unavailable. The information on this screen may be out of date.
Panel güncellenemedi. Son yüklenen bilgiler gösteriliyor. || The dashboard could not be refreshed. Showing the last loaded data.
Sunucudan geçerli bir yanıt alınamadı. || The server did not return a valid response.
İşlemin sonucu doğrulanamadı. Tekrar denemeden önce kayıtları kontrol edin. || The outcome could not be confirmed. Check the records before retrying.
Tekrar dene || Try again
Hedefi seçin || Choose the target
Alana yalnızca küçük depodan verilir. || Items are issued to an area only from the line-side store.
Yükleniyor… || Loading…
kalem || items
açan || opened by
Fotoğraf yok || No photo
Yeni ürün okut || Scan another product
hedef || target
Bu hesabın web erişimi yok — yöneticiden Kullanıcılar ekranında izin isteyin || This account has no web access — ask an administrator to allow it on the Users screen
Önce masaüstü uygulamada parolanızı değiştirin || First change your password in the desktop app
Oturum yok veya süresi doldu — yeniden giriş yapın || No session or it has expired — sign in again
İstek reddedildi || Request refused
İstek çok büyük || Request too large
Geçersiz istek || Invalid request
Bulunamadı || Not found
Sunucu hatası — ayrıntı uygulama günlüğünde || Server error — details are in the app log
Etiket boş || The label is empty
Bu bir raf etiketi; parçanın etiketini okutun || This is a shelf label; scan the part's label
Hedef rafı seçin || Choose the target shelf
Sayım satırı bu rafa ait değil || The count line does not belong to this shelf
Raftaki bütün satırları sayın || Count every line on the shelf
Bilinmeyen işlem || Unknown operation
{} rafta değil{} — taşıma raftan yapılır || {} is not on a shelf{} — moves are made from a shelf
{} küçük depoda değil{} — alana yalnızca küçük depodan verilir; önce Taşı ile gönderin || {} is not in the line-side store{} — items are issued to an area only from the line-side store; send it there with Move first
{} alanda da depoda da yok{} || {} is neither in the area nor in the store{}
{} ekipman alanında değil{} || {} is not in an equipment area{}
 (şu an {}) ||  (now at {})
{} → {}:GIRIS (iade) || {} → {}:GIRIS (return)
Web arayüzüne girebilir (telefon / tablet / tarayıcı) || May sign in to the web UI (phone / tablet / browser)
Ayarlar → Web arayüzü açıkken bu kullanıcı tarayıcıdan aynı yetkilerle giriş yapabilir || While Settings → Web UI is on, this user can sign in from a browser with the same permissions
Satıra çift tıklayın (veya Ürün bilgisi düğmesi): ad, teknik bilgiler, fotoğraf; ana depo, küçük depo ve alandaki miktar; adres ve parti listesi, kurallar, makineler ve son hareketler. Düzenle ile ürün kartı açılır. || Double-click a row (or the Product info button): name, technical data, photo; quantities in the main warehouse, line-side store and area; locations and lots, rules, machines and recent movements. Edit opens the product card.
Yer || Place
Makine / ref || Machine / ref
Kurallar ve makineler || Rules and machines
Teknik bilgiler || Technical data
Barkod: || Barcode:
Teknik bilgi girilmemiş. || No technical data entered.
yolda {} || in transit {}
partisiz || no lot
Hareket yok || No movements
{} (geri alındı) || {} (undone)
Tanımlı raflar || Assigned shelves
Stok kuralları (min / hedef) || Stock rules (min / target)
Kural tanımlı değil. || No rules defined.
Muadil ürünler || Equivalent products
Fotoğraf yok — Ürünler → Düzenle ile eklenebilir || No photo — add one with Products → Edit
Seçili ürünün bilgi sayfası: stok, adres, parti, fotoğraf (çift tıklama da açar) || Info page of the selected product: stock, locations, lots, photo (double-click also opens it)
PASİF || INACTIVE
makinede / hatta || at machines / lines
kural yok || no rule
min {} — kritik || min {} — critical
min {} / hedef {} || min {} / target {}
1 · Giriş || 1 · Receiving
2 · Ana depo || 2 · Main warehouse
3 · Küçük depo || 3 · Line-side store
4 · Alan || 4 · Area
küçük depoda || in line-side store
Küçük depoda stoğu olan ürün yok (önce Taşı ile küçük depoya gönderin) || No products in the line-side store (first send them there with Move)
{} küçük depoda yok (alana yalnızca küçük depodan verilir; önce Taşı ile gönderin) || {} is not in the line-side store (items are issued to an area only from the line-side store; send it there with Move first)
Giriş alanında adreslenecek ürün yok || Nothing in receiving to put away
Alanda bekleyen ürün yok || Nothing waiting in areas
Depoda stoğu olan ürün yok || No products with stock
Rafta stoğu olan ürün yok || No products with shelf stock
Kullanıma çıkmış ve dönmemiş ürün yok || No issued products awaiting return
QR okut: ürün etiketi (stok kodu & üretici kodu & parti & adet) veya adres etiketi, sonra Enter || Scan QR: product label (stock code & manufacturer code & lot & qty) or location label, then Enter
Stok kodu, üretici kodu veya ad yazarak ara… || Search by stock code, manufacturer code or name…
Hasarlı (karantinaya al) || Damaged (quarantine)
İş emri / makine / irsaliye (isteğe bağlı) || Work order / machine / delivery note (optional)
Not (isteğe bağlı) || Note (optional)
Teslim alan (teknisyen adı) || Received by (technician name)
İş emri no (isteğe bağlı) || Work order no. (optional)
İşlemi kaydet || Save
Adresleme bekleyenler || Awaiting putaway
Satıra tıklayın: ürün ve giriş alanı seçilir, sonra rafı seçin || Click a row: product and receiving area are selected, then choose the shelf
Ürün bilgisi || Product info
Alanda bekleyenler || Waiting in areas
'{}' makine listesine eklendi || '{}' added to the machine list
<br>Sipariş <b>{}</b>'ye bağlanacak (bekleyen {}). || <br>Will be linked to order <b>{}</b> ({} outstanding).
— Siparişe bağlı değil — || — Not linked to an order —
{} · Teslim alan · iş emri || {} · Received by · work order
(parti {}) || (lot {})
Kalan: {} {}. || Remaining: {} {}.
adres değişimi || location change
{} → <b>{}</b>: {}{} taşınacak · {}, tek adımda.{} || {} → <b>{}</b>: {}{} will be moved · {}, in one step.{}
{} adresinden {}{} <b>depodan çıkacak</b> (tüketim).{} || From {}, {}{} <b>will leave the store</b> (consumption).{}
{} adresinden {}{} → <b>{}</b> alanına verilecek; kullanılabilir stoktan düşer.{} || From {}, {}{} → will be issued to area <b>{}</b>; deducted from available stock.{}
Kullanılmadan dönen {} → <b>{}</b> adresine girecek (yeni parti kodu). || Unused return {} → will enter <b>{}</b> (new lot code).
✓ Kaydedildi: {} || ✓ Saved: {}
Geri alındı: {} · {} {} {} || Undone: {} · {} {} {}
Yeni ürün tanımlandı; şimdi miktar ve rafı girip kaydedin, ardından etiketini basın || New product defined; now enter quantity and shelf, save, then print its label
{} kaydedildi || {} saved
Bu işlemi iptal et (ters kaydı yazılır) || Cancel this operation (a counter-entry is written)
Makine listesine ekle || Add to machine list
Sistemde olmayan ürünü tanımla; kabulden sonra etiketini bas || Define a product not in the system; print its label after receipt
Kaynak adres || Source location
Hedef adres || Target location
Sipariş || Order
Referans / not || Reference / note
Nerede || Where
Tanımlı raf || Assigned shelf
<br>⚠ Bu ürünü bekleyen {} açık sipariş var; bağlamak için Sipariş alanından seçin. || <br>⚠ {} open orders await this product; choose one in the Order field to link it.
⚠ Bekleyenden {} fazla geliyor. || ⚠ {} more than outstanding is arriving.
Bu işlem için yetkiniz yok || You do not have permission for this operation
İrsaliye / iş emri (isteğe bağlı) || Delivery note / work order (optional)
Ne için: arıza, periyodik bakım, değişim… || Purpose: breakdown, periodic maintenance, replacement…
{} · Makine · ne için || {} · Machine · purpose
Ürünü seçin: QR etiketini okutun veya listeden yazarak arayın. || Select the product: scan its QR label or type to search the list.
Ürün listede yok. || The product is not in the list.
Nereye konacağını seçin. || Choose where to put it.
{}{} zaten <b>{}</b> adresinde; aynı adrese ikinci kez adreslenemez. Başka bir hedef adres seçin. || {}{} is already at <b>{}</b>; it cannot be put away to the same location again. Choose another target.
Hangi <b>makine / hat</b> için kullanılacağını seçin — kullanım raporları bu bilgiyle hazırlanır. || Choose which <b>machine / line</b> it is for — usage reports are built from this.
Parçayı <b>teslim alan</b> kişiyi yazın. || Enter the person <b>receiving</b> the part.
Adresleme aynı depodaki bir rafa yapılır ({}:…). || Putaway goes to a shelf in the same warehouse ({}:…).
'{}' geçerli bir adres değil. Listeden seçin veya DEPO:RAF biçiminde yazın (ör. {}:A1-1). || '{}' is not a valid location. Choose from the list or type WAREHOUSE:SHELF (e.g. {}:A1-1).
{} adresi tanımlı değil; yeni adresi yönetici / depo sorumlusu açabilir. || Location {} is not defined; an administrator / engineer can create it.
Bu üründen çıkış yapılmış ve henüz dönmemiş miktar <b>{} {}</b>; daha fazlası geri dönemez ({} girildi). || The issued and not yet returned quantity of this product is <b>{} {}</b>; no more can return ({} entered).
{} adresindeki {}{}: sistemde {}, sayılan <b>{}</b> → <b>{} {} {}</b> olarak düzeltilecek. || {1}{2} at {0}: system {3}, counted <b>{4}</b> → will be corrected by <b>{5} {6} {7}</b>.
{} → <b>{}:GIRIS</b> (giriş alanı) girecek · parti kodu yok, rafa yerleştirirken (Adresleme) verilir. Kaydedince giriş etiketini basın. || {} → will enter <b>{}:GIRIS</b> (receiving area) · no lot code yet, it is given at putaway. Print the receiving label after saving.
Uyarılara rağmen kaydet || Save despite warnings
Listeden seçin veya yeni raf yazın (ör. ANA:A1-1) || Choose from the list or type a new shelf (e.g. ANA:A1-1)
<br><b>Tanımlı adres:</b> {} || <br><b>Assigned location:</b> {}
<br><b>Tanımlı adres:</b> <span style='color:{}'>yok — ilk adresleme tanımlar</span> || <br><b>Assigned location:</b> <span style='color:{}'>none — the first putaway assigns it</span>
{} adresi yok; kayıtta yeni raf adresi olarak oluşturulacak. Yazımı kontrol edin. || Location {} does not exist; it will be created as a new shelf on save. Check the spelling.
Ürün henüz rafa yerleştirilmemiş; doğrudan giriş alanından çıkıyor. || The product is not shelved yet; it is being issued directly from receiving.
Daha eski parti var: {} ({}). FIFO'ya göre önce o kullanılmalı. || There is an older lot: {} ({}). By FIFO it should be used first.
{} dk önce {} {} ({}) || {} min ago {} {} ({})
Olağandışı büyük miktar: bu ürünün ortalama girişi {} {}. Miktarı kontrol edin (fazladan sıfır?). || Unusually large quantity: this product's average receipt is {} {}. Check the quantity (an extra zero?).
Kullanılan 0 girildi: alandaki ürünün tamamı depoya iade edilecek. || Used entered as 0: everything in the area will be returned to store.
Sistem verir: {} || System assigns: {}
Tüm partiler (adres toplamı) || All lots (location total)
Otomatik — en eski parti önce || Automatic — oldest lot first
Alanda: {} — kullanılan miktar {}'den fazla olamaz || In area: {} — used quantity cannot exceed {}
Alanda: {} → kullanılan {}, depoya iade {} || In area: {} → used {}, returned to store {}
Bu işlemde parti kodu kullanılmaz (parti kodunu sistem verir) || This operation does not use a lot code (the system assigns it)
{} partisi stokta yok (tükenmiş, çıkmış veya kod hatalı) || Lot {} is not in stock (used up, issued or wrong code)
Parti {} · {} · {} {} (tamamı) || Lot {} · {} · {} {} (all)
Stok kodu bulunamadı veya ürün pasif: {} || Stock code not found or product inactive: {}
Bu işlemde kullanılamaz || Cannot be used in this operation
Etiketteki üretici kodu ({}) bu ürünün kaydındaki koddan ({}) farklı. Ürün stok koduna göre seçildi: {} — etiketi kontrol edin. || The manufacturer code on the label ({}) differs from this product's record ({}). The product was selected by stock code: {} — check the label.
Üretici kodu uyuşmuyor || Manufacturer code mismatch
Okutulan: {} · parti {} || Scanned: {} · lot {}
{} partisi zaten {} adresinde; tekrar adreslenemez || Lot {} is already at {}; it cannot be put away again
Önce listeden bir ürün seç || Select a product from the list first
Ürün değişti; adres ve miktarı kontrol edip tekrar kaydet || The product changed; check location and quantity and save again
Makine / hat boş: parçanın nerede kullanılacağını yazın || Machine / line is empty: enter where the part will be used
· parti {} || · lot {}
{} yeni parti oluştu: etiketleri basıp kutulara yapıştırın || {} new lots created: print the labels and stick them on the boxes
'{}' makine / hat listesine eklensin mi? || Add '{}' to the machine / line list?
(Yazımı kontrol edin: raporlar bu adla toplanır.) || (Check the spelling: reports are grouped by this name.)
{} giriş alanında yok — adreslenecek stok yok (zaten rafta olabilir) || {} is not in receiving — nothing to put away (it may already be shelved)
{} ekipman alanında yok || {} is not in an equipment area
{} rafta yok (girişteyse Adresleme ile rafa koyun) || {} is not on a shelf (if in receiving, shelve it with Putaway)
{} kullanıma çıkmamış veya hepsi dönmüş — geri dönecek miktar yok || {} was not issued or has all returned — nothing to return
Bekleyen {} ürün çeşidi || {} products waiting
Nereden alınacağını seçin || Choose where to take it from
'{}' makine listesinde yok. Listeden seçin || '{}' is not in the machine list. Choose from the list
Alandaki {} {} {}{}: <b>{}</b> kullanıldı sayılacak, <b>{}</b> {} giriş alanına dönecek. || {} {} {}{} in the area: <b>{}</b> will count as used, <b>{}</b> will return to {} receiving.
{} adresinde sistem de {} {} diyor — düzeltme gerekmez. || The system also shows {1} {2} at {0} — no correction needed.
depolar arası transfer ( || transfer between warehouses (
Küçük depo hedefi aşılır: {} + {} > hedef {}. || Line-side store target exceeded: {} + {} > target {}.
{} rafında başka ürün var: {}. Karışmaması için kontrol edin. || Shelf {} holds another product: {}. Check to avoid mixing.
. Aynı teslimatı ikinci kez girmediğinizden emin olun. || . Make sure you are not entering the same delivery twice.
Büyük sayım farkı ({} → {}). Yeniden sayıp emin olun. || Large count difference ({} → {}). Recount to be sure.
{}   (bu adreste yok) || {}   (not at this location)
Alanda bu üründen stok yok || No stock of this product in the area
· {} etiket, toplam {} {} || · {} labels, total {} {}
{} partisi şu an {} adresinde; bu işlemin kaynağı olamaz || Lot {} is currently at {}; it cannot be the source of this operation
{} partisi stokta yok (tükenmiş veya çıkmış) || Lot {} is not in stock (used up or issued)
Yazılan metin bir ürünle eşleşmiyor; ürünü listeden seç || The text does not match a product; choose the product from the list
Bu işlemi {} sn önce aynen kaydettiniz. İkinci kez kaydetmek istiyorsanız düğmeye tekrar basın. || You saved exactly this operation {} s ago. To save it a second time, press the button again.
Dikkat: {}. Yine de vermek için düğmeye tekrar basın. || Attention: {}. To issue anyway, press the button again.
— ilk adresleme || — first putaway
{} · {} · bekleyen {} || {} · {} · outstanding {}
Hangi alana || To which area
Hangi rafa || To which shelf
Artan hangi depoya || Remainder to which warehouse
Hangi depoya || To which warehouse
: bu ürün için stoklu adres yok. || : no location with stock for this product.
veya yanındaki + ile ekleyin. || or add it with the + next to it.
(yeni makineyi depo sorumlusu ekler). || (an engineer adds new machines).
{} alanında bu üründen{} stok yok. || No stock of this product{1} in area {0}.
Alanda yalnızca <b>{} {}</b> var; kullanılan bundan fazla olamaz. || The area holds only <b>{} {}</b>; used cannot be more than that.
{} adresinde yalnızca <b>{} {}</b> var{}; {} istendi. || {} holds only <b>{} {}</b>{}; {} requested.
Parti kodu şimdi verilir; raf etiketini basın. || The lot code is given now; print the shelf label.
<br><br><b>Ürünün QR'ı / etiketi yok mu?</b> İlk girişte ürünü <b>Yeni ürün</b> ile tanımlayın (ya da barkodunu / üretici kodunu okutun). Kaydedince etiketi burada basılır; sonraki tüm işlemler o QR ile yapılır. || <br><br><b>Product has no QR / label?</b> On first receipt define it with <b>New product</b> (or scan its barcode / manufacturer code). After saving, its label is printed here; all later operations use that QR.
· {} parti) || · {} lots)
Bu işlemden sonra {} depoda {} {} kalır; kritik seviye (min {}) ve altı. || After this operation {1} {2} will remain in the {0} store; at or below critical level (min {3}).
Bu ürün yakın zamanda stoğa eklendi: || This product was added to stock recently:
'{}' kayıtlı değil — yeni ürün olarak tanımlayın || '{}' is not registered — define it as a new product
Tanınmayan barkod: {} || Unknown barcode: {}
Stok eklendi · {}:GIRIS · Adresleme ile rafa yerleştirin || Stock added · {}:GIRIS · shelve it with Putaway
Adreslendi · {} → {} · parti {} || Put away · {} → {} · lot {}
girişte || in receiving
dönebilir || can return
· GECİKTİ || · OVERDUE
Makine / hat (boşsa alana verilirken yazılan) || Machine / line (if empty, the one entered when issuing to the area)
Önerilen toplama: || Suggested pick:
(eksik {}) || ({} short)
Barkod {} ürüne bağlandı || Barcode linked to product {}
· sipariş {} || · order {}
Kategorisiz || No category
Stokta yok — muadil: || Out of stock — equivalent:
Muadil: || Equivalent:
'{}' barkodu kayıtlı değil. || Barcode '{}' is not registered.
Seçili ürüne ({}) bağlansın mı? Sonraki okutmalarda bu ürün gelir. || Link it to the selected product ({})? Later scans will bring up this product.
Hayır: yeni ürün olarak tanımla || No: define as a new product
tedarikçi — || supplier —
küçük || line-side
ana || main
{} kullanıldı, {} iade edildi || {} used, {} returned
Büyük fark ({} → {}): stok değişmedi, sayım #{} başka bir mühendis / yönetici onaylayınca işlenecek || Large difference ({} → {}): stock unchanged, count #{} will be applied when another engineer / administrator approves
Onaya gönderildi || Sent for approval
Sayım sistemle aynı, düzeltme gerekmedi || Count matches the system, no correction needed
Büyük fark ve adreste birden çok parti var: Sayım sayfasında parti parti sayın (fark onaya gider) || Large difference and several lots at the location: count lot by lot on the Counting page (the difference goes for approval)
Eksik parçaların sipariş takibi · gelen mal İşlemler → Stok ekle'de siparişe bağlanır || Order tracking for shortages · incoming goods are linked to the order in Operations → Add stock
Satır yok — ürün ekleyin veya 'Eksikleri ekle' || No lines — add products or 'Add shortages'
Yeni sipariş || New order
Beklenen tarih || Expected date
Not / talep no (isteğe bağlı) || Note / request no. (optional)
Ürün ekle (stok kodu / ad)… || Add product (stock code / name)…
Siparişi oluştur || Create order
Sipariş satırları || Order lines
Mal geldi → Stok ekle || Goods arrived → Add stock
İptal et || Cancel order
— 'Yeni sipariş' ile eksik parçaları sipariş edin || — order shortages with 'New order'
Satırı sil || Delete line
Ana depoda siparişi verilmemiş eksik parça yok || No unordered shortages in the main warehouse
Sipariş no || Order no.
Beklenen || Expected
Gelen / sipariş || Received / ordered
Gelen || Received
Kalan || Remaining
Seçili satırın ürünüyle Stok ekle açılır; sipariş kendiliğinden bağlanır || Opens Add stock with the selected line's product; the order is linked automatically
Eksik gelse de siparişi kapat (kalan beklenmez) || Close the order even if short (the rest is not awaited)
Hiç mal gelmediyse siparişi iptal et || Cancel the order if nothing arrived
Açık sipariş yok || No open orders
Sipariş yok || No orders
Soldan bir sipariş seçin || Select an order on the left
Sipariş oluşturuldu: {} || Order created: {}
Bu siparişte bekleyen kalem yok || No outstanding lines on this order
kapatılsın || be closed
iptal edilsin || be cancelled
{} {} mı? || Should {} {}?
kapatıldı || closed
iptal edildi || cancelled
· gecikti || · overdue
Tüm ekipman kataloğu: servo motor, motor, kayış, rulman, sensör… || Full equipment catalog: servo motors, motors, belts, bearings, sensors…
{} ürün işlendi ({} yeni), {} adet stok girişi yapıldı || {} products processed ({} new), {} pcs of stock entered
, {} üründe stok zaten vardı (eklenmedi) || , {} products already had stock (not added)
Dışa aktar || Export
Stok kodu, marka, üretici kodu, ad veya açıklama ara… || Search stock code, brand, manufacturer code, name or description…
Pasifleri göster || Show inactive
Excel dosyası seç || Choose Excel file
Ürün listesi kaydedildi || Product list saved
Aktarım uyarıları || Import warnings
Pasife al || Deactivate
Üretici kodu || Manufacturer code
Özellikler || Specifications
Ana depoda kullanılabilir || Available in main warehouse
Küçük depoda kullanılabilir || Available in line-side store
Ekipman alanında || In equipment areas
Tüm kategoriler || All categories
Aktifleştir || Activate
Önce bir ürün seç || Select a product first
Ürün kaydedildi || Product saved
Hareketi olan ürün pasife alınır, hiç hareketi yoksa silinir || A product with movements is deactivated; one with none is deleted
Ürün yeniden aktif || Product active again
Aktarım başarısız: {} || Import failed: {}
… ve {} satır daha || … and {} more rows
Ürün silindi || Product deleted
Ürün pasife alındı || Product deactivated
Yeterli || OK
Ne kadar, ne zaman, hangi makine için kullanıldı · eksikler · sayım farkları · Excel / PDF / yazdır || How much was used, when, for which machine · shortages · count differences · Excel / PDF / print
Bu ay || This month
Geçen ay || Last month
Son 30 gün || Last 30 days
Bu yıl || This year
Rapor seç || Choose report
Tüm depolar || All warehouses
gün hareketsiz || days idle
{}  ·  {}  ·  {} satır || {}  ·  {}  ·  {} rows
Excel kaydet || Save Excel
Rapor paketi kaydet || Save report pack
CSV kaydet || Save CSV
Excel, rapor paketi, CSV, PDF || Excel, report pack, CSV, PDF
Excel — bu rapor (grafikli) || Excel — this report (with charts)
Excel paketi — tüm raporlar, aynı dönem || Excel pack — all reports, same period
CSV — ham veri || CSV — raw data
PDF — yazdırılabilir rapor || PDF — printable report
Bu rapor anlık durumu gösterir; tarih aralığı kullanılmaz || This report shows the current status; the date range is not used
Önce bir rapor seçin || Choose a report first
Rapor Excel'e kaydedildi || Report saved to Excel
Rapor paketi kaydedildi || Report pack saved
Rapor CSV olarak kaydedildi || Report saved as CSV
Rapor PDF olarak kaydedildi || Report saved as PDF
Toplam  · || Total  ·
Bu ölçütlere uyan kayıt yok. || No records match these criteria.
İş emrine parça ayır · stok yerinden oynamaz, ayrılan miktar başka işe verilirken uyarılır || Reserve parts for a work order · stock does not move; issuing the reserved quantity elsewhere gives a warning
Parça ayır || Reserve part
Planlı bakım / iş emri için gereken parçayı şimdiden ayırın || Set aside the part needed for planned maintenance / a work order now
Ürün (stok kodu / ad) || Product (stock code / name)
İş emri no * || Work order no. *
Makine (isteğe bağlı) || Machine (optional)
Gerekli tarih || Required date
Ayır || Reserve
Ayrılan parçalar || Reserved parts
Ayırmayı kaldır || Release
Açık rezervasyon yok || No open reservations
Rezervasyon yok || No reservations
Depoda {} · ayrılmış {} · ayrılabilir {} {} || In store {} · reserved {} · reservable {} {}
{} ayrıldı · iş emri {} || {} reserved · work order {}
Makine || Machine
Gerekli || Required
Depoda / ayrılan || In store / reserved
Parça çıkışı başka yoldan yapıldıysa elle kapat || Close manually if the part was issued another way
Ayrılamadı || Could not reserve
Min = kritik seviye, Max = hedef seviye (transfer önerileri bu değere göre hesaplanır) || Min = critical level, Max = target level (transfer suggestions are based on it)
Değişiklikleri kaydet || Save changes
Kullanıma göre öner… || Suggest from usage…
Ürün ara… || Search product…
Kurallar kaydedildi || Rules saved
Kullanıma göre min / max önerisi || Min / max suggestion from usage
Hesapla || Calculate
Öneri yok (kullanım yok ya da kurallar zaten öneriyle aynı) || No suggestions (no usage or rules already match)
İşaretlileri uygula || Apply selected
Son 6 ayın kullanımından ana depo min / max önerisi || Main warehouse min / max suggestion from the last 6 months' usage
Ana depo min || Main min
Ana depo max || Main max
Küçük depo min || Line-side min
Küçük depo max || Line-side max
min = günlük ort. × (tedarik + emniyet) · max = min + günlük ort. × sipariş aralığı. Yalnız ana depo; kullanımı olmayan ürünlere dokunulmaz. || min = daily avg. × (lead time + safety) · max = min + daily avg. × order interval. Main warehouse only; products without usage are left untouched.
gün || days
Tedarik süresi || Lead time
Emniyet || Safety
Sipariş aralığı || Order interval
Günlük || Daily
Şimdiki min / max || Current min / max
Önerilen min / max || Suggested min / max
{} ürünün min / max değeri güncellendi || Min / max updated for {} products
Görünüm, stok eşikleri, yedekleme, bildirimler ve destek || Appearance, stock thresholds, backup, notifications and support
Stok ve denetim || Stock and audit
Veri ve yedek || Data and backup
Bildirim ve arka plan || Notifications and background
Destek || Support
Hakkında || About
Çalışma ortamı || Runtime
Arayüz, yazdırma, SVG || UI, printing, SVG
Veritabanı erişimi || Database access
Kamu malı || Public domain
Excel içe / dışa aktarma || Excel import / export
Görüntü (fotoğraf, etiket) || Imaging (photos, labels)
Simgeler || Icons
Tema ve vurgu rengi bu bilgisayarda hatırlanır || Theme, accent colour and language are remembered on this computer
Tema || Theme
Bu tema kendi vurgu rengini kullanır || This theme uses its own accent colour
Vurgu rengi || Accent colour
Office: Word'ün mavi düzeni · VS Açık / Koyu: Visual Studio'nun renk düzeni. Üst çubuktaki ay / güneş düğmesi açık ↔ koyu karşılığına geçer. || Office: Word's blue scheme · VS Light / Dark: Visual Studio's colour scheme. The moon / sun button in the top bar switches to the light ↔ dark counterpart.
Animasyonlar (sayfa geçişi, grafik ve sayaçlar) || Animations (page transitions, charts and counters)
Uyarı eşiği || Warning threshold
Kullanılabilir miktar ≤ min × çarpan olduğunda ürün 'Uyarı' durumuna geçer; ≤ min ise 'Kritik' || When available quantity ≤ min × multiplier the product goes to 'Warning'; ≤ min means 'Critical'
Sayım ve onay || Counting and approval
Fark ≥ max(adet eşiği, sistemin %'si) veya parti tamamen kayıpsa düzeltme onaya gider; onaylayan sayan kişi olamaz. Raflar A / B / C sınıfına göre bu aralıklarla sayılır. || If the difference ≥ max(quantity threshold, % of system) or a lot is entirely missing, the correction goes for approval; the approver cannot be the counter. Shelves are counted at these intervals by class A / B / C.
Veri tutarlılığı || Data consistency
Stok, hareket defterinden hesaplanır; anlık stok tablosu defterle karşılaştırılır. Arka planda saatte bir kendiliğinden de denetlenir. || Stock is calculated from the movement ledger; the stock table is compared with the ledger. It is also checked automatically every hour in the background.
Stok tutarlılığını kontrol et || Check stock consistency
Olası hataları denetle || Audit for possible errors
Veritabanı uygulama dışından değiştirilmedikçe defter ve anlık stok tablosu her zaman aynıdır; yanlış kayıt 19 veritabanı koruması tarafından engellenir. || Unless the database is changed outside the app, the ledger and stock table are always identical; wrong entries are blocked by 19 database guards.
Veri aktarımı || Data import
Excel'den ürün + stok aktar || Import products + stock from Excel
Yedekleme || Backup
Her gün ilk açılışta (ve arka planda) otomatik yedek alınır, son 14 gün saklanır || An automatic backup is taken at the first launch each day (and in the background); the last 14 days are kept
Şimdi yedek al… || Back up now…
Yedekten geri yükle… || Restore from backup…
Veri klasörünü aç || Open data folder
Veri klasörü: {} || Data folder: {}
Yedek kopyası (ikinci konum) || Backup copy (second location)
Günlük e-posta özeti || Daily email summary
Siparişsiz kritik stok, geciken sipariş, yaklaşan değişimler, giriş alanında bekleyenler — her gün bir kez || Unordered critical stock, overdue orders, upcoming replacements, items waiting in receiving — once a day
Etkin (ayarlanan saatten sonra gönderilir; pencere kapalıyken arka planda da) || Enabled (after the set time; also while the window is closed)
örn. smtp.office365.com, smtp.gmail.com || e.g. smtp.office365.com, smtp.gmail.com
Kullanıcı (genelde e-posta adresi) || User (usually the email address)
Parola / uygulama parolası || Password / app password
Gönderen (boşsa kullanıcı) || Sender (user if empty)
Alıcılar, virgülle: bakim@firma.com, sef@firma.com || Recipients, comma-separated: maintenance@company.com, chief@company.com
Haftalık Excel raporu da gönder (kullanım, eksikler, sayım farkları, son kullanma…) || Also send a weekly Excel report (usage, shortages, counts, expiry…)
Haftalık Excel raporu da gönder || Also send a weekly Excel report
Kullanım, eksikler, sayım farkları ve son kullanma tarihleri || Usage, shortages, count discrepancies and expiry dates
Deneme gönder || Send test
Arka planda çalışma || Running in the background
Bu bilgisayar için · yedek, yedek kopyası, e-posta özeti, stok uyarıları ve tutarlılık nöbeti pencere kapalıyken de sürer || For this computer · backup, backup copy, email summary, stock alerts and consistency watch continue while the window is closed
Pencere kapatılınca bildirim alanında çalışmaya devam et (oturum kapanır) || Keep running in the notification area after closing (signs out)
Windows açılınca arka planda başlat (giriş penceresi açılmaz) || Start in the background when Windows starts (no sign-in window)
Sorun bildirirken sistem bilgisini veya destek paketini gönderin || When reporting a problem, send the system info or a support pack
Sistem bilgisini kopyala || Copy system info
Destek paketi oluştur… || Create support pack…
İşlem günlüğünü aç || Open operation log
Sık karşılaşılanlar || Common issues
Sürüm {} || Version {}
Şema {} || Schema {}
GitHub sayfası || GitHub page
GitHub profili || GitHub profile
Proje deposu || Project repository
Güncelleme || Update
Ağ klasöründeki yeni sürüm arka planda kontrol edilir; internet gerekmez || New versions in the network folder are checked in the background; no internet needed
Güncelleme klasörü (ör. \\sunucu\paylasim\WarehouseManagement) || Update folder (e.g. \\server\share\WarehouseManagement)
Klasör seç… || Choose folder…
Şimdi kontrol et || Check now
Güncelle || Update
Neler yapar || What it does
Teknik bilgi || Technical info
Ana depo rafları, küçük depo stoku ve özel alanlar || Main warehouse shelves, line-side stock and special areas
Rafsız stok alanı || Stock area without shelves
alana yalnız küçük depodaki stok verilir || only stock in the line-side store can be issued to an area
Gelen ürünü giriş alanına alır; her kayıt bir parti kodu ve etiket alır. Ürün adı veya stok koduyla arayın ya da barkodu okutun. Eşleşme yoksa önceki seçim temizlenir. || Receive incoming goods into the receiving area. Each receipt gets a lot code and a label. Search by product name or stock code, or scan a barcode. An unmatched search clears the previous selection.
Raf yalnızca ana depoda oluşturulabilir || Shelves can only be created in the main warehouse
Ana depoda raf kodunu harf, bölme ve kat ile oluşturun (ör. A3-2). Küçük depoda ürünler raf adresi olmadan, miktarlarıyla izlenir. || In the main warehouse, use a letter, bay and level for each shelf (e.g. A3-2). The line-side store tracks quantities without shelf addresses.
Teknik ayrıntılar || Technical details
Ayar bölümü || Settings section
Açık kaynak bileşenler || Open source components
Bu uygulama aşağıdaki açık kaynak yazılımlarla geliştirilmiştir || This application is built with the following open source software
✕ {} adres/ürün/partide fark bulundu. || ✕ Differences found in {} location/product/lot rows.
Otomatik yedek: her gün ilk açılışta alınır, son 14 gün saklanır. Son: {} || Automatic backup: taken at the first launch each day, last 14 days kept. Last: {}
Son gönderim: {}. Parola Windows kullanıcınıza özel şifreli saklanır. || Last sent: {}. The password is stored encrypted for your Windows user.
Son kontrol: {} · 15 dakikada bir. Hemen çalıştırmak: simge → Şimdi kontrol et · kapatmak: simge → Çıkış. || Last check: {} · every 15 minutes. To run now: icon → Check now · to quit: icon → Exit.
Yedek kopyası klasörü (ağ klasörü / USB) || Backup copy folder (network folder / USB)
E-posta ayarları kaydedildi || Email settings saved
Deneme e-postası gönderildi: {} || Test email sent: {}
E-posta || Email
Sayım ayarları kaydedildi || Count settings saved
Güncelleme klasörü (ağ klasörü) || Update folder (network folder)
Eşik kaydedildi || Threshold saved
Excel seç || Choose Excel
Kayış kataloğu || Belt catalog
37 kalem konveyör bandı / senkron kayış, teknik özellikleriyle eklenecek (var olanlar güncellenir). || 37 conveyor belts / timing belts will be added with their technical specs (existing ones are updated).
Listedeki adetler başlangıç stoğu olarak Ana depo giriş alanına girilsin mi? (Yalnız hiç hareketi olmayan kalemlere girilir; sonra rafa taşıyın.) || Enter the listed quantities as opening stock in the main warehouse receiving area? (Only for items without movements; shelve them afterwards.)
Adetlerle yükle || Load with quantities
Yalnız katalog || Catalog only
Yedek klasörü || Backup folder
Yedek alındı: {} || Backup taken: {}
Sistem bilgisi panoya kopyalandı || System info copied to clipboard
Destek paketi || Support pack
Pakete sistem bilgisi, işlem günlükleri, hata kayıtları ve etiket şablonları eklenecek. || System info, operation logs, error logs and label templates will be added to the pack.
Veritabanının bir kopyası da eklensin mi? (Sorunun aynısını görmek için gerekebilir; stok verisi içerir. Parola özetleri kopyadan silinir.) || Also include a copy of the database? (May be needed to reproduce the problem; contains stock data. Password hashes are removed from the copy.)
Veritabanıyla || With database
Veritabanı olmadan || Without database
Destek paketi oluşturuldu || Support pack created
Geri yüklenecek yedek || Backup to restore
Veritabanı (*.db) || Database (*.db)
Geri yüklendi || Restored
Veritabanı geri yüklendi. || Database restored.
Önceki durumun yedeği: {} || Backup of the previous state: {}
Uygulama şimdi kapanacak. || The application will now close.
Çarpan || Multiplier
Girişte stok beklerken rafa kabul, mükerrer kayıt, adreslenmemiş giriş stoğu, açık alan… || Receipts to shelves while stock waits in receiving, duplicates, receiving stock not put away, open areas…
Konveyör bandı ve senkron kayış listesi teknik özellikleriyle; mevcut ürünler güncellenir || Conveyor and timing belt list with technical specs; existing products are updated
Seçilen yedeği doğrular; mevcut durumun güvenlik yedeğini alıp yerine koyar || Verifies the selected backup; takes a safety backup of the current state and replaces it
Şimdi kopyala || Copy now
Sunucu || Server
Güvenlik || Security
Port || Port
Saat || Time
Gönderen || Sender
Alıcılar || Recipients
Şimdiki özet ayarlanan alıcılara hemen gönderilir || The current summary is sent to the recipients right away
Sürümler, veritabanı durumu, yazıcılar — panoya || Versions, database status, printers — to the clipboard
Sistem bilgisi + işlem günlükleri + hata kayıtları + etiket şablonları (.zip) || System info + operation logs + error logs + label templates (.zip)
Tüm işlemler, uyarılar ve hatalar: logs/wms.log || All operations, warnings and errors: logs/wms.log
Destek paketi: sistem bilgisi, işlem günlükleri, hata kayıtları ve etiket şablonları. Veritabanı kopyası isteğe bağlıdır; kopyada parola özetleri silinir. || Support pack: system info, operation logs, error logs and label templates. The database copy is optional; password hashes are removed from it.
Stok ekranla uyuşmuyor || Stock does not match the screen
Ayarlar → Stok ve denetim → Stok tutarlılığını kontrol et; sonra rafı sayıp Stok düzeltme ile işleyin. || Settings → Stock and audit → Check stock consistency; then count the shelf and book it with Stock adjustment.
Yanlış işlem girdim || I entered a wrong operation
İşlemden sonra çıkan bildirimdeki 'Geri al' veya Hareketler → Geri al. Kayıt silinmez, ters kayıt yazılır. || 'Undo' in the notification after the operation, or Movements → Undo. Nothing is deleted; a counter-entry is written.
Etiket okunmuyor || Label does not scan
Etiketler → Son baskılar'dan aynı QR ile yeniden basın; okuyucunun klavye düzeni Windows'la aynı olmalı. || Reprint with the same QR from Labels → Recent prints; the scanner's keyboard layout must match Windows.
Uygulama açılmıyor || The application does not open
WarehouseManagement.exe --selftest ile kurulumu doğrulayın; error.log ve logs/wms.log dosyalarını destek paketiyle gönderin. || Verify the installation with WarehouseManagement.exe --selftest; send error.log and logs/wms.log with a support pack.
Bakım deposu için stok, adres ve kullanım takibi || Stock, location and usage tracking for a maintenance store
Paket || Package
Kaynak kod || Source code
Stok ekle → Adresleme || Add stock → Putaway
Giriş alanından tanımlı rafa, parti koduyla || From receiving to the assigned shelf, with a lot code
QR ile işlem || QR operations
Parti kodu veya etiket okut; ürün, adres, miktar dolar || Scan a lot code or label; product, location and quantity are filled in
Makine ve kullanım || Machines and usage
Makineye uyan parçalar, teslim alan, değişim sıklığı || Parts per machine, recipient, replacement frequency
Min altındakiler, önerilen miktar ve tahmini bitiş || Items below min, suggested quantity and estimated run-out
Tablet / el terminali için okut → kaydet || Scan → save for tablets / handhelds
Excel / PDF; kullanım, eksik, yaşlanan stok || Excel / PDF; usage, shortages, ageing stock
Güvence || Safeguards
Silinemez defter, 19 veritabanı koruması, saatlik nöbet || Permanent ledger, 19 database guards, hourly watch
Kör sayım, A/B/C planı, büyük farka iki kişi onayı || Blind count, A/B/C plan, two-person approval for large differences
Rezervasyon ve raf ömrü || Reservations and shelf life
İş emrine parça ayırma, son kullanma uyarısı || Reserving parts for work orders, expiry warnings
Arka plan || Background
Yedek, ağ / USB kopyası, günlük e-posta özeti || Backup, network / USB copy, daily email summary
{} {} (veritabanı şeması {}) || {} {} (database schema {})
© {} {}. Stok, hareket defterinden hesaplanır; hareketler silinemez, yanlış kayıt ters kayıtla düzeltilir. || © {} {}. Stock is calculated from the movement ledger; movements cannot be deleted and wrong entries are corrected by counter-entries.
Veritabanı kontrolünde sorun var || The database check found a problem
✓ Tutarlı: dosya sağlam, korumalar etkin, anlık stok tablosu hareket defteriyle birebir aynı. || ✓ Consistent: file intact, guards active, stock table identical to the movement ledger.
Stok tutarlı || Stock consistent
{} kayıtta anlık stok tablosu hareket defterinden farklı. || The stock table differs from the movement ledger in {} rows.
Bu genellikle veritabanının uygulama dışından değiştirilmesiyle olur. || This usually happens when the database is changed outside the app.
Anlık stok tablosu hareket defterinden yeniden kurulsun mu? (Hareketler değişmez.) || Rebuild the stock table from the movement ledger? (Movements do not change.)
✓ Yeniden kuruldu ({} satır). Artık tutarlı. || ✓ Rebuilt ({} rows). Now consistent.
Stok tablosu yeniden kuruldu || Stock table rebuilt
Klasör: <b>{}</b><br>{} || Folder: <b>{}</b><br>{}
Kayıtlı (değiştirmek için yazın) || Saved (type to change)
Önce yedek kopyası klasörü seçin || Choose a backup copy folder first
Güncelleme klasörü ayarlı değil. Yeni kurulum dosyası (WarehouseManagement-Setup-X.Y.Z.exe) imzasıyla (.exe.sig) birlikte bu ağ klasörüne konunca tüm bilgisayarlarda bildirim çıkar. || Update folder not set. When a new setup file (WarehouseManagement-Setup-X.Y.Z.exe) is placed in this network folder together with its signature (.exe.sig), all computers are notified.
Güncelleme doğrulanamadı || Update could not be verified
Güncelleme çalıştırılmadı: {}. Kurulum dosyasını yayıncıdan yeniden alın. || The update was not run: {}. Get the setup file from the publisher again.
İmza dosyası yok: {} || Signature file missing: {}
İmza dosyası bozuk || Signature file is corrupt
İmza geçersiz: dosya yayıncıdan gelmiyor ya da değiştirilmiş || Invalid signature: the file does not come from the publisher or was modified
Dosya adı kurulum dosyası biçiminde değil || The file name is not a setup file name
Kurulum dosyası okunamadı: {} || Setup file could not be read: {}
Kurulum dosyası kopyalanamadı: {} || Setup file could not be copied: {}
Güncelleme başlattı || Started update
Güncelleme reddedildi (imza) || Update rejected (signature)
Sürüm {} kurulacak. Uygulama kapanır, kurulum öncesi yedek alınır, veriler korunur. Devam edilsin mi? || Version {} will be installed. The app closes, a backup is taken before setup, data is kept. Continue?
{} ürün · {} hareket · {} kullanıcı || {} products · {} movements · {} users
Son hareket: {} || Last movement: {}
Bu yedekten sonraki tüm kayıtlar geri alınır. Mevcut durumun güvenlik yedeği önce otomatik alınır. || All entries after this backup will be rolled back. A safety backup of the current state is taken automatically first.
Geri yüklemeden sonra uygulama kapanır; yeniden açıp giriş yapın. || After restoring, the app closes; open it again and sign in.
Devam edilsin mi? || Continue?
Onay eşiği (adet) || Approval threshold (qty)
Onay eşiği (%) || Approval threshold (%)
A sınıfı aralık || Class A interval
B sınıfı aralık || Class B interval
C sınıfı aralık || Class C interval
Son kullanma uyarısı || Expiry warning
gün önce || days before
Windows başlangıç ayarı değiştirilemedi: {} || Windows startup setting could not be changed: {}
Windows açılınca arka planda başlayacak || Will start in the background when Windows starts
Windows açılışında başlatma kapatıldı || Start with Windows turned off
Yedek kopyalandı: {} || Backup copied: {}
Yedek kopyası || Backup copy
Yedek kopyalanamadı || Backup could not be copied
Deneme e-postası || Test email
Güncel ({}). Klasör: {} || Up to date ({}). Folder: {}
Yükleme başarısız: {} || Loading failed: {}
Yedek kullanılamaz: {} || Backup cannot be used: {}
Geri yükleme başarısız: {} || Restore failed: {}
henüz yok || none yet
E-posta ayarı || Email setting
<b>Yeni sürüm: {}</b> (kurulu: {}) || <b>New version: {}</b> (installed: {})
açık || on
kapalı || off
Hangi üründen hangi adreste kaç adet var || How much of which product is at which location
Stok kodu, parti, ürün veya adres ara… || Search stock code, lot, product or location…
(karışık birim) || (mixed units)
{} · toplam {} {} || {} · total {} {}
Stok listesi kaydedildi || Stock list saved
{} / {} kayıt gösteriliyor — aramayı daraltın || Showing {} / {} records — narrow the search
Parti kodunu veya ürün etiketini okutun → makineyi ve teslim alanı seçin → miktar → KAYDET || Scan the lot code or product label → choose machine and recipient → quantity → SAVE
Giriş etiketini okutun → raf adresini okutun / seçin → miktar → KAYDET || Scan the receiving label → scan / choose the shelf → quantity → SAVE
Parti kodunu okutun → yeni raf adresini okutun / seçin → miktar → KAYDET || Scan the lot code → scan / choose the new shelf → quantity → SAVE
Adres etiketini okutun → raftakiler · parti / ürün etiketini okutun → nerede, ne kadar || Scan a location label → what is on the shelf · scan a lot / product label → where, how much
Raf adresini okutun → her partiyi okutup saydığınızı yazın → KAYDET · bitince SAYIMI GÖNDER (kör sayım: sistem miktarı gösterilmez) || Scan the shelf → scan each lot and enter what you counted → SAVE · when done SUBMIT COUNT (blind count: system quantity hidden)
Rafın başında: okut → kontrol et → miktar → kaydet || At the shelf: scan → check → quantity → save
Adresle || Put away
Sorgula || Query
Tam ekran || Full screen
Okutun (parti kodu, ürün veya adres etiketi) || Scan (lot code, product or location label)
Makine / hat (listeden) || Machine / line (from list)
Hedef raf (okutun veya seçin) — yalnız ürünün tanımlı rafları || Target shelf (scan or choose) — only the product's assigned shelves
Kalanlar rafta yok (0) || Rest not on shelf (0)
SAYIMI GÖNDER || SUBMIT COUNT
Okundu — kontrol edip KAYDET'e basın || Scanned — check and press SAVE
Toplam {} {} · {} yerde || Total {} {} · in {} places
{} · {}: saydığınızı yazıp KAYDET || {} · {}: enter what you counted and SAVE
✓ {} sayımı gönderildi (#{}) || ✓ Count of {} submitted (#{})
Kaydedildi || Saved
Tam ekran aç / kapat (F11) || Toggle full screen (F11)
Okutulmayan satırları 0 say || Count unscanned rows as 0
{}: {} satır. Sırayla parti etiketlerini okutun. || {}: {} rows. Scan the lot labels one by one.
Önce raf adresini okutun || Scan the shelf first
Her satırı sayın (rafta yoksa 'Kalanlar rafta yok') || Count every row (if not on the shelf use 'Rest not on shelf')
· {} satır onaya gitti || · {} rows sent for approval
{}: {} {} yazıldı || {}: {} {} entered
Önce okutun || Scan first
Hedef: {} || Target: {}
{} şu an {} adresinde — {} || {} is currently at {} — {}
{}: {} satır || {}: {} rows
{} sayımı bitmedi: önce SAYIMI GÖNDER || Count of {} not finished: SUBMIT COUNT first
Tanınmayan etiket: {} || Unknown label: {}
Bu parti bu rafta kayıtlı değil — masaüstü Sayım ekranından 'bulunan ürün' ekleyin || This lot is not recorded on this shelf — add a 'found product' on the desktop Counting screen
Ürün birden çok partide: parti etiketini okutun || The product is in several lots: scan the lot label
Önce parti etiketini okutun || Scan the lot label first
Makineyi listeden seçin || Choose the machine from the list
Teslim alanı yazın || Enter the recipient
Hedef rafı okutun / listeden seçin (yalnız ürünün tanımlı rafları) || Scan / choose the target shelf (only the product's assigned shelves)
Önce ürünü / partiyi okutun || Scan the product / lot first
{} bu ürünün tanımlı rafı değil (ya da kaynakla aynı) || {} is not an assigned shelf of this product (or same as the source)
giriş alanındaki stok adreslenir || stock in receiving is put away
yalnız raftaki stok taşınır || only shelved stock is moved
depodaki stok tüketime verilir || stock in store is issued to consumption
Parti stokta yok || Lot not in stock
· mevcut <b>{} {}</b></div> || · available <b>{} {}</b></div>
giriş alanında || in receiving
{} {} yok || no {} {}
· parti <b>{}</b> || · lot <b>{}</b>
Hesaplar, roller ve yetkiler, parola ve kilit işlemleri, denetim kaydı || Accounts, roles and permissions, password and lock actions, audit log
Parola bekleyen || Awaiting password
Kullanıcı adı veya ad soyad ara… || Search username or full name…
Tüm roller || All roles
Son 30 günde yaptığı stok işlemi sayısı || Stock operations in the last 30 days
Kilidi aç || Unlock
Rol yetkileri || Role permissions
Her rolün yapabildikleri. Kullanıcıya rol, Düzenle'den verilir. || What each role can do. A user's role is set via Edit.
İşlem veya ayrıntı ara… || Search operation or detail…
{} pasif || {} inactive
{} silindi || {} deleted
Son giriş || Last sign-in
Son etkinlik || Recent activity
Kilidi aç ile açılır || Unlocked with Unlock
kilitli hesap yok || no locked accounts
ilk girişte parola belirleyecek || will set a password at first sign-in
Kullanıcı seçin || Select a user
Ayrıntı ve son etkinlik burada görünür. || Details and recent activity appear here.
Henüz etkinlik yok || No activity yet
Önce bir kullanıcı seç || Select a user first
Kullanıcı kaydedildi || User saved
{} için parola sıfırlandı; ilk girişte değiştirecek || Password reset for {}; they will change it at first sign-in
{} hesabının kilidi açıldı || Account {} unlocked
{} ({}) kalıcı olarak silinsin mi? || Permanently delete {} ({})?
Stok işlemi yapmış hesaplar silinemez; onları pasife alın. || Accounts with stock operations cannot be deleted; deactivate them.
Yetki || Permission
Görüntüleme (stok, ürünler, hareketler) || Viewing (stock, products, movements)
{} · oluşturma {} · son giriş {} || {} · created {} · last sign-in {}
· {} hatalı deneme || · {} failed attempts
{} ({}) artık giriş yapamaz. Geçmiş kayıtları korunur. || {} ({}) can no longer sign in. Their history is kept.
· kilit {}'e kadar || · locked until {}
tema|Açık || Light
Koyu || Dark
VS Açık || VS Light
VS Koyu || VS Dark
Mavi || Blue
Turkuaz || Turquoise
Mor || Purple
Yeşil || Green
Turuncu || Orange
Mal kabul iptal edilir; ürün giriş alanından düşer. || The receipt is cancelled; the product is removed from receiving.
Ürün raftan giriş alanına geri alınır. || The product is moved back from the shelf to receiving.
Çıkış iptal edilir; ürün adrese geri eklenir. || The issue is cancelled; the product is added back to the location.
Sevkiyat iptal edilir; ürün yoldan kaynak adrese döner. || The shipment is cancelled; the product returns from transit to the source.
Teslim iptal edilir; ürün yeniden 'yolda' görünür. || The delivery is cancelled; the product shows as 'in transit' again.
İade sevkiyatı iptal edilir; ürün iade yolundan kaynak adrese döner. || The return shipment is cancelled; the product returns from the return route to the source.
İade teslimi iptal edilir; ürün yeniden iade yolunda görünür. || The return delivery is cancelled; the product shows on the return route again.
Kullanımdan dönüş iptal edilir; ürün adresten düşer. || The return from use is cancelled; the product is removed from the location.
Alana verme iptal edilir; ürün alandan kaynak adrese döner. || The issue to area is cancelled; the product returns from the area to the source.
Kullanım & iade iptal edilir; kullanılan ve iade edilen miktar alana geri döner. || Usage & return is cancelled; the used and returned quantities go back to the area.
Sayım düzeltmesi iptal edilir; adresteki miktar önceki hâline döner. || The count adjustment is cancelled; the quantity at the location reverts.
Kayıt silinmez; ters yönde 'Geri alma' kaydı yazılır. || Nothing is deleted; a 'Reversal' entry is written in the opposite direction.
İşlemi iptal et / geri al || Cancel / undo operation
#{} geri alındı || #{} undone
({} kayıt birlikte) || ({} entries together)
Ara… || Search…
Veri yok || No data
Boş || Empty
Dolu || Full
Bu aralıkta hareket yok || No movements in this range
Raf adresi tanımlı değil || No shelf locations defined
{}{}: {} ·{}/{} kat dolu · {} kalem || {}{}: {} ·{}/{} levels occupied · {} items
#{} no'lu {} hareketi geri alındı || {1} #{0} undone
#{} no'lu hareket zaten geri alındı || Movement #{} has already been undone
BİLGİ || INFO
Güç: 0,75 kW || Power: 0.75 kW
Gerilim: 380 V || Voltage: 380 V
Mil çapı: 24 mm || Shaft diameter: 24 mm
Muadil: SKF 6204-2RS || Equivalent: SKF 6204-2RS
Klavye kısayolları	F1 || Keyboard shortcuts	F1
QR okut: adres veya ürün etiketi || Scan QR: location or product label
<br>Depolar arası transfer ({}). || <br>Transfer between warehouses ({}).
<b>{} / {} satır sayılmadı.</b> Her satırı sayın; rafta yoksa 0 yazın (sayılmayan satır gönderilemez). || <b>{} / {} rows not counted.</b> Count every row; enter 0 if not on the shelf (uncounted rows cannot be submitted).
<br>Farklar hemen işlenir. || <br>Differences are applied immediately.
<br>⚠ {} satırda büyük fark — onaya gider, başka bir mühendis / yönetici onaylamalı. || <br>⚠ Large difference in {} rows — goes for approval; another engineer / administrator must approve.
QR okutun veya ürün seçin; ürünün stok, parti ve kural bilgileri burada görünür. || Scan a QR or choose a product; its stock, lots and rules appear here.
<b>Ürünün QR'ı / etiketi yok mu?</b> İlk girişte ürünü <b>Yeni ürün</b> ile tanımlayın (ya da barkodunu / üretici kodunu okutun). Kaydedince etiketi burada basılır; sonraki tüm işlemler o QR ile yapılır. || <b>Product has no QR / label?</b> On first receipt define it with <b>New product</b> (or scan its barcode / manufacturer code). After saving, its label is printed here; all later operations use that QR.
<span style='color:{}'>Depoda stoğu yok.</span> || <span style='color:{}'>No stock in store.</span>
<b>{}</b> {} ürününe tanımlı adres değil. Tanımlı: <b>{}</b>. (Değiştirmek için Ürünler → ürün kartı → Tanımlı adresler.) || <b>{}</b> is not an assigned location of product {}. Assigned: <b>{}</b>. (To change: Products → product card → Assigned locations.)
<b>Adres · parti</b> <span style='color:{}'>(en eski önce)</span> || <b>Location · lot</b> <span style='color:{}'>(oldest first)</span>
<br><b>Kullanıldığı makineler:</b> {} || <br><b>Used on machines:</b> {}
<span style='color:{}'>… +{} satır</span> || <span style='color:{}'>… +{} rows</span>
<span style='color:#C7D2FE'>{} · {} satır</span></td> || <span style='color:#C7D2FE'>{} · {} rows</span></td>
<p class='h2'>Ayrıntı</p> || <p class='h2'>Details</p>
<span style='color:{}'>⚠ Ayarlı değil</span> — yedekler yalnız bu bilgisayarda. Ağ klasörü veya USB seçin. || <span style='color:{}'>⚠ Not set up</span> — backups are only on this computer. Choose a network folder or USB.
<span style='color:{}'>✕ Son deneme başarısız: {}</span> || <span style='color:{}'>✕ Last attempt failed: {}</span>
<div style='color:{}'>✓ Bu makineye uyan parça</div> || <div style='color:{}'>✓ Part fits this machine</div>
<div style='font-size:18px'>Adres boş</div> || <div style='font-size:18px'>Location empty</div>
<div style='font-size:20px; color:{}'>Ürün / parti okutun</div> || <div style='font-size:20px; color:{}'>Scan a product / lot</div>
Ürün / parti okutun || Scan a product / lot
<span style='color:{}; font-weight:700'>⚠ Küçük depo:</span> {} ürün uyarı / kritik seviyede — ana depodan transfer edin{} || <span style='color:{}; font-weight:700'>⚠ Line-side store:</span> {} products at warning / critical level — transfer from the main warehouse{}
<span style='color:{}; font-weight:700'>⛔ Ana depo:</span> {} ürün kritik seviyede — satın alma gerekli{} || <span style='color:{}; font-weight:700'>⛔ Main warehouse:</span> {} products at critical level — purchase needed{}
Geliştirici: <b>{}</b> || Developer: <b>{}</b>
{} satır || {} rows
stok tablosu defterden yeniden kuruldu ({} fark) || stock table rebuilt from the ledger ({} differences)
Teknik || Specs
birim: {} || unit: {}
alanda {} || in area {}
karantina {} || quarantine {}
(en eski önce) || (oldest first)
Adres · parti || Location · lot
{} parti || {} lots
Makine / hat (ör. Pres 3, Hat 2) || Machine / line (e.g. Press 3, Line 2)
Önerilen toplama: {} || Suggested pick: {}
Kurallar || Rules
{} min {} / hedef {} || {} min {} / target {}
Kullanıldığı makineler || Used on machines
depoda {} || in store {}
girişte {} || in receiving {}
alanda || in area
rafta || on shelf
ay || months
{} için depoda stok yok || No stock in store for {}
{}   ({} {} · {} parti) || {}   ({} {} · {} lots)
{}   ({} {}) || {}   ({} {})
Gelen malı giriş alanına alır. Tanınmayan barkod okutulursa seçili ürüne bağlayabilir veya yeni ürün tanımlayabilirsiniz. || Takes incoming goods into the receiving area. If an unknown barcode is scanned you can link it to the selected product or define a new product.
Ekipman alanı || Equipment area
Alana ver: parça makineye / hatta verilir, henüz tüketilmez. Kullanılınca 'Alanda tüketildi' (stoktan düşer); kullanılmayan 'Alandan depoya iade' ile depo giriş alanına döner. || Issue to area: the part is handed to a machine / line, not consumed yet. When used: 'Consumed in area' (deducted from stock); unused parts go back to receiving with 'Return from area to store'.
1 · Sayım aç || 1 · Open count
Mühendis / yönetici sayılacak rafları seçip sayıma açar. Açılmamış raf sayılamaz. || An engineer / administrator selects shelves and opens them for counting. A shelf that has not been opened cannot be counted.
2 · Say || 2 · Count
Operatör açık sayımı seçer (veya rafın QR'ını okutur) ve rafta ne görüyorsa yazar. Sistem miktarı gösterilmez; rafta olmayanı 0 yazın. Bütün satırlar sayılmadan gönderilemez. Gönderince stok değişmez. || The operator picks an open count (or scans the shelf QR) and enters what is on the shelf. The system quantity is hidden; enter 0 for what is missing. It cannot be submitted until every row is counted. Submitting does not change stock.
3 · Onay || 3 · Approval
Fark yoksa sayım kendiliğinden kapanır. Fark varsa mühendis / yönetici 'Onayla ve stoğa işle' veya 'Yeniden saydır' der. Sayan kişi kendi sayımını onaylayamaz. Sayımdan sonra stok değiştiyse o satır işlenmez ve raf yeniden sayıma açılır. || With no differences the count closes by itself. Otherwise an engineer / administrator chooses 'Approve and apply to stock' or 'Recount'. The counter cannot approve their own count. If stock changed after the count, that row is not applied and the shelf is reopened for counting.
Adresle · Taşı · Tüketime ver · Say (yalnız açılmış sayımlar: rafı seç / okut, partileri okutup say, SAYIMI GÖNDER) · Sorgula (adres veya parti okut: ne nerede). || Put away · Move · Issue · Count (opened counts only: choose / scan the shelf, scan and count lots, SUBMIT COUNT) · Query (scan a location or lot: what is where).
Yeniden sayıldı || Recounted
Sayılacak || To count
Kapandı || Closed
Sayım bulunamadı || Count not found
Yalnız sayılmamış (açık) sayım iptal edilebilir || Only an uncounted (open) count can be cancelled
Bu sayım zaten gönderilmiş veya kapanmış || This count has already been submitted or closed
Bu sayım onay beklemiyor || This count is not awaiting approval
{}: yalnız raf veya giriş alanı sayılır || {}: only shelves or the receiving area can be counted
{} alanında {} var; miktar 0'dan büyük ve en çok {} olmalı || Area {} holds {}; quantity must be greater than 0 and at most {}
Alanda tüketildi || Consumed in area
Alandaki parçanın kullanılanını stoktan düş || Deduct the used part in the area from stock
Alandan depoya iade || Return from area to store
Alanda artan parçayı depoya geri al || Return the remaining part from the area to store
Açılan sayımları say (kör sayım) || Count opened counts (blind count)
Sayım aç || Open count
Raflar için sayım emri aç || Open a count order for shelves
Sayılan farkları onayla / yeniden saydır || Approve counted differences / recount
Eksik listesi || Shortage list
Yönetici sayım açar → rafta görüleni yazın (sistem miktarı gizli) → yönetici farkı onaylar || A manager opens a count → enter what is on the shelf (system quantity hidden) → the manager approves differences
Açık sayım yok — sayımı mühendis / yönetici açar || No open counts — an engineer / administrator opens counts
Onay bekleyen sayım yok || No counts awaiting approval
Sayılmayı bekleyen yok || Nothing waiting to be counted
Soldan bir sayım seçin || Select a count on the left
Sayılacak rafları seçin || Select shelves to count
Ctrl / Shift ile birden çok raf seçin. Hiç sayılmamış ve en uzun süredir sayılmayan raflar üstte. || Select several shelves with Ctrl / Shift. Never-counted and longest-uncounted shelves are on top.
Raf ara (ör. ANA:A, KUCUK)… || Search shelf (e.g. ANA:A, KUCUK)…
Not (isteğe bağlı): ör. ay sonu sayımı || Note (optional): e.g. month-end count
Seçili rafları sayıma aç || Open selected shelves for counting
Sayılacak raflar || Shelves to count
Birini seçin veya rafın QR'ını okutun || Pick one or scan the shelf QR
Rafta ne görüyorsanız yazın || Enter what you see on the shelf
Sistem miktarı gösterilmez. Rafta yoksa 0 yazın. || The system quantity is hidden. Enter 0 if not on the shelf.
QR okut: raf, parti veya ürün etiketi (her okutma +1 kutu) || Scan QR: shelf, lot or product label (each scan +1 box)
Bulunan ürünü ekle || Add found product
Sayımı gönder || Submit count
Rafta sistemde stok yok — bulduğunuz ürünü aşağıdan ekleyin || No system stock on the shelf — add what you found below
Soldan sayılacak rafı seçin || Select the shelf to count on the left
{} satır sayıldı. Gönderince stok değişmez; fark varsa mühendis / yönetici onaylar. || {} rows counted. Submitting does not change stock; differences are approved by an engineer / administrator.
Onay bekleyen sayımlar || Counts awaiting approval
Sayılmış, farkı olan raflar || Counted shelves with differences
Onaylanana kadar stok değişmez. Onaylayan, sayan kişi olamaz. || Stock does not change until approved. The approver cannot be the counter.
Not (isteğe bağlı): ör. yeniden sayıldı, doğru || Note (optional): e.g. recounted, correct
Yeniden saydır || Recount
Onayla ve stoğa işle || Approve and apply to stock
Sayılmayı bekleyenler || Waiting to be counted
Gerekmiyorsa iptal edin || Cancel if not needed
Seçili sayımı iptal et || Cancel selected count
Sayım #{} iptal edildi || Count #{} cancelled
Say ({}) || Count ({})
Sayılmayı bekliyor || Waiting to be counted
{} rafı sayıma aç || Open {} shelves for counting
Listeden en az bir raf seçin || Select at least one shelf from the list
{} raf sayıma açıldı || {} shelves opened for counting
Açan || Opened by
Rafta bulunan ama listede olmayan ürün (yalnız bu rafa tanımlı olanlar)… || Product found on the shelf but not in the list (only those assigned to this shelf)…
Önce raf seçin || Select a shelf first
Önce sayılacak rafı seçin veya rafın QR'ını okutun || First select the shelf to count or scan its QR
Raf, parti kodu veya ürün / parti etiketi okutun || Scan a shelf, lot code or product / lot label
Soldan sayılacak rafı seçin veya rafın QR'ını okutun. || Select the shelf to count on the left or scan its QR.
Rafta sistemde stok yok. Bulduğunuz ürünü ekleyin; raf boşsa sayımı boş gönderemezsiniz. || No system stock on the shelf. Add what you found; an empty shelf count cannot be submitted.
<b>{} / {} satır sayılmadı.</b> Her satırı sayın; rafta yoksa 0 yazın. || <b>{} / {} rows not counted.</b> Count every row; enter 0 if not on the shelf.
{} sayımı ({} satır) gönderilsin mi? || Submit count of {} ({} rows)?
{} sayımı gönderildi: {} satırda fark — onay bekliyor || Count of {} submitted: differences in {} rows — awaiting approval
{} sayımı gönderildi: fark yok, sayım kapandı || Count of {} submitted: no differences, count closed
Sayım #{} kapatıldı, raf yeniden sayıma açıldı (#{}); stok değişmedi || Count #{} closed, shelf reopened for counting (#{}); stock unchanged
Listeden bir sayım seçin || Select a count from the list
İşlenen fark || Differences applied
Onay ({}) || Approval ({})
Onay || Approval
Sayım açılamadı || Count could not be opened
· {} rafın zaten açık sayımı var || · {} shelves already have an open count
{} için açık sayım yok — sayımı mühendis / yönetici açar || No open count for {} — an engineer / administrator opens counts
{} partisi bu rafta kayıtlı değil — bulduysanız 'Bulunan ürünü ekle' || Lot {} is not recorded on this shelf — if found, use 'Add found product'
{} bu rafta || {} on this shelf
Sayım gönderilemedi || Count could not be submitted
{} fark işlendi; {} satırda sayımdan sonra stok değiştiği için işlenmedi — raf yeniden sayıma açıldı || {} differences applied; {} rows not applied because stock changed after the count — shelf reopened for counting
Sayım #{}: {} fark stoğa işlendi || Count #{}: {} differences applied to stock
yok — 'Bulunan ürünü ekle' || not here — 'Add found product'
ürün kritik seviyede — satın alma gerekli || products at critical level — purchase needed
sayım onay bekliyor || counts awaiting approval
raf sayılmayı bekliyor || shelves waiting to be counted
Alana verilen parça makinede kullanıldığında: kullanılan miktar stoktan düşer. || When a part issued to an area is used on the machine: the used quantity is deducted from stock.
Alanda kullanılmayan parça depoya geri getirildiğinde: depo giriş alanına döner. || When an unused part comes back from the area: it returns to the store's receiving area.
Ürünü makine / hat / ekipman alanına ver; kullanılınca 'Alanda tüketildi', artan 'Alandan depoya iade' || Hand the product to a machine / line / equipment area; when used 'Consumed in area', remainder 'Return from area to store'
Alana verilmiş parçanın kullanılan kısmını stoktan düş; kalanı alanda kalır || Deduct the used part of what was issued to the area; the rest stays in the area
Tüketilen miktar || Consumed quantity
Alanda artan parçayı depoya geri al; kalanı alanda kalır || Return the remaining part to store; the rest stays in the area
İade edilen miktar || Returned quantity
Alanda: {} || In area: {}
Alanda <b>{} {}</b> kalır. || <b>{} {}</b> remains in the area.
{} alanından <b>{} {}</b> {}{} {} giriş alanına iade edilir.{} || From area {}, <b>{} {}</b> {}{} is returned to {} receiving.{}
{} alanından <b>{} {}</b> {}{} → <b>{}</b> adresine iade edilir.{} || From area {}, <b>{} {}</b> {}{} is returned to <b>{}</b>.{}
Alanda yalnızca <b>{} {}</b> var; daha fazlası girilemez. || The area holds only <b>{} {}</b>; no more can be entered.
{} alanından <b>{} {}</b> {}{} <b>tüketildi</b> sayılır, stoktan düşer.{} || From area {}, <b>{} {}</b> {}{} counts as <b>consumed</b> and is deducted from stock.{}
Hangi depoya iade || Return to which warehouse
{} tüketildi · {} || {} consumed · {}
{} depoya iade edildi · {}:GIRIS || {} returned to store · {}:GIRIS
Son kullanma || Expiry
Raf ömrü tanımlı partiler bu kadar gün kala uyarılır || Lots with a shelf life are flagged this many days before expiry
Son kullanma ayarı kaydedildi || Expiry setting saved
Açılmış bir sayımı seçin veya rafın QR'ını okutun → her partiyi okutup saydığınızı yazın → SAYIMI GÖNDER (sistem miktarı gösterilmez) || Pick an opened count or scan the shelf QR → scan each lot and enter what you counted → SUBMIT COUNT (system quantity hidden)
Okut || Scan
Makine · teslim alan || Machine · recipient
Giriş etiketini okut || Scan receiving label
Rafı okut || Scan shelf
Partiyi okut || Scan lot
Yeni rafı okut || Scan new shelf
Sayımı seç / rafı okut || Pick count / scan shelf
Saydığını yaz || Enter count
Raf veya ürün okut || Scan shelf or product
Sayılacak raflar ({}) || Shelves to count ({})
{} kalem · #{} || {} items · #{}
· fark yok || · no differences
Bu sayım artık açık değil || This count is no longer open
Yukarıdan sayılacak rafı seçin veya rafın QR'ını okutun || Pick the shelf to count above or scan its QR
Tüket || Consume
2) Parça kullanıldığında: alandaki (veya doğrudan raftaki) miktar stoktan düşer. Alandakiler listenin başındadır. || 2) When the part is used: the quantity in the area (or directly on the shelf) is deducted from stock. Area items are listed first.
Satıra tıklayın: ürün ve adres seçilir || Click a row: product and location are selected
Parça kullanıldı: raftan ya da alandan stoktan düşer || Part used: deducted from stock, from the shelf or the area
1) Parçayı makineye / hatta verirken. Küçük depodan alınır, ekipman alanına geçer; henüz tüketilmiş sayılmaz. Ürün ana depodaysa önce 'Küçük depo' adımında Taşı ile gönderin. || 1) When handing a part to a machine / line. It is taken from the line-side store and moves to the equipment area; it is not consumed yet. If the product is in the main warehouse, first send it with Move in the 'Line-side store' step.
Satıra tıklayın: ürün seçilir. Alana yalnızca küçük depodan verilir; Ana sütunu bilgi içindir (gerekirse önce Taşı ile gönderin). || Click a row: the product is selected. Items are issued to an area only from the line-side store; the Main column is for information (send it with Move first if needed).
Ürünü küçük depodan makine / hat / ekipman alanına ver; kullanılınca 'Tüket', artanı 'Alandan iade' || Hand the product from the line-side store to a machine / line / equipment area; when used 'Consume', remainder 'Return from area'
3) Alanda kullanılmayan parça depoya geri getirildiğinde: seçilen deponun giriş alanına döner. || 3) When an unused part comes back from the area: it returns to the selected warehouse's receiving area.
Alanda olanlar || In the area
Alanda parça yok — raftan da tüketebilirsiniz || Nothing in the area — you can also consume from a shelf
Alanda iade edilecek parça yok || Nothing in the area to return
Depodaki stok || Stock in store
Küçük depodaki stok || Line-side store stock
Küçük depoda stoğu olan ürün yok — önce Taşı ile küçük depoya gönderin || No products in the line-side store — first send them there with Move
Kullanılan parçayı stoktan düş (alandan veya raftan) || Deduct the used part from stock (from the area or a shelf)
Kullanım: üç adım || Usage: three steps
1) Alana ver: parça ana veya küçük depodan makineye / hatta verilir, henüz tüketilmez. 2) Tüket: kullanılan miktar stoktan düşer (alandakiler listenin başında; raftan doğrudan da olur). 3) Alandan iade: kullanılmayan parça depo giriş alanına döner. || 1) Issue to area: the part goes from the main or line-side store to a machine / line, not consumed yet. 2) Consume: the used quantity is deducted from stock (area items first; directly from a shelf also works). 3) Return from area: an unused part goes back to the store's receiving area.
alanda {} · depoda {} {} || in area {} · in store {} {}
Ara: stok kodu, ürün, adres… || Search: stock code, product, location…
Parti barkodunu okutun (veya raf / ürün etiketi), sonra Enter || Scan the lot barcode (or a shelf / product label), then Enter
Parti barkodunu okutun (veya raf / ürün etiketi) || Scan the lot barcode (or a shelf / product label)
Raf veya parti barkodunu okutun || Scan a shelf or lot barcode
Raf veya parti barkodunu okutun (her okutma +1 kutu) || Scan a shelf or lot barcode (each scan +1 box)
Girilen son kullanma tarihi geçmiş ({}). Tarihi kontrol edin. || The entered expiry date has passed ({}). Check the date.
Son kullanma tarihine {} gün kalmış ({}). || {} days left until expiry ({}).
— yok (kutuda son kullanma tarihi yoksa boş bırakın) || — none (leave empty if the box has no expiry date)
Son kullanma (SKT) || Expiry date
Tedarikçiden ürün geldiğinde: ürünü ve adedi girin; kutuda son kullanma tarihi varsa SKT'yi yazın. Ürün ana depo giriş alanına girer. Parti kodu ve etiket, rafa yerleştirirken (Adresleme) verilir. || When goods arrive from a supplier: enter the product and quantity; if the box has an expiry date, enter it. The product goes to the main warehouse receiving area. The lot code and label are given at putaway.
{} → <b>{}:GIRIS</b> (giriş alanı) girecek · parti kodu ve etiket rafa yerleştirirken (Adresleme) verilir. || {} → will enter <b>{}:GIRIS</b> (receiving area) · the lot code and label are given at putaway.
Üretici SKT: <b>{}</b> (partiye geçer). || Maker expiry: <b>{}</b> (passed on to the lot).
<b>Ürün sistemde yok mu?</b> <b>Yeni ürün</b> ile tanımlayın (ya da tedarikçi barkodunu / üretici kodunu okutun). Kaydedince parti kodu verilir; etiketini basıp ürüne yapıştırın. || <b>Product not in the system?</b> Define it with <b>New product</b> (or scan the supplier barcode / manufacturer code). On saving, the record gets its lot code; print the label and stick it on the product.
Tedarikçi barkodunu veya ürün etiketini okutun, sonra Enter || Scan the supplier barcode or product label, then Enter
Parti No || Lot No
SKT || Exp.
Basım || Printed
Cihaz kodu: || Device code:
Oturum güvenliği || Session security
Bilgisayar bu süre kullanılmazsa (klavye, fare, okuyucu) oturum kendiliğinden kapanır; açık bırakılan ekranda başkası işlem yapamaz || If the computer is not used for this long (keyboard, mouse, scanner) the session signs out automatically, so nobody else can work on an unattended screen
Oturum zaman aşımı || Session timeout
Oturum zaman aşımı kaydedildi || Session timeout saved
Etkinleştir || Activate
Kopyalandı || Copied
Kopyala || Copy
Hareket defteri mührü bozuk || Movement ledger seal broken
#{} numaralı hareketten itibaren defter uygulama dışından değiştirilmiş (kayıt değiştirilmiş, silinmiş veya araya eklenmiş) || The ledger was changed outside the app from movement #{} on (a record was changed, deleted or inserted)
Veritabanına uygulama dışından erişimi kapatın; değişiklikten önceki son sağlam yedeğe dönün (Ayarlar → Veri ve yedek) || Close access to the database from outside the app; restore the last good backup from before the change (Settings → Data and backup)
Hareket defteri mührü #{} numaralı kayıtta bozuk (uygulama dışından değiştirilmiş) || Ledger seal broken at record #{} (changed outside the app)
✓ Tutarlı: dosya sağlam, korumalar etkin, {} hareketin mührü doğru, anlık stok tablosu hareket defteriyle birebir aynı. || ✓ Consistent: file intact, guards active, seals of {} movements valid, stock table identical to the movement ledger.
Oturum kapandı || Signed out
Dil || Language
Arayüz dili (yeniden başlatınca uygulanır) || Interface language (applied after restart)
Dil değişti — uygulamayı yeniden başlatın || Language changed — restart the application
Cihaz kilidi || Device lock
Uygulamayı aç || Open the application
Başa dön || Back to top
Tarayıcıda aç || Open in browser
Tek dosyalık HTML kılavuz: yazdırma / PDF için || Single-file HTML guide: for printing / PDF
Bölüm ara… || Search sections…
Eşleşen bölüm yok — Enter ile metinde arayın || No matching section — press Enter to search the text
Kılavuzu kaydet || Save guide
1) Stok ekle: her kayıt parti kodunu kabulde alır; etiketini basıp ürüne yapıştırın. 2) Adresleme: parti etiketini okutun, rafı seçin — partinin tamamı rafa gider. 3) Kullanım: alana verin, kullanılınca makineyi seçip tüketin, artanı iade edin. 4) Sayım: yöneticinin açtığı rafları sayın. || 1) Add stock: each record gets its lot code at receipt; print the label and stick it on the product. 2) Putaway: scan the lot label, choose the shelf — the whole lot goes to the shelf. 3) Usage: issue to the area, when used choose the machine and consume, return what is left over. 4) Counting: count the shelves the manager opened.
Her mal kabul kaydının benzersiz kodu (ör. 26110809300001: tarih-saat + günün sıra numarası). Okutunca ürün, raf ve miktar kendiliğinden dolar. Partinin bir kısmı başka yere giderse alt parti (+01, +02…) oluşur ve yeni etiket basılır. Parti kodu olmadan adresleme yapılmaz. || The unique code of each goods receipt record (e.g. 26110809300001: date-time + the day's sequence number). Scanning it fills in product, shelf and quantity. If part of a lot goes elsewhere, a sub-lot (+01, +02…) is created and a new label is printed. No putaway without a lot code.
Gelen ürünü giriş alanına alır; her kayıt bir parti kodu ve etiket alır. Tanınmayan barkod okutulursa seçili ürüne bağlayabilir veya yeni ürün tanımlayabilirsiniz. || Takes the incoming product into the receiving area; each record gets a lot code and a label. If an unknown barcode is scanned, you can link it to the selected product or define a new product.
Önce parti etiketini okutun (veya yandaki listeden seçin), sonra rafı seçin. Miktar partinin tamamıdır. Partisiz eski stoğa önce 'Parti kodu ver' ile kod verilir. || First scan the lot label (or pick it from the list on the side), then choose the shelf. The quantity is the whole lot. Old stock without a lot first gets a code with 'Assign lot code'.
Kullanım: üç adım || Usage: three steps
1) Alana ver: parça küçük depodan makineye / hatta verilir, henüz tüketilmez; teslim alan olarak sizin adınız yazılır. 2) Tüket: makine listeden seçilir (zorunlu), ne için isteğe bağlı; önce alandaki stoktan düşer. 3) Alandan iade: kullanılmayan parça depo giriş alanına döner. || 1) Issue to area: the part goes from the line-side store to the machine / line, not yet consumed; your name is recorded as the receiver. 2) Consume: the machine is chosen from the list (mandatory), what for is optional; taken from area stock first. 3) Return from area: an unused part goes back to the warehouse receiving area.
Akış: dört adım || Flow: four steps
Üstteki adımlar parçanın yolunu soldan sağa izler: 1 · Giriş (Stok ekle) → 2 · Ana depo (Adresleme) → 3 · Küçük depo (Taşı) → 4 · Alan (Alana ver, Tüket, Alandan iade). Alana yalnızca küçük depodan verilir. || The steps at the top follow a part's path from left to right: 1 · Receiving (Add stock) → 2 · Main warehouse (Putaway) → 3 · Line-side store (Move) → 4 · Area (Issue to area, Consume, Return from area). Items are issued to an area only from the line-side store.
Alana ver (etiketi okut → miktar → KAYDET) · Tüket (etiketi okut ya da 'Alanda olanlar'dan dokun → makine → miktar → KAYDET) · İade (alandaki parçayı okut → dönüş deposu → miktar → KAYDET). || Issue to area (scan label → quantity → SAVE) · Consume (scan label or tap in 'In the area' → machine → quantity → SAVE) · Return (scan the part in the area → return warehouse → quantity → SAVE).
Bütün stok hareketleri. Yanlış kaydı seçip 'Geri al' — geri alma nedeni listeden seçilir; kayıt silinmez, ters kayıt yazılır. || All stock movements. Select a wrong entry and 'Undo' — the reason is chosen from a list; the entry is not deleted, a counter-entry is written.
Soldan raporu seçin, üstten dönemi (gerekirse depo ve kategori) ayarlayın. Dışa aktar: Excel, Excel paketi (bütün raporlar tek dosyada), CSV, PDF. Ayarlar → Bildirim'den haftalık Excel raporu e-postayla gelebilir. || Choose the report on the left, set the period at the top (and the warehouse and category if needed). Export: Excel, Excel pack (all reports in one file), CSV, PDF. A weekly Excel report can be e-mailed (Settings → Notifications).
Kullanım raporları || Usage reports
Kullanım özeti: hangi parçadan ne kadar. Makineye göre kullanım: hangi makine ne yedi. Kullanım geçmişi: tek tek kayıtlar. Değişim sıklığı: parça kaç günde bir değişiyor, sıradaki ne zaman (GECİKTİ / YAKLAŞIYOR). || Usage summary: how much of each part. Usage by machine: what each machine used. Usage history: the individual records. Replacement frequency: how often a part is replaced, when the next one is due (OVERDUE / DUE SOON).
Satın alma ve stok || Purchasing and stock
Eksik / sipariş listesi ve Kritik stok ve sipariş önerisi: ne, ne kadar sipariş edilmeli. Stok değeri, Atıl stok, Yaşlanan stok, Son kullanma. || Shortage / order list and Critical stock and order suggestion: what to order and how much. Stock value, Dead stock, Ageing stock, Expiry.
Kontrol || Control
Sayım farkları, Dönem hareket özeti, Kullanıcı işlem raporu, Geri alma nedenleri, ABC analizi. || Count differences, Period movement summary, User activity report, Undo reasons, ABC analysis.
Geri alma nedenleri || Undo reasons
Hangi işlemler, hangi nedenle, kim tarafından geri alındı || Which operations were undone, why and by whom
Neden || Reason
İşlem türü || Operation type
Geri alınan işlem || Operations undone
Hemen düzeltilen || Corrected right away
En sık neden || Most common reason
Nedene göre || By reason
Belirtilmemiş || Not specified
Yanlış ürün || Wrong product
Yanlış miktar || Wrong quantity
Yanlış adres / raf || Wrong address / shelf
Yanlış parti || Wrong lot
Mükerrer kayıt || Duplicate entry
İşlem yapılmadı (vazgeçildi) || Not carried out (cancelled)
Hemen geri alındı (yanlış giriş) || Undone right away (wrong entry)
Arıza || Breakdown
Periyodik bakım || Periodic maintenance
Planlı değişim || Planned replacement
Revizyon / iyileştirme || Overhaul / improvement
Kurulum / montaj || Installation / assembly
Geri alma nedeni: || Reason for undo:
Yetkiniz yok: {} ({} · {}) || Not permitted: {} ({} · {})
Denetim kaydı mührü bozuk || Audit log seal broken
Sık tekrar eden neden (yanlış ürün, yanlış raf…) eğitim veya etiket / raf düzeni gerektiren yeri gösterir. 'Hemen düzeltilen': kaydın hemen ardından bildirimdeki Geri al ile yapılanlar. || A frequently repeated reason (wrong product, wrong shelf…) shows where training or label / shelf layout is needed. 'Corrected right away': undone with Undo in the notification right after saving.
Makine / hat seçin || Choose machine / line
Ne için (isteğe bağlı) || What for (optional)
Parti / ürün etiketini okutun → miktar → KAYDET. Parça küçük depodan alana geçer; henüz tüketilmiş sayılmaz. Teslim alan olarak sizin adınız yazılır. || Scan the lot / product label → quantity → SAVE. The part moves from the line-side store to the area; it is not yet consumed. Your name is recorded as the receiver.
küçük depoda yok (önce Taşı ile küçük depoya gönderin) || not in the line-side store (first send it there with Move)
alana yalnız küçük depodaki (raf / giriş) stok verilir || only line-side store stock (shelf / receiving) can be issued to an area
{} şu an {} adresinde — alana yalnızca küçük depodan verilir; önce Taşı ile küçük depoya gönderin || {} is currently at {} — items are issued to an area only from the line-side store; first send it there with Move
Kullanılan parçanın etiketini okutun → makineyi (ve isterseniz ne için) seçin → miktar → KAYDET. Önce alandaki stoktan düşer; alanda yoksa raftan. || Scan the label of the used part → choose the machine (and optionally what for) → quantity → SAVE. Taken from area stock first; if none is in the area, from the shelf.
Makine / hat seçin: parçanın nerede kullanıldığı kullanım raporuna yazılır || Choose the machine / line: where the part was used goes into the usage report
<span style='color:{}; font-weight:700'>⚠ Küçük depo:</span> <b>{}</b> ürün düşük — transfer edin || <span style='color:{}; font-weight:700'>⚠ Line-side store:</span> <b>{}</b> products low — transfer
<span style='color:{}; font-weight:700'>⛔ Ana depo:</span> <b>{}</b> ürün kritik — satın alma gerekli || <span style='color:{}; font-weight:700'>⛔ Main warehouse:</span> <b>{}</b> products critical — purchase needed
Kaçırılan bildirimler || Missed notifications
Uygulama kapalıyken {} bildirim geldi: {} — ayrıntı için zile tıklayın || {} notifications arrived while the application was closed: {} — click the bell for details
Yeni parti oluşunca kendiliğinden yazdır || Print automatically when a new lot is created
Kaydettikten sonra 'Etiketleri yazdır'a basmaya gerek kalmaz. ZPL yazıcıda doğrudan basılır; Windows yazıcısında yazdırma penceresi açılır. || No need to press 'Print labels' after saving. Prints directly on a ZPL printer; opens the print dialog for a Windows printer.
Partisizlerin hepsine kod ver || Assign codes to all without a lot
Partisizlerin hepsine kod ver ({} kalem) || Assign codes to all without a lot ({} items)
Girişteki bütün partisiz kalemlere tek seferde parti kodu verir (her kalem tek parti) ve etiketlerini hazırlar || Assigns lot codes to all items without a lot in receiving at once (each item is one lot) and prepares their labels
{} kaleme parti kodu verildi · etiketlerini basıp ürünlere yapıştırın || Lot codes assigned to {} items · print the labels and stick them on the products
Parti kodları verildi || Lot codes assigned
Toplu parti kodu geri alındı || Bulk lot codes undone
Alanda olanlar ({}) — dokunarak seçin || In the area ({}) — tap to select
Alanda parça yok || Nothing in the area
parti giriş alanında adreslenmeyi bekliyor || lots waiting in receiving for putaway
Bugünlük gizle (liste değişirse ya da yarın yeniden görünür) || Hide for today (reappears if the list changes or tomorrow)
Makine başında: alana ver · tüket · iade || At the machine: issue to area · consume · return
Parçayı okut || Scan the part
Kontrol et || Check
Alandaki parçayı okut || Scan the part in the area
Parti / ürün etiketini okutun → makineyi ve teslim alanı seçin → miktar → KAYDET. Parça alana geçer; henüz tüketilmiş sayılmaz. || Scan the lot / product label → choose the machine and receiver → quantity → SAVE. The part moves to the area; it is not yet consumed.
Kullanılan parçanın etiketini okutun → miktar → KAYDET. Önce alandaki stoktan düşer; alanda yoksa raftan (o zaman makine ve teslim alan sorulur). || Scan the label of the used part → quantity → SAVE. It comes off the area stock first; if none is in the area, off the shelf (then machine and receiver are asked).
Alanda artan parçanın etiketini okutun → dönüş deposu (geldiği depo) → miktar → KAYDET. || Scan the label of the part left over in the area → return warehouse (where it came from) → quantity → SAVE.
Parçanın etiketini okutun || Scan the part's label
Parti barkodunu veya ürün etiketini okutun || Scan the lot barcode or product label
Önce parçanın etiketini okutun || First scan the part's label
Bu ekranda adres değil, parçanın etiketini okutun || On this screen scan the part's label, not an address
Ana depoya iade || Return to main warehouse
Küçük depoya iade || Return to small warehouse
İade || Return
Tüket || Consume
Gelen ürünü giriş alanına al: parti kodu şimdi verilir, etiketi ürüne yapıştırılır || Take the incoming product into the receiving area: the lot code is given now and its label goes on the product
Parti etiketini okut, rafı seç: partinin tamamı rafa gider || Scan the lot label, choose the shelf: the whole lot goes to the shelf
Tedarikçiden ürün geldiğinde: ürünü ve gelen toplam miktarı girin; kutuda son kullanma tarihi varsa SKT'yi yazın. Kaydedince PARTİ KODU verilir: etiketini basıp ürüne yapıştırın. || When a product arrives from the supplier: enter the product and the total quantity received; if the box has an expiry date, enter it. On saving, the record gets its LOT CODE: print the label and stick it on the product.
Ürünü rafa koyarken: önce PARTİ ETİKETİNİ okutun (ya da yandaki listeden partiyi seçin), sonra rafı seçin / okutun. Miktar partinin tamamıdır, değiştirilemez. Parti kodu olmadan adresleme yapılmaz. || When shelving a product: first scan the LOT LABEL (or pick the lot from the list on the side), then choose / scan the shelf. The quantity is the whole lot and cannot be changed. No putaway without a lot code.
Miktar || Quantity
Partinin miktarı || Lot quantity
Parti || Lot
PARTİ etiketini okutun, sonra Enter || Scan the LOT label, then Enter
Her satır bir parti. Satıra tıklayın: parti seçilir, sonra rafı seçin. Partisiz satıra önce parti kodu verilir. || Each row is a lot. Click a row to select the lot, then choose the shelf. A row without a lot gets a lot code first.
partisiz — önce kod verin || no lot — assign a code first
Giriş alanındaki partisiz stoğa parti kodu ver ve etiketini bas; ardından adreslenebilir || Give stock without a lot in the receiving area a lot code and print its label; then it can be put away
Parti kodu ver || Assign lot code
Parti kodu ver ({} {} partisiz) || Assign lot code ({} {} without lot)
— okutun veya seçin — || — scan or choose —
Bu partinin miktarı ({}) — partisiz toplam {}: || Quantity of this lot ({}) — total without lot {}:
Parti kodu verildi: {} · etiketini basıp ürüne yapıştırın, sonra rafı seçin || Lot code assigned: {} · print the label, stick it on the product, then choose the shelf
Bu stok partisiz: önce 'Parti kodu ver' ile kodu verip etiketini basın || This stock has no lot: first use 'Assign lot code' and print its label
Parti kodu yok || No lot code
Kaydedince parti kodu verilir; etiketini basıp ürüne yapıştırın. || On saving, the record gets its lot code; print the label and stick it on the product.
Partisiz stok adreslenemez: İşlemler → Adresleme → 'Parti kodu ver' || Stock without a lot cannot be put away: Operations → Putaway → 'Assign lot code'
Adreslemede parti bölünmez: partinin tamamı || Lots are not split at putaway: the whole lot
Adresleme parti koduyla yapılır: önce parti etiketini okutun veya partiyi seçin || Putaway needs a lot code: first scan the lot label or choose the lot
Partisiz stok adreslenemez: önce 'Parti kodu ver' ile kod verip etiketini basın || Stock without a lot cannot be put away: first use 'Assign lot code' and print its label
{} partisi bütün olarak adreslenir: {} {} ({} girildi) || Lot {} is put away as a whole: {} {} ({} entered)
Giriş stoğuna parti kodu verildi || Lot code assigned to receiving-area stock
Şimdi yedek al || Back up now
Yedek alınıyor… || Backing up…
1 saat sessize al (hata bildirimleri yine gelir) || Mute for 1 hour (errors still shown)
Sessiz ({}'e kadar) — açmak için tıklayın || Muted (until {}) — click to unmute
Son kontrol: {} || Last check: {}
Son kontrol: henüz yok || Last check: not yet
Son yedek: {} || Last backup: {}
Son yedek: yok || Last backup: none
Kontrol tamamlandı || Check complete
Yedek alındı || Backup taken
Yedek alınamadı || Backup failed
Uygulama yalnız etkinleştirilmiş bilgisayarlarda çalışır || The application only runs on activated computers
Geliştirme sürümü (cihaz kilidi yok) || Development build (no device lock)
Etkinleştirme kodu gir… || Enter activation code…
Etkinleştirme kodu || Activation code
Etkinleştirme kodu (satıcının gönderdiği WMS3-… metnini yapıştırın) || Activation code (paste the WMS3-… text your vendor sent)
Kayıtlı: || Registered to:
Bu bilgisayar etkinleştirildi · Kayıtlı: {} || This computer has been activated · Registered to: {}
Uygulamayı kapat || Close the application
Yapıştır || Paste
Etkinleştirme kodunu girin || Enter the activation code
Cihaz etkinleştirme || Device activation
Bu bilgisayarın cihaz kodu: || This computer's device code:
Bu bilgisayar etkin || This computer is activated
Bu bilgisayar etkinleştirildi || This computer has been activated
Bu bilgisayar için izin yok. Cihaz kodunu satıcınıza iletin, verilen kodu girin. || This computer is not authorised. Send the device code to your vendor and enter the code you receive.
Kod bu bilgisayar için geçerli değil (cihaz kodunu doğru ilettiğinizden emin olun) || The code is not valid for this computer (make sure you sent the correct device code)
Depo Yönetimi'ni kaldır || Uninstall Warehouse Management
Bu kopya kurulum programıyla kurulmamış; kaldırılacak bir kurulum yok. || This copy was not installed with the setup program; there is no installation to remove.
Depo Yönetimi açık (bildirim alanında da olabilir). Önce uygulamadan çıkın, sonra yeniden deneyin. || Warehouse Management is open (it may be in the notification area). Exit the app first, then try again.
Windows standart kaldırma programını engelledi (Akıllı Uygulama Denetimi). Depo Yönetimi bu programla kaldırılsın mı? || Windows blocked the standard uninstaller (Smart App Control). Remove Warehouse Management with this program instead?
Verileriniz (veritabanı, yedekler, cihaz izni) silinmez. || Your data (database, backups, device licence) is not deleted.
Program kaldırıldı. Verileriniz silinmedi: || The program has been removed. Your data was not deleted:
Yeniden kurduğunuzda kaldığınız yerden devam edilir. || When you reinstall, you continue where you left off.
Firma || Company
Kenar çubuğunda ve pencere başlığında görünür (kurulumda girilen ad) || Shown in the sidebar and the window title (the name entered during setup)
Firma adı || Company name
örn. ABC Makina A.Ş. || e.g. ABC Machinery Inc.
Firma adı kaydedildi || Company name saved
Verileriniz ve lisansınız ne olsun? || What should happen to your data and licence?
Verileri ve lisansı koru (önerilen) || Keep data and licence (recommended)
Yalnız program kaldırılır. Yeniden kurduğunuzda kaldığınız yerden, yeniden kod girmeden devam edersiniz. || Only the program is removed. When you reinstall you continue where you left off, without entering a code again.
Yedekle, sonra sil || Back up, then delete
Veriler ve lisans tek bir zip dosyasına yedeklenir; yedek doğrulandıktan sonra bu bilgisayardan silinir. || Data and licence are backed up into a single zip file; after the backup has been verified they are deleted from this computer.
Klasör seç… || Choose folder…
Verileri ve lisansı sil || Delete data and licence
Veritabanı, yedekler, günlükler, ayarlar ve cihaz etkinleştirmesi kalıcı olarak silinir. Geri alınamaz. || The database, backups, logs, settings and the device activation are permanently deleted. This cannot be undone.
Verilerin kalıcı olarak silineceğini anladım || I understand the data will be permanently deleted
Veri klasörü: || Data folder:
dosya || files
Veritabanı bu klasörün dışında: || The database is outside this folder:
Paylaşılan veritabanına kaldırma sırasında dokunulmaz (yedeklenmez, silinmez). || A shared database is not touched by the uninstall (not backed up, not deleted).
Yedekle ve kaldır || Back up and uninstall
Sil ve kaldır || Delete and uninstall
Verileriniz ve lisansınız korundu: || Your data and licence were kept:
Yedek alınamadı; hiçbir şey silinmedi ve program kaldırılmadı. || The backup failed; nothing was deleted and the program was not removed.
Yedek alındı ve doğrulandı: || Backup written and verified:
Bazı dosyalar silinemedi (kullanımda olabilir); elle silebilirsiniz: || Some files could not be deleted (they may be in use); you can delete them by hand:
Veriler, ayarlar ve lisans bu bilgisayardan silindi. || Data, settings and licence were deleted from this computer.
Tamam'a bastığınızda program kaldırılacak. || The program will be removed when you press OK.
Yedek klasörü yok: {} || Backup folder does not exist: {}
Yedek klasörü, silinecek veri klasörünün içinde olamaz || The backup folder cannot be inside the data folder that will be deleted
Veritabanı kullanımda, yedeklenemedi: {} || The database is in use and could not be backed up: {}
Yedek doğrulanamadı; hiçbir şey silinmedi || The backup could not be verified; nothing was deleted
Üstteki kartlar || Cards at the top
Hızlı düğmeler || Quick buttons
Kalem sayısı, toplam adet, kritik stok, küçük depo, alandaki parçalar ve bugünkü işlemler. Karta tıklayınca ilgili liste açılır. || Item count, total quantity, critical stock, small warehouse, parts in the area and today's operations. Clicking a card opens the related list.
Sağ üstteki Stok ekle, Adresleme, Adres transferi, Kullanım ve Sayım düğmeleri doğrudan o işlemi açar. || The Add stock, Putaway, Address transfer, Usage and Count buttons at the top right open that operation directly.
Durum renkleri || Status colours
Excel || Excel
Kritik: miktar min seviyesinde ya da altında. Uyarı: min seviyesine yaklaşıyor. Seviyeler Stok kuralları sayfasında tanımlanır. || Critical: the quantity is at or below the min level. Warning: it is getting close to the min level. Levels are defined on the Stock rules page.
Görünen listeyi Excel'e aktarabilirsiniz; filtre ve arama aktarıma da uygulanır. || You can export the visible list to Excel; the filter and the search apply to the export too.
Yazıcı || Printer
Etiket boyutu ve içeriği şablondan gelir. Şablonu düzenleyerek firma adını, alanları ve kenarlığı değiştirebilirsiniz; önizleme anında güncellenir. || The label size and content come from the template. Edit the template to change the company name, the fields and the border; the preview updates at once.
A4 yazıcıya sayfa olarak ya da etiket yazıcısına (rulo, ZPL) basılır. PDF olarak da kaydedebilirsiniz. || Labels print as sheets on an A4 printer or on a label printer (roll, ZPL). You can also save them as PDF.
Mühür || Seal
Kayıtlar birbirine mühürle bağlıdır: bir kayıt sonradan değiştirilirse ya da silinirse denetimde ortaya çıkar. || Entries are chained with a seal: if an entry is changed or deleted afterwards, the audit reveals it.
Pasif yapma || Deactivating
Hareket görmüş ürün silinmez; pasif yapılır ve listelerde görünmez, geçmişi korunur. || A product that has movements is not deleted; it is deactivated, disappears from the lists and keeps its history.
Miktar min × çarpan değerinin altına inince ürün 'Uyarı' olur. Çarpan Ayarlar → Stok ve denetim'de belirlenir. || When the quantity falls below min × factor the product becomes 'Warning'. The factor is set in Settings → Stock and audit.
Genel || General
Kendi hesabınız ve parolanız, tema (açık / koyu), vurgu rengi ve dil. Görünüm ayarları bu bilgisayarda hatırlanır. || Your own account and password, theme (light / dark), accent colour and language. Appearance settings are remembered on this computer.
Firma adı, uyarı eşiği, son kullanma uyarısı, oturum zaman aşımı ve veri tutarlılığı denetimi. || Company name, warning threshold, expiry warning, session timeout and the data consistency audit.
Excel'den ürün aktarımı, elle yedek alma ve geri yükleme. Otomatik yedek her gün alınır ve son 14 gün saklanır. || Product import from Excel, manual backup and restore. An automatic backup is taken every day and the last 14 days are kept.
Yedek kopyası klasörünü (ağ / USB) mutlaka ayarlayın: yalnız bu bilgisayardaki yedek, disk bozulursa kaybolur. || Always set up the backup copy folder (network / USB): a backup that is only on this computer is lost if the disk fails.
Günlük e-posta özeti, haftalık Excel raporu ve arka planda çalışma (yedek ve stok uyarıları pencere kapalıyken de sürer). || Daily email summary, weekly Excel report and running in the background (backups and stock alerts continue while the window is closed).
Sorun bildirirken Destek paketi oluştur ile sistem bilgisi ve günlükleri tek dosyada gönderin. || When reporting a problem, use Create support pack to send the system information and the logs in one file.
Sürüm, cihaz kilidi ve kayıtlı ad, güncelleme klasörü. Güncelleme klasörü ayarlanırsa yeni sürüm bütün bilgisayarlarda bildirilir. || Version, device lock and registered name, update folder. If an update folder is set, a new version is announced on all computers.
Depo ve raflar || Warehouse and shelves
Toplu adres üret: depoyu (Ana depo / Küçük depo), raf harflerini, bölme ve kat sayısını girin. Tek adres ekle: depoyu seçin, raf kodunu yazın (ör. E1-1). Raf kodu = raf harfi + bölme - kat; etiketini Etiketler sayfasından basıp rafa yapıştırın. || Generate locations in bulk: enter the warehouse (Main warehouse / Line-side store), rack letters, number of bays and levels. Add single location: choose the warehouse, type the shelf code (e.g. E1-1). Shelf code = rack letter + bay - level; print its label on the Labels page and stick it on the shelf.
Raf || Shelf
Ürünün rafı yoksa Stok ekle boş bir raf önerir; başka raf seçebilir veya yeni raf yazabilirsiniz (zorunlu). Stok ekle rafa koymaz, yalnız rafı tanımlar; Adreslemede ürün yalnız bu rafa konur. || If the product has no shelf, Add stock suggests a free one; you can pick another shelf or type a new one (required). Add stock does not shelve the product, it only defines the shelf; Putaway places the product only on that shelf.
Özel alanlar || Special areas
Giriş alanı, yolda, karantina ve ekipman alanı sistem adresleridir; silinmez. Stok buralara ilgili işlemle kendiliğinden girer. || Receiving, in transit, quarantine and the equipment area are system locations; they cannot be deleted. Stock enters them automatically through the related operation.
Silme || Deleting
Üzerinde stok ya da hareket olan adres silinemez; önce stoğu başka adrese taşıyın. || A location that has stock or movements cannot be deleted; move the stock to another location first.
Ne işe yarar || What it is for
Parçanın hangi makinede kullanıldığını izler. Tüketim kaydında makine seçmek zorunludur; makine listesi buradan gelir. || Tracks which machine a part is used on. Choosing a machine is mandatory when consuming; the machine list comes from here.
Makine–parça || Machine–part
Bir makinede kullanılan parçalar kendiliğinden öğrenilir. Makine kartında kullanılan parçaları ve son değişim tarihlerini görürsünüz. || The parts used on a machine are learned automatically. The machine card shows the parts used and the dates of the last replacements.
Yardım || Help
Kullanım kılavuzunu aç || Open the user guide
Raf (tanımlı adres) || Shelf (assigned location)
Ana depo ve küçük depo rafları (A1-1, B2-3…) ve özel alanlar || Main and line-side store shelves (A1-1, B2-3…) and special areas
Adres nasıl oluşturulur? || How to create locations
Raf kodu: raf harfi + bölme - kat (ör. A3-2 = A rafı, 3. bölme, 2. kat). Önce Toplu adres üret ile rafların hepsini birden oluşturun; sonradan tek raf eklemek için Tek adres ekle. Hem Ana depo hem Küçük depo için geçerlidir. Giriş alanı, ekipman alanı, yolda ve karantina sistem adresleridir; elle oluşturulmaz. || Shelf code: rack letter + bay - level (e.g. A3-2 = rack A, bay 3, level 2). First create all shelves at once with Generate locations in bulk; add a single shelf later with Add single location. Works for both the main warehouse and the line-side store. Receiving, equipment area, in transit and quarantine are system locations; they are not created by hand.
Depoyu seçin, raf kodunu yazın || Choose the warehouse, type the shelf code
Raf kodu || Shelf code
Oluşacak adres: {} || Location to be created: {}
Raf kodunu yazın (ör. E1-1) || Type the shelf code (e.g. E1-1)
Adres eklendi: {} ({}) || Location added: {} ({})
Ürünün tanımlı rafı. Değiştirmek için: Ürünler → ürün kartı → Tanımlı adresler. || The product's assigned shelf. To change it: Products → product card → Assigned locations.
Bu ürünün rafı yok: önerilen boş raf seçildi; başka bir raf seçebilir veya yeni raf yazabilirsiniz. Kaydedince ürünün tanımlı rafı olur. || This product has no shelf yet: a suggested free shelf is selected; you can pick another one or type a new shelf. It becomes the product's assigned shelf when you save.
Boş raf yok — yeni raf yazın (ör. {}:A1-1) veya Adresler sayfasında raf oluşturun || No free shelf — type a new shelf (e.g. {}:A1-1) or create shelves on the Locations page
Raf kodu hatalı: {} (ör. {}:A1-1) || Invalid shelf code: {} (e.g. {}:A1-1)
 · tanımlı raf: {} ||  · assigned shelf: {}
 <b>Ürünün rafı yok</b>: Raf alanından seçin veya yazın (zorunlu). ||  <b>The product has no shelf</b>: pick or type one in the Shelf field (required).
Bu ürünün rafı yok: Raf alanından bir raf seçin veya yazın || This product has no shelf: pick or type a shelf in the Shelf field
Bu ürünün tanımlı rafı yok; mühendis Ürünler → ürün kartı → Tanımlı adresler'den rafını tanımlamalı (yeni ürünlerde raf Stok ekle'de seçilir) || This product has no assigned shelf; an engineer must define it in Products → product card → Assigned locations (for new products the shelf is chosen at Add stock)
 Raf: <b>{}</b> (tanımlı). ||  Shelf: <b>{}</b> (assigned).
 Raf: <b>{}</b> — kaydedince ürünün tanımlı rafı olur. ||  Shelf: <b>{}</b> — becomes the product's assigned shelf when you save.
Bu ürünün {} deposunda tanımlı rafı var: {}. Değiştirmek için Ürünler → ürün kartı → Tanımlı adresler. || This product already has an assigned shelf in the {} warehouse: {}. To change it: Products → product card → Assigned locations.
Hat / bölüm seçin ya da yazın, örn. Hat 1, Paketleme || Choose or type the line / department, e.g. Line 1, Packaging
Hattaki yeri, örn. 2. istasyon, baskı 1 || Position on the line, e.g. station 2, print 1
örn. Örnek Makine, SMC || e.g. Örnek Makine, SMC
Makine modeli || Machine model
Seri no || Serial no
Hat / bölüm || Line / department
İstasyon || Station
Üretici || Manufacturer
Model || Model
Makine, hat, üretici, model ara… || Search machine, line, manufacturer, model…
Tüm hatlar || All lines
Hat || Line
Makine bilgileri: istasyon, üretici, model, seri no || Machine details: station, manufacturer, model, serial no
Bilinmeyen makine alanı: {} || Unknown machine field: {}
Tüm makineler || All machines
Tüm parçalar || All parts
Tüm parçalar (yazarak arayın) || All parts (type to search)
Süzgeçleri temizle || Clear filters
Makine kullanım analizi || Machine usage analysis
Makine başına kullanım, parça çeşidi, arıza / bakım dağılımı || Usage per machine, part types, breakdown / maintenance split
Kullanım trendi || Usage trend
Haftalık / aylık kullanım, önceki dönemle karşılaştırma || Weekly / monthly usage, compared with the previous period
Parça çeşidi || Part types
Kullanılan adet || Quantity used
En çok kullanılan parça || Most used part
En çok parça kullanan || Uses the most parts
Arıza kaynaklı kullanım || Uses due to breakdown
Hat sayısı || Number of lines
Hafta başı || Week starting
Önceki döneme göre || Vs previous period
Haftalık kullanım sayısı || Weekly number of uses
Aylık kullanım sayısı || Monthly number of uses
Arıza / periyodik bakım, tüketim kaydındaki 'ne için' seçimine göre sayılır. Hat, makine ve parça süzgeçleri uygulanır. || Breakdown / periodic maintenance are counted from the 'what for' choice of the consumption record. The line, machine and part filters apply.
Hatlara göre kullanım sayısı: {} || Uses by line: {}
Karşılaştırma: aynı uzunluktaki önceki dönem ({} – {}). Bir parçanın ya da makinenin eğilimini görmek için Parça / Makine süzgecini seçin. || Comparison: the previous period of the same length ({} – {}). Choose the Part / Machine filter to see the trend of one part or machine.
Analiz || Analysis
Makine kullanım analizi: makine başına kullanım, arıza / bakım dağılımı. Kullanım trendi: haftalık / aylık seyir, önceki dönemle karşılaştırma. Kullanım raporlarında Hat, Makine ve Parça süzgeçleri vardır. || Machine usage analysis: usage per machine, breakdown / maintenance split. Usage trend: weekly / monthly course, compared with the previous period. The usage reports have Line, Machine and Part filters.
Eksik / sipariş listesi: ne, ne kadar sipariş edilmeli, siparişte olan. Yaşlanan stok, Son kullanma. || Shortage / order list: what to order and how much, what is already on order. Ageing stock, Expiry.
Sayım farkları, Geri alma nedenleri. || Count differences, Undo reasons.
© 2026 {}. MIT lisansı ile sunulur. || © 2026 {}. Released under the MIT License.
Stok, hareket defterinden hesaplanır; hareketler silinemez, yanlış kayıt ters kayıtla düzeltilir. || Stock is calculated from the movement ledger; movements cannot be deleted, a wrong entry is corrected with a reversing entry.
Toplu yükleme || Bulk load
Yükleme Excel'ini indir || Download the load workbook
Excel'i yükle… || Load the Excel file…
Yükleme klasörünü aç || Open the load folder
Resimlerle || With pictures
Boş uygulamada boş form; sonra kayıtlı bilgiler ve stokla dolu || An empty form in an empty application; later filled with the stored data and stock
Önce kontrol edilir; yönetici parolası gerekir || It is checked first; the administrator's password is needed
Stok hareketi olduğu için ilk yükleme kapalı || The first load is closed because there are stock movements
İlk yükleme {} tarihinde yapıldı || The first load was done on {}
Yükleme yapılmadı || Nothing was loaded
Yükleme tamamlandı || Load completed
Yükleme tamamlanamadı: {}. Bu sayfadaki yükleme durumunu kontrol edin || The load could not be completed: {}. Check the load status on this page
{} stok kaydı, {} yeni raf, {} yeni ürün ve {} resim yüklendi || {} stock records, {} new shelves, {} new products and {} pictures loaded
Klasör açılamadı: {} || Could not open the folder: {}
Onay için {} yazın || Type {} to confirm
Yönetici parolanız || Your administrator password
Parola hatalı || Wrong password
Bu işlemi yalnız yönetici yapabilir || Only an administrator can do this
Dosya kontrol edildi, henüz hiçbir şey kaydedilmedi. Tek bir hata bile varsa hiçbir şey yüklenmez. || The file was checked, nothing has been saved yet. With even one error nothing is loaded.
Yeni raf || New shelves
Stok kaydı || Stock records
Miktarı boş || No quantity
Miktar boş || No quantity
Toplam miktar || Total quantity
Açılacak raflar || Shelves to be created
Ürünü bulunamayan resim dosyaları || Picture files without a product
Stok girilmeyecek || No stock will be entered
Yükle… || Load…
Yükle || Load
Önce hataları düzeltin || Correct the errors first
Yüklenecek raf veya stok yok || No shelf or stock to load
Excel hazırlanıyor… || Preparing the Excel file…
Yükleme Excel'ini kaydet || Save the load workbook
Yükleme Excel'i kaydedildi || The load workbook was saved
Yükleme Excel'ini seç || Choose the load workbook
Dosya kontrol ediliyor… || Checking the file…
Prova yapılıyor… || Rehearsing…
Geri yükle || Restore
Yüklemeyi geri al || Undo the load
Her şeyi sıfırla || Reset everything
Devam… || Continue…
Şu anda: {} ürün, {} raf, {} stok kaydı, {} hareket, {} makine, {} resim, {} kullanıcı || Now: {} products, {} shelves, {} stock records, {} movements, {} machines, {} pictures, {} users
{} yüklemesinden önceki yedeğe döner. Sonradan yapılan {} hareket ve diğer tüm kayıtlar da silinir. Kullanıcılar kalır. || Goes back to the backup from before the load of {}. The {} movements and all other records made since then are removed as well. The users stay.
Geri alınacak ilk yükleme yok || There is no first load to undo
Bütün kayıtlar silinir. Yalnız {} yönetici hesabı ve temel ayarlar kalır; diğer kullanıcılar da silinir. || All records are removed. Only {} administrator accounts and the basic settings stay; the other users are removed too.
Önce veriler ve resimler iki yere yedeklenir. Sonra uygulama kapanır ve yükleme yeniden açılır. || First the data and pictures are backed up in two places. Then the application closes and the load is possible again.
Sıfırlama yapılmadı || Nothing was reset
Sıfırlama tamamlanamadı: {} || The reset could not be completed: {}
Sıfırlama tamamlandı. Önceki durumun yedekleri:\n{}\n{}\n\nUygulama şimdi kapanacak. || The reset is complete. Backups of the previous state:\n{}\n{}\n\nThe application will close now.
Başka açık oturum var: {}. Önce hepsi çıkış yapsın || Other sessions are open: {}. They must all sign out first
Yeni veritabanı doğrulanamadı, hiçbir şey değişmedi: {} || The new database could not be verified, nothing was changed: {}
Yedekten sonra başka bir kayıt yapıldı; hiçbir şey değişmedi. Yeniden deneyin || Another record was made after the backup; nothing was changed. Try again
Yedekten sonra başka bir kayıt yapıldı; hiçbir şey yüklenmedi. Yeniden deneyin || Another record was made after the backup; nothing was loaded. Try again
Sıfırlama yapılamadı, veriler değişmedi: {} || The reset could not be done, the data is unchanged: {}
Sıfırlama yapılamadı, önceki veriler yerine kondu: {} || The reset could not be done, the previous data was put back: {}
Sıfırlama yarım kaldı. Uygulamayı kullanmayın; yedek: {} || The reset was interrupted. Do not use the application; backup: {}
Veritabanı başka bir program tarafından kullanılıyor; hiçbir şey değişmedi || Another program is using the database; nothing was changed
defter ile bakiye farklı || ledger and balance differ
mühür doğrulanamadı: {} || seal not verified: {}
ilk yükleme açılmadı || the first load did not open
İlk yükleme yaptı || Did the first load
Sıfırlama yaptı || Did a reset
İlk yükleme kaydı geri alınamaz; miktarı sayımla düzeltin || A first load record cannot be undone; correct the quantity by a count
İlk yükleme yalnız bir kez yapılabilir || The first load can be done only once
İlk yükleme yalnız hiç stok hareketi yokken, bir kez yapılabilir || The first load can be done only once, while there is no stock movement
Paket sayısı kaldırıldı, kayıt yapılmadı. Sayfayı yenileyin ve gelen toplam miktarı yazın || The number of packages was removed, nothing was saved. Refresh the page and enter the total quantity received
Raf başka depoya ait: {} ({} bekleniyor) || The shelf belongs to another warehouse: {} ({} expected)
Raf kodu hatalı: {} (ör. A1-1) || Wrong shelf code: {} (e.g. A1-1)
{}: eksi olamaz ({}) || {}: cannot be negative ({})
{}: en çok 3 ondalık basamak olabilir ({}) || {}: at most 3 decimal places ({})
{}: '{}' ile sayılan üründe tam sayı olmalı ({}) || {}: must be a whole number for a product counted in '{}' ({})
SKT: tarih olmalı, ör. 31.12.2027 ({}) || Expiry: must be a date, e.g. 31.12.2027 ({})
Depo: 'Ana depo' veya 'Küçük depo' olmalı || Warehouse: must be 'Ana depo' or 'Küçük depo'
'{}' sayfasının başlıkları bulunamadı: {} || The titles of the sheet '{}' were not found: {}
Bu dosya yükleme Excel'i değil ya da sayfa adı değişmiş. Eksik sayfa: {} || This is not the load workbook, or a sheet was renamed. Missing sheet: {}
Bu dosya yükleme Excel'i değil: raf ve miktar sütunları eksik ya da iki kez var. 'Yükleme Excel'ini indir' ile alın, sütun başlıklarını değiştirmeyin. || This is not the load workbook: the shelf and quantity columns are missing or there twice. Get it with 'Download the load workbook' and do not change the column titles.
Bu sütun tanınmadı, yüklenmez || This column is not known, it is not loaded
{} bir raf değil, sistem adresidir || {} is not a shelf but a system location
Aynı raf iki türlü yazılmış: {} ve {} || The same shelf is written in two ways: {} and {}
Raf boş || The shelf is empty
SKT var ama miktar boş || There is an expiry date but no quantity
SKT var ama miktar 0 || There is an expiry date but the quantity is 0
Bu ürün SKT'siz kayıtlı; önce ürün kartında 'SKT var' seçin ya da tarihi silin || This product is stored without expiry; choose 'has expiry' on the product card first, or delete the date
Bu ürün aynı rafta ikinci kez yazılmış ({}, {}. satır). Toplam miktarı tek satıra yazın || This product is on the same shelf a second time ({}, row {}). Enter the total quantity on one row
Raf boş: {} {} giriş alanına konur || No shelf: {} {} goes to the receiving area
SKT'li ürün ama SKT yazılmamış; yüklemeden sonra eklenemez || A product with expiry but no date; it cannot be added after the load
SKT geçmiş: {} || Expired: {}
Raf veya miktar yazılmış ama ürün yok || There is a shelf or quantity but no product
{}: hedef var ama min boş || {}: there is a target but no minimum
{}: hedef ({}) min'den ({}) küçük olamaz || {}: the target ({}) cannot be below the minimum ({})
Ürün boş: stok kodunu yazın || The product is empty: enter the stock code
Ürün bulunamadı: stok kodunu, ürün kodunu veya adını tam yazın || Product not found: enter the stock code, the product code or the full name
Birden çok ürüne uyuyor: stok kodunu yazın (yeni ürüne farklı bir ürün kodu verin) || It fits more than one product: enter the stock code (give a new product its own product code)
Raf ve miktar boş || Shelf and quantity are empty
Pasif ürüne raf veya stok yazılamaz || An inactive product cannot have a shelf or stock
Çok fazla parti var (en çok {} parti, parti başına {} raf) || Too many lots (at most {} lots, {} shelves per lot)
Dosyada {} hata var; hiçbir şey yüklenmedi || The file has {} errors; nothing was loaded
Dosyada raf veya miktar yok. Yalnız ürün bilgisi için 'Excel'den ürün aktar' kullanın || The file has no shelf or quantity. For product data only, use 'Import products from Excel'
Denetim mührü doğrulanamadı; hiçbir şey yüklenmedi || The audit seal could not be verified; nothing was loaded
Yüklenen stok Excel ile aynı değil; hiçbir şey yüklenmedi || The loaded stock is not the same as the Excel file; nothing was loaded
Hareket mührü doğrulanamadı; hiçbir şey yüklenmedi || The movement seal could not be verified; nothing was loaded
Prova doğrulanamadı; hiçbir şey yüklenmedi || The rehearsal could not be verified; nothing was loaded
Yükleme iptal edildi, hiçbir şey değişmedi || The load was cancelled, nothing was changed
Veriler provadan sonra değişti; hiçbir şey yüklenmedi. Yeniden deneyin || The data changed after the rehearsal; nothing was loaded. Try again
Aynı stok kodu {}. satırda da var || The same stock code is also on row {}
Yedekteki dosya bozuk: {} || A file in the backup is damaged: {}
Yedek doğrulanamadı: {} || The backup could not be verified: {}
Yedek için diskte yer yok: {} || No disk space for the backup: {}
İkinci yedek kopyası doğrulanamadı || The second copy of the backup could not be verified
Yedek alınamadı, hiçbir şey değişmedi: {} || The backup could not be taken, nothing was changed: {}
Geçersiz yedek adı || Invalid backup name
Yükleme öncesi yedek bulunamadı veya değişmiş: {} || The backup from before the load is missing or was changed: {}
Yedekteki veritabanı bozuk || The database in the backup is damaged
Raflar, ürünler, resimler ve stok tek Excel'den; stok yalnız bir kez yüklenir || Shelves, products, pictures and stock from one Excel file; stock is loaded only once
Stok henüz yüklenmedi; toplu yükleme açık || Stock has not been loaded yet; the bulk load is open
Stok yüklenmeden ilk yükleme yapılmış sayılamaz || Without stock the first load cannot count as done
Stoksuz yükleme yaptı || Did a load without stock
Yalnız bilgileri kaydet… || Save the data only…
Yalnız bilgileri kaydet || Save the data only
Dosyada yüklenecek miktar yok: stok YÜKLENMEZ, yalnız raflar ve bilgiler kaydedilir. Toplu yükleme açık kalır; miktarları yazıp yeniden yükleyebilirsiniz. || The file has no quantity to load: stock is NOT loaded, only the shelves and the data are saved. The bulk load stays open; enter the quantities and load again.
{} stok kaydı yüklenir. {} üründe miktar boş: bu yüklemeden sonra onların stoğu yalnız Mal geldi ile girilebilir. Hepsini yüklemek için önce miktarları tamamlayın. || {} stock records will be loaded. {} products have no quantity: after this load their stock can only be entered with Goods arrived. To load everything, complete the quantities first.
{} stok kaydı yüklenir. Stok yalnız bir kez yüklenebilir. || {} stock records will be loaded. Stock can be loaded only once.
Önce prova yapılır ve iki yere tam yedek alınır. || A rehearsal and a full backup in two places come first.
Raflar ve bilgiler kaydedildi, stok YÜKLENMEDİ. Miktarları yazıp yeniden yükleyin || The shelves and the data were saved, stock was NOT loaded. Enter the quantities and load again
Kodları karşılaştırıp onaylayın. Onaylanan kod sipariş listesine girer. Birden çok satır seçebilirsiniz. || Compare the codes and approve them. An approved code is used on the order list. You can select several rows.
IFS kodunu onaylama || Approving IFS codes
IFS yok || No IFS
onay bekliyor || waiting for approval
{} · onay bekliyor || {} · waiting for approval
KRİTİK: IFS kodu onaylanmadı ({}). Yönetici onaylamalı. || CRITICAL: the IFS code is not approved ({}). The administrator has to approve it.
KRİTİK: IFS kodu yok. Sipariş için onaylı IFS kodu gerekir. || CRITICAL: there is no IFS code. Ordering needs an approved IFS code.
Onayla ({}) || Approve ({})
Reddet ({}) || Reject ({})
{} IFS kodu onaylansın mı? || Approve {} IFS codes?
{} IFS kodu reddedilsin mi? Reddedilen kodlar silinir. || Reject {} IFS codes? Rejected codes are removed.
IFS kodu: || IFS code:
üründe yok || products have none
kod onay bekliyor || codes wait for approval
Eksikleri göster || Show the missing ones
Onaylı IFS kodu olmayan ürün sipariş listesinde eksik görünür. Yalnız yöneticiye gösterilir. || A product without an approved IFS code is incomplete on the order list. Shown only to the administrator.
<span style='color:{}; font-weight:700'>⛔ IFS kodu:</span> <b>{}</b> üründe yok · <b>{}</b> kod onay bekliyor || <span style='color:{}; font-weight:700'>⛔ IFS code:</span> <b>{}</b> products have none · <b>{}</b> codes wait for approval
<span style='color:{}; font-weight:700'>⛔ IFS kodu:</span> <b>{}</b> üründe yok || <span style='color:{}; font-weight:700'>⛔ IFS code:</span> <b>{}</b> products have none
<span style='color:{}; font-weight:700'>⛔ IFS kodu:</span> <b>{}</b> kod onay bekliyor || <span style='color:{}; font-weight:700'>⛔ IFS code:</span> <b>{}</b> codes wait for approval
Aramaya uyan kayıt yok || No record matches the search
Benzer ad yok || No similar names
Metin türünde teknik özellik yok. Önce Kategoriler bölümünde ekleyin || There is no text property. Add one under Categories first
Bu kontrolde eksik ürün yok || No product is missing this
Makine yok || No machines
Ekipman yok || No equipment
Çift tıklayın: ekipman açılır || Double click: opens the equipment
Aktif yap || Activate
Kategori değişmiş || The category has changed
Bu kategori siz düzenlerken başka yerde değiştirildi; değişiklikleriniz kaydedilmedi. || This category was changed elsewhere while you were editing it; your changes were not saved.
Değişiklikleriniz bırakılıp yeni hâli yüklensin mi? || Discard your changes and load its new state?
{} · {} ürün || {} · {} products
Metin || Text
Sayı || Number
Günlük yedek ve resimler ağ klasörüne / USB'ye de kopyalanır. Son 30 yedek ve son 12 ayın birer yedeği tutulur; kopyalanan resimler silinmez. || The daily backup and the pictures are also copied to a network folder / USB. The last 30 backups and one for each of the last 12 months are kept; copied pictures are never deleted.
Bugün verilebilecek parti kodu sayısı doldu ({}). Yarın devam edin || The number of lot codes that can be given in one day is used up ({}). Continue tomorrow
{} partisi en çok {} kez bölünebilir || Lot {} can be divided at most {} times
Farkları işlemeden kapat || Close without applying the differences
Sayımı kapat || Close the count
{} sayımı kapat || Close {} counts
Sayım kapanır, stok değişmez. Raf yeniden işlem görebilir || The count is closed and the stock does not change. The shelf can be used again
Seçili raflardaki açık sayımı kapatır; stok değişmez || Closes the open count of the selected shelves; the stock does not change
Pasife alınanlar || Deactivated
Pasife alınanlar ({}) || Deactivated ({})
Ürün silinmez: listeden kalkar, 'Pasife alınanlar' bölümünde bilgileriyle durur ve yeniden aktifleştirilebilir || The product is never deleted: it leaves the list, stays under 'Deactivated' with all its data and can be activated again
Ürün pasife alındı; 'Pasife alınanlar' bölümünde duruyor || Product deactivated; it is under 'Deactivated'
Pasife alınmış ürün yok || No deactivated products
Açık sayımı olan bir raf seçin || Select a shelf with an open count
Sayım kapatılamadı || The count could not be closed
{} sayım kapatıldı; stok değişmedi || {} counts closed; the stock did not change
Sayım #{} kapatıldı; stok değişmedi || Count #{} closed; the stock did not change
Sayım #{} kapatıldı; farklar işlenmedi, stok değişmedi || Count #{} closed; the differences were not applied, the stock did not change
Sayım #{} kapatılsın mı? Farklar stoğa işlenmez. || Close count #{}? The differences are not applied to the stock.
{} rafın sayımı kapatılsın mı? Stok değişmez. || Close the count of {} shelves? The stock does not change.
Sayılmış ve onay bekleyen {} rafın farkları işlenmez: {} || The differences of {} counted shelves waiting for approval are not applied: {}
Sayım kapatıldı; farklar işlenmedi, stok değişmedi || Count closed; the differences were not applied, the stock did not change
Sayım kapatıldı; stok değişmedi || Count closed; the stock did not change
Bu sayım zaten kapanmış || This count is already closed
İşlenmeden kapatıldı || Closed without applying
{} rafında açık sayım var (#{}). Sayım bitene ya da kapatılana kadar bu rafa stok girmez, bu raftan stok çıkmaz || Shelf {} has an open count (#{}). Until the count is finished or closed, no stock goes in or out of this shelf
Bu rafta açık sayım var; sayım bitene ya da kapatılana kadar stok girip çıkamaz || This shelf has an open count; no stock can go in or out until the count is finished or closed
Ürün pasife alındı — {} || Product deactivated — {}
Gerekmiyorsa kapatın || Close it if it is not needed
Seçili sayımı kapat || Close the selected count
Seçili rafların sayımı kapatılsın mı? Stok değişmez. || Close the count of the selected shelves? The stock does not change.
Sayım kapatılsın mı? Farklar stoğa işlenmez. || Close the count? The differences are not applied to the stock.
Fiyatı bilinen kullanım || Usage with a known price
{} parçanın birim fiyatı girilmemiş: bu parçaların {} kullanımı maliyete katılmadı (tabloda '—'). Toplam bu yüzden gerçek maliyetten düşüktür. Fiyat: Ürünler → ürün kartı → Birim fiyat. || {} parts have no unit price: {} of their usages are not in the cost ('—' in the table). The total is therefore lower than the real cost. Price: Products → product card → Unit price.
Maliyet = kullanılan miktar × parçanın kullanıldığı gündeki birim fiyatı. Fiyat sonradan değişse de geçmiş maliyet değişmez. Kullanılmadan geri dönen parçalar maliyetten düşülür, iptal edilen işlemler sayılmaz. || Cost = quantity used × the unit price on the day it was used. A later price change does not change past costs. Parts returned unused are deducted, cancelled operations are not counted.
Kullanım maliyeti (eksik) || Usage cost (incomplete)
Dönem maliyeti || Cost of the period
Dönem maliyeti (eksik) || Cost of the period (incomplete)
Toplam tutar || Total amount
Toplam tutar (eksik) || Total amount (incomplete)
Maliyet özeti || Cost summary
Dönemde nereye ne kadar harcandı; önceki dönemle karşılaştırma || Where the money went in the period; compared with the previous period
Payı || Share
Önceki dönem || Previous period
Değişim || Change
Günlük ortalama || Daily average
Önceki dönem: {} – {} (aynı uzunlukta, {} gün). Değişim = bu dönem ile önceki dönem arasındaki fark. || Previous period: {} – {} (the same length, {} days). Change = the difference between this period and the previous one.
Pasife alma nedeni || Reason for deactivation
Yalnız görünen satırları aktar || Export visible rows only
Ürüne ekle || Add to product
Kullanım geçmişinde işlem anındaki makine adı ve hat gösterilir. || Usage history shows the machine name and line recorded at the time.
Sonraki adım: <b>{}</b> rafına koy. || Next step: put away on shelf <b>{}</b>.
Fiyat geçmişi || Price history
Ürün kartındaki birim fiyat değişiklikleri || Unit price changes on product records
Önceki fiyat || Previous price
Yeni fiyat || New price
Kod, ad veya teknik özellik ara (ör. 12,5 mm)… || Search code, name or specification (e.g. 12.5 mm)…
Toplam yalnız seçili para birimindeki kayıtları içerir. Diğer tutarlar kullanım geçmişindedir. || Totals include only entries in the selected currency. See usage history for other amounts.
Yedeği sına… || Test backup…
Sınanacak yedek || Backup to test
Son başarılı geri yükleme provası: {} || Last successful restore test: {}
Yedek doğrulandı || Backup verified
{} parçanın birim fiyatı girilmemiş: {} hareketin tutarı bilinmiyor. || No unit price was recorded for {} parts. The amount is unknown for {} movements.
Para birimi kaydedilmemiş || Currency not recorded
Ayrı tutarlar: {} || Separate amounts: {}
Çift tıklayın: bu satırın kullanım geçmişi açılır || Double-click to open the usage history for this row
Küçük depo ortak stok alanı kullanır. Raflar ana depoda tanımlanır. || The line-side store uses one shared stock area. Shelves are defined in the main warehouse.
Raflar ana depoda tanımlanır. || Shelves are defined in the main warehouse.
Benzer marka var: {}. Mevcut markayı seçin. || A similar brand exists: {}. Choose the existing brand.
Listeden bir değer seçin. Boş bırakmak için ilk seçeneği kullanın. || Choose a list value. To leave it blank, select the first option.
Farklı bir kayıt oluştur || Create a distinct entry
Mevcut değeri seçin veya işlemi iptal edin. || Choose an existing value or cancel.
Benzer ürün bulundu || Similar product found
Kayıtlı ürünleri kontrol edin. Farklı bir ürün olduğundan eminseniz devam edin. || Check the existing products. Continue if you are registering a different item.
Farklı ürünü kaydet || Save as a different product
Forma dön || Back to the form
Listeden bir değer seçin veya aramayı temizleyin. || Choose a list value or clear the search.
Listede ara… || Search the list…
Bu marka ve model kayıtlı. Mevcut ürün kartını açın. || This brand and model already exist. Open the existing product.
Kategori değişince şu alanların türü veya birimi değişiyor: {}. Değerleri not edip bu alanları boşaltın. || The new category changes the type or unit for {}. Write down these values, then clear the fields.
Kategori değişince şu alanların türü veya birimi değişiyor: {}. Değerleri yeni kategoriye göre girin. || The new category changes the type or unit for {}. Enter the values for the new category.
Benzer marka var. Listeden mevcut markayı seçin. || A similar brand exists. Choose the existing brand from the list.
Çok fazla başarısız giriş denemesi. Birkaç dakika sonra tekrar deneyin || Too many failed sign-in attempts. Please try again in a few minutes
Hücreyi kopyala || Copy cell
Stok kodunu kopyala || Copy stock code
Stok kodu kopyalandı || Stock code copied
Tüm hareketler || All movements
Min = kritik seviye · max = hedef seviye || Min = critical level · max = target level
Ürün yalnız bu raflara konabilir || The product can only go onto these shelves
Etiket || Label
Otomatik kod || Auto code
Zorunlu bilgiler || Required information
Yalnızca ad ve kategori yeterlidir || Only name and category are required
Kimlik ve sınıflandırma || Identity and classification
İsteğe bağlı — sonradan da eklenebilir || Optional — can be added later
Kategori özellikleri || Category properties
Seçili kategoriye göre teknik alanlar || Technical fields for the selected category
Tedarikçi ve fiyat || Supplier and price
Ürün fotoğrafları || Product photos
En çok 3 fotoğraf — ana görünüm, ürün etiketi ve tedarikçi etiketi || Up to 3 photos — main view, product label and supplier label
✓ Kaydetmeye hazır || ✓ Ready to save
* Ürün adı ve kategori gerekli || * Product name and category are required
Raf seçilirse ürün yalnız seçili raflara konabilir || If shelves are selected, the product can only go onto them
Ayarlar bu bilgisayar ve depo veritabanı için yönetilir. || Settings are managed for this computer and the warehouse database.
Her kategorinin stok kodu öneki ve teknik özellik alanları || Stock code prefix and technical fields for each category
Kategori bilgileri || Category details
Kullanıcı ilk girişte yeni parolasını belirler || The user sets a new password on first sign-in
Hesap bilgileri || Account details
Makine bilgileri || Machine details
Ekipman bilgileri || Equipment details
Kimde, nerede, kalibrasyon tarihleri ve fotoğraflar (yalnız bilgi, stoğu etkilemez) || Holder, location, calibration dates and photos (information only, does not affect stock)
Raf kodunu değiştirin veya bu rafa tanımlı ürünleri yönetin || Rename the shelf code or manage products assigned to this shelf
Bu bilgisayarın cihaz kodu || This computer's device code
Satıcının gönderdiği WMS3-… metnini yapıştırın || Paste the WMS3-… text your vendor sent
Tabloda ara (kod, ürün, parti)… || Filter list (code, product, lot)…
Yalnız sayılmayanlar || Uncounted only
Tıklayıp değeri yazın · Enter: kilitle · Esc: sayılmadıya al || Click to type · Enter: lock · Esc: reset to uncounted
{} / {} sayıldı || {} / {} counted
{} bekleyen || {} pending
Temiz || All clear
Küçük depoda {} ürün min seviyesinde; otomatik çekme önerisi için Stok kuralları sayfasında hedef (max) miktarı tanımlayın. || {} products in the line-side store are at/below min; set a target (max) quantity in Stock rules for automatic transfer suggestions.
Stok kurallarını aç || Open stock rules
Transfer ekranı || Transfer screen
Küçük: {} / {} · Ana: {} || Line-side: {} / {} · Main: {}
✓ Tüm ürünler yeterli seviyede || ✓ All products are at adequate levels
✓ Küçük depo hedef seviyelerinde || ✓ Line-side store is at target levels
✓ Atıl stok bulunmuyor || ✓ No dead stock
Ürün kartını aç || Open product card
Önce ürün seçin || Select a product first
Eksik listesine geç || Go to shortage list
Makineleri aç || Open machines
Hareketleri aç || Open movements
Kullanım özetine geç || Go to usage summary
Stok durumunu aç || Open stock status
Sayım sayfasını aç || Open counting
Ürünleri aç || Open products
Seçili dönemde hangi parçadan ne kadar harcandığını ve mevcut stoğun kaç gün yeteceğini gösterir. 14 günden az yetecek satırlara çift tıklayıp stok kurallarını kontrol edin. || Shows how much of each part was used in the selected period and how many days current stock will last. Double-click rows with fewer than 14 days left to review stock rules.
Hangi makine / hatta hangi parçanın ne sıklıkla harcandığını gösterir. Yukarıdan Hat veya Makine seçerek tek bir ekipmana odaklanabilirsiniz. || Shows which parts are consumed on each machine or line. Pick a Line or Machine above to focus on a single piece of equipment.
Her kullanım işlemini tek tek listeler. Arıza veya bakım geçmişini incelemek için tarih, makine ya da parça süzün; Excel / PDF ile paylaşın. || Lists every individual usage record. Filter by date, machine or part to inspect maintenance history, then export to Excel or PDF.
En sık parça tüketen makineleri ve arıza / bakım dağılımını karşılaştırır. Bir makine satırına çift tıklayarak o makinenin tek tek kullanım geçmişini açabilirsiniz. || Compares machines by part usage and breakdown/maintenance split. Double-click a machine row to open its detailed usage history.
Tüketimin haftalık / aylık artış ve azalışını önceki dönemle karşılaştırır. Ani yükseliş görülen dönemlerde hangi parçaların harcandığını Kullanım özeti'nden inceleyin. || Compares weekly or monthly consumption against the previous period. Check Usage summary to see which parts drove sudden spikes.
GECİKTİ ve YAKLAŞIYOR satırları planlı değişim zamanı gelen parçalardır. Değişim aralığı eklemek veya güncellemek için Makineler sayfasını kullanın. || OVERDUE and DUE SOON rows mark parts due for scheduled replacement. Use the Machines page to add or update replacement intervals.
KRİTİK (kırmızı) ve UYARI (sarı) satırlar stok kuralının altındadır. Sağ üstten Talep listesi ile satın alma Excel'i çıkarın veya bir satıra çift tıklayıp ürün detayını açın. || CRITICAL (red) and WARNING (amber) rows are below stock rules. Export the Purchase request Excel from the top right or double-click a row for product details.
Belirlediğiniz gün eşiğinden uzun süredir depoda bekleyen partileri listeler. Kayış, conta gibi yaşlanan malzemeleri öncelikli tüketmek için kontrol edin. || Lists lots sitting in stock longer than the threshold. Review ageing materials such as belts and seals so they are consumed first.
GEÇTİ (kırmızı) partileri kullanmayın; YAKLAŞTI (sarı) partileri öncelikli tüketin. Parti ve raf ayrıntısı için satıra çift tıklayın. || Do not use EXPIRED (red) lots; consume EXPIRING SOON (amber) lots first. Double-click a row for lot and shelf details.
Sayımda sistemden fazla veya eksik çıkan parçaları özetler. Bekleyen sayımları onaylamak ya da yeni sayım açmak için Sayım sayfasına geçin. || Summarises parts that were over or short during stock counts. Open Counting to approve pending differences or start a new count.
Hangi işlemlerin hangi nedenle geri alındığını gösterir. Sık tekrarlanan hataları tespit edip depo akışını iyileştirmek için kullanın. || Shows which operations were reversed and why. Use it to spot recurring mistakes and refine warehouse workflows.
Seçili dönemdeki parça kullanım maliyetlerini makine ve ürün bazında özetler. Birim fiyatı eksik ürünleri tamamlamak için Ürünler sayfasını kullanın. || Summarises part usage costs by machine and product for the selected period. Open Products to fill in any missing unit prices.
Ürün birim fiyatlarının zaman içindeki değişimini listeler. Güncel fiyatı görmek veya değiştirmek için satırdaki ürüne çift tıklayın. || Lists unit price changes over time. Double-click a product row to inspect or update its current price.
Depodaki kullanılabilir stoğun parasal değerini ürün ve depo bazında gösterir. Envanter paylaşımı için sağ üstten Excel veya PDF alabilirsiniz. || Shows the monetary value of available stock by product and warehouse. Export to Excel or PDF from the top right to share inventory valuation.
Güvenli yerel oturum || Secure local session
Parolamı unuttum? || Forgot password?
Parola kurtarma || Password recovery
Yönetici onayıyla geçici parola oluşturun; ilk girişte yeni parolanızı belirlersiniz || Create a temporary password with administrator approval; you will set your own password on next sign-in
Yönetici onayı ile parola sıfırla || Reset password with administrator approval
Parolası sıfırlanacak kullanıcı adı || Username to reset
Yönetici kullanıcı || Administrator
Yönetici kullanıcı adı || Administrator username
Yönetici parolası || Administrator password
Güçlü geçici parola üret || Generate strong temporary password
Geçici parolayı kopyala || Copy temporary password
Yönetici yanınızda değilse || If an administrator is not nearby
Sistem yöneticiniz kendi hesabıyla giriş yapıp Kullanıcılar → Parola sıfırla ekranından sizin için geçici parola oluşturabilir. || Your administrator can sign in with their own account and create a temporary password for you under Users → Reset password.
Parolayı sıfırla || Reset password
Parola sıfırlandı || Password reset
Sıfırlanacak kullanıcı adını girin || Enter the username to reset
Sıfırlanacak kullanıcı bulunamadı || User to reset was not found
Markasız || No brand
Kural yok || No rule
IFS yok / onaysız || Missing / unapproved IFS
Arama ve süzgeçlere uyan tüm stok satırlarını aktarır || Exports all stock rows matching the search and filters
Tüm süzgeçleri temizle || Clear all filters
4 · Alana ver || 4 · Issue to area
1 · Alana ver || 1 · Issue to area
2 · Kullanıldı || 2 · Consumed
3 · Kullanılmayanı geri getir || 3 · Return unused
Küçük depodan makine / ekipman alanına parça verin, kullanılanı düşün veya artanı geri getirin || Issue parts from the line-side store to the equipment area, record usage or return leftovers
Stok kodu, ürün adı, marka, üretici kodu veya parti ara… || Search stock code, product, brand, maker code or lot…
Satıra tıklayın: ürün sağdaki forma dolar. Kategori veya marka seçerek kolayca süzün. || Click a row to fill the form on the right. Filter easily by category or brand.
Satıra tıklayın: ürün ve ekipman alanı sağdaki forma dolar. || Click a row to fill the product and equipment area on the right.
ürün ekipman alanında bekliyor || items waiting in equipment area
Hızlı QR akışı || Fast QR flow
Yerleştirme ve çıkış || Putaway and issue
Depo transferi || Store transfer
Ana ve küçük depo || Main and line-side
Kritik uyarılar || Critical alerts
Akıllı stok takibi || Smart stock tracking
Rol yetkileri || Role permissions
Tam işlem geçmişi || Full audit trail
Kod öneki 2–6 harf/rakam (örn. KNV) veya noktalı kod (örn. 01.1.01) olmalı || Code prefix must be 2–6 letters/digits (e.g. KNV) or a dotted code (e.g. 01.1.01)
ör. RLM veya 01.1.01 (boşsa addan üretilir) || e.g. RLM or 01.1.01 (derived from name if empty)
01 · Güç Dağıtımı, Şalt ve Kablolama || 01 · Power Distribution, Switchgear & Cabling
02 · Otomasyon, Kontrol ve Sürücüler || 02 · Automation, Control & Drives
03 · Sensörler, Ölçüm ve Emniyet || 03 · Sensors, Measurement & Safety
04 · Mekanik, Rulman ve Bağlantı || 04 · Mechanics, Bearings & Fasteners
05 · Vakum, Pnömatik ve Akışkan || 05 · Vacuum, Pneumatics & Fluids
06 · Kayış, Konveyör ve Proses Bantları || 06 · Belts, Conveyors & Process Tapes
07 · Proses ve Optik Ekipmanlar || 07 · Process & Optical Equipment
08 · Sızdırmazlık, Yağlama, Filtre ve Sarf || 08 · Sealing, Lubrication, Filters & Consumables
Ad, önek veya özellik ara || Search name, prefix or property
Şablondan yalnız eksik alanları ekler || Adds only missing fields from the template
Üç adım || Three steps
1 · Alana ver: parça küçük depodan ekipman alanına verilir, henüz tüketilmez. 2 · Kullanıldı: parça kullanıldığında makine seçilip stoktan düşülür. 3 · Kullanılmayanı geri getir: alanda artan parça depoya geri alınır. || 1 · Give to area: move the part from the line-side store to the equipment area. 2 · Used: select the machine and record consumption. 3 · Bring back unused: return the remaining part to the store.
Kolay ürün bulma || Find products
Soldaki geniş listeden arama, çoktan seçmeli Kategori ve Marka filtreleriyle ürünü hızlıca bulup satıra tıklayın; sağdaki form otomatik dolar. || Search or use the multi-select Category and Brand filters. Select a product on the left to fill the form on the right.
İnternetten araştır || Search online
Tarayıcıda ara || Search in browser
Otomatik || Auto
Sütun sayısı || Columns
Fotoğraf boyutu || Photo size
Izgaraya göre || Fit to grid
Küçük fotoğraf || Small photo
Orta fotoğraf || Medium photo
Büyük fotoğraf || Large photo
Varsayılan tarayıcı açılamadı. || Could not open the default browser.
Stok düzelt || Correct stock
Daha fazla göster || Show more
Belgeyi oku… || Read document…
Mal kabul belgesi || Goods receipt document
İrsaliye, packing list veya fatura || Delivery note, packing list or invoice
PDF veya fotoğraf seç… || Choose a PDF or photo…
Belge sayfası || Document page
Belge önizlemesi || Document preview
Okunan metin || Extracted text
Eşleşen ürünler || Matching products
Yeni ürün oluştur… || Create product…
İlk eksik miktara git || Go to first missing quantity
{} eşleşen kalem için miktarı belgeden kontrol edip girin. || Check the document and enter quantities for {} matched items.
Miktar gerekli || Quantity required
Belgedeki ürün kodları çelişiyor || Product codes on the document point to different products
Ürün kodu birden fazla kayıtla eşleşiyor || Product code matches multiple catalog entries
Kısmi mal kabul || Partial receipt
Belgede {} kalem var. Seçili {} kalem kaydedilirse belge işlenmiş sayılır. || This document has {} items. Receiving the {} selected items marks the document as processed.
Seçili kalemleri kaydet || Receive selected items
Belgeye dön || Return to document
Satırı düzelt… || Edit row…
Belgeye satır ekle… || Add document row…
Belgedeki ürün adı || Product name on document
Model / stok kodu || Model / stock code
Belgedeki birim || Unit on document
Birim belirtilmemiş || Unit unspecified
Taslak satırını çıkar || Remove draft row
Taslağa uygula || Apply to draft
Önizlemedeki belgeye bakarak satırı düzenleyin. || Use the document preview to edit this row.
Belge satırındaki alanlardan biri çok uzun. || One of the document row fields is too long.
Ürün adı, model veya IFS kodundan en az birini girin. || Enter at least a product name, model, or IFS code.
IFS kodunu örnekteki biçimde girin. || Enter the IFS code in the example format.
Miktarı sayı olarak girin (en fazla üç ondalık basamak). || Enter a number with up to three decimal places.
Miktar 0'dan büyük ve en fazla 10.000.000 olmalı. || Quantity must be greater than zero and at most 10,000,000.
Seçilen birim için tam sayı miktar girin. || Enter a whole quantity for the selected unit.
Seçili ürün pasif veya bulunamadı. Ürünü yeniden eşleştirin. || The selected product is inactive or missing. Match the product again.
Belge birimi ile stok birimi farklı. Miktarı stok biriminde girin. || The document and stock units differ. Enter the quantity in the stock unit.
Stok listesi yenilenemedi. Son alınan miktarlar gösteriliyor. || Stock refresh failed. The most recently loaded quantities are shown.
Belge satırları || Document rows
Belge görünümü || Document view
Belge seç… || Choose document…
PDF, fotoğraf, Excel veya CSV || PDF, photo, Excel, or CSV
Diğer okuma seçenekleri || Other ways to read the document
Gemini’de aç || Open in Gemini
Gemini’yi açın, belgeyi yükleyip kopyalanan istemi gönderin. Yanıtı buraya yapıştırın. || Open Gemini, upload the document and send the copied prompt. Paste the reply here.
AI istemi || AI prompt
Gemini kullanım sınırına ulaşıldı. Belgeyi tarayıcıda okuyabilirsiniz. || The Gemini usage limit was reached. You can read the document in the browser.
Gemini API erişimi reddedildi. Belgeyi tarayıcıda okuyabilirsiniz. || Gemini API access was denied. You can read the document in the browser.
Gemini geçerli bir belge yanıtı göndermedi. || Gemini returned an invalid document response.
Belge / İrsaliye no || Document / delivery note number
Önceki || Previous
{} sn önce aynı ürün ve miktarla bir işlem kaydedildi. || An operation with the same product and quantity was recorded {} seconds ago.
Devam etmek için Kaydet'e tekrar basın. || Press Save again to continue.
Bu ürünün miktarını tam sayı olarak girin. || Enter a whole quantity for this product.
SKT tarihini girin veya SKT yok seçeneğini seçin. || Enter an expiry date or select No expiry.
Katalogda bulunmayan {} kalem var. Satırı seçip mevcut ürünle eşleştirin veya yeni ürün oluşturun. || {} items have no catalog match. Select a row to match an existing product or create a new one.
Katalogda bulunmayan {} kalem var. Mevcut ürünle eşleştirin veya yöneticinize bildirin. || {} items have no catalog match. Match an existing product or notify your administrator.
Mal Geldi formuna aktar || Fill the goods receipt form
Belge okunuyor… || Reading the document…
Belge açılamadı. || The document could not be opened.
Belge satırı forma aktarılamadı. || The document line could not be transferred to the form.
Belgede kayıtlı bir ürün kodu bulunamadı. || No registered product code was found in the document.
16 MB veya daha küçük bir belge seçin. || Choose a document of 16 MB or less.
En fazla 12 sayfalık bir belge seçin. || Choose a document with at most 12 pages.
Belge okuma meşgul. Biraz sonra yeniden deneyin. || The document reader is busy. Try again shortly.
PDF, JPG, PNG veya WebP dosyası seçin. || Choose a PDF, JPG, PNG or WebP file.
Fotoğrafın boyutu çok büyük. || The photo dimensions are too large.
Fotoğraf yazısı okunamadı. Belgeyi önizleyip ürünü ve miktarı elle seçebilirsiniz. || The photo text could not be read. Preview it and select the product and quantity manually.
Belge açılamadı. Dosyayı ve varsa PDF parolasını kontrol edin. || The document could not be opened. Check the file and any PDF password.
PDF sayfa boyutu geçersiz. || Invalid PDF page size.
Belge sayfasında çok fazla metin var. || The document page contains too much text.
Stok düzeltme || Stock correction
Düzeltmeyi kaydet || Save correction
Doğru miktar || Correct quantity
Mevcut miktar || Current quantity
Depo / raf seçin || Select a warehouse or shelf
Parti seçin || Select a lot
Yeni partinin mevcut miktarı sıfır olmalı. || A new lot must start at zero.
Miktar değişmedi. || The quantity did not change.
Kayıt doğrulanamadı. Pencereyi kapatıp yeniden açarak güncel stoğu kontrol edin. || The save could not be confirmed. Close and reopen the dialog to check current stock.
Gerekçe || Reason
Depo / raf || Warehouse / shelf
Yeni parti || New lot
Son kullanım tarihi gir || Enter expiry date
Stok düzeltmesi kaydedildi. || Stock correction saved.
Düzenlemek için kategori seçin || Select a category to edit
Sürüm bilgileri || Version information
Sürüm notları || Release notes
Min = kritik seviye, max = hedef seviye. Her iki değer 0 ise bu depoda stok hedefi izlenmez. || Min = critical level, max = target. If both values are zero, this warehouse has no tracked stock target.
Özellik şablonu seç… || Choose a property template…
Eksikleri ekle || Add missing fields
Seçili hareketin ürün kartını aç (çift tıklama da açar) || Open the selected movement's product card (double-click also opens it)
Hareket kayıtları || Movement records
Çift tıklayarak ürün kartını açabilirsiniz || Double-click a row to open the product card
giriş || in
kurallı || with rules
Kurallı || With rules
Kuralsız || Without rules
Stok kuralı listesi || Stock rules list
Hücreye çift tıklayarak veya sayı yazarak düzenleyin; ürün adına çift tıklayınca kart açılır || Double-click a cell or type a number to edit; double-click a product name to open its card
Stok kodu, ürün veya marka ara… || Search stock code, product or brand…
Kaydedilmemiş değişiklikleri iptal et || Discard unsaved changes
Ana stok || Main stock
Küçük stok || Line-side stock
Bu süzgeçlere uyan ürün yok. || No products match these filters.
Hesaplama parametreleri || Calculation parameters
Önerilen kurallar || Suggested rules
Açık rezervasyon || Open reservations
Geciken || Overdue
Stok yetersiz || Short on stock
bekleyen iş emri parçası || pending work-order items
açık rezervasyon yok || no open reservations
tarihi geçen || past due date
geciken yok || none overdue
depoda eksik || short in stock
stok yeterli || stock sufficient
İş emri, ürün, stok kodu veya makine ara… || Search work order, product, stock code or machine…
Seçili rezervasyonun ürün kartını aç || Open the selected reservation's product card
Bu aramaya uyan rezervasyon yok || No reservations match this search
ayrılmış || reserved
ayrılabilir || available to reserve
Adres listesi || Location list
Adres ara (ör. A1, V-4)… || Search location (e.g. A1, V-4)…
Bu süzgeçlere uyan adres yok. || No locations match these filters.
Stokta gör || View in stock
Seçili adresteki ürünleri Stok sayfasında göster || Show products at the selected location on the Stock page
dolu || occupied
boş || empty
adres || locations
Kullanıcı listesi || User list
Tüm durumlar || All statuses
+2 yıl || +2 years
+3 gün || +3 days
+7 gün || +7 days
Miktarı {} değiştir || Change quantity by {}
Seçili kaynak adresteki / partideki tüm miktarı doldur || Fill the full available quantity from the selected location or lot
Bugünden itibaren son kullanma tarihi ata || Set expiry date from today
Gerekli tarihi tek tıkla ayarla || Set required date in one click
Ayrılabilir tüm miktarı doldur || Fill the full available-to-reserve quantity
Seçili parçanın ürün kartını aç || Open the selected part's product card
Son ürünler: || Recent products:
parça || parts
geciken || overdue
Kategori adı veya kodu ara (ör. 02.2, rulman)… || Search category name or code (e.g. 02.2, bearing)…
Oluşacak stok kodu || Next stock code
Ürünü kaydet  (Ctrl+S) || Save product  (Ctrl+S)
Kaydeder, marka, kategori ve birimi koruyarak yeni ürün açar  (Ctrl+Shift+S) || Saves and opens a new product keeping brand, category and unit  (Ctrl+Shift+S)
Makineyi kaydet  (Ctrl+S) || Save machine  (Ctrl+S)
Açık ürün / makine formunu kaydet || Save open product / machine form
İşlemler / Alana ver formunu hızlı kaydet || Quickly save Operations / Issue to Area form
Parola değiştirildi || Password changed
Yönetici yanınızda değilse, sistem yöneticiniz Kullanıcılar → Parola sıfırla ekranından geçici parola oluşturabilir. || If an administrator is not nearby, your system administrator can generate a temporary password from Users → Reset password.
Seçili ürünü doğrudan düzenle || Edit the selected product directly
IFS eksik || Missing IFS
Pasife alınan || Deactivated
sipariş / transfer || order / transfer
kritik yok || none critical
onaylı IFS yok || no approved IFS
tümü onaylı || all approved
arşivde || in archive
sarf || consumables
{} sarf || {} consumables
Ekipmanı kaydet  (Ctrl+S) || Save equipment  (Ctrl+S)
Toplam ekipman || Total equipment
Kişilerde || Assigned
Arızalı / bakımda || Faulty / in service
zimmetli / kişilerde || assigned to staff
kimsede değil || unassigned
ilgilenilmeli || needs attention
tümü kullanımda || all in service
{} gecikti || {} overdue
{} yaklaşıyor || {} due soon
Görünen denetim kayıtlarını Excel olarak kaydet || Save visible audit records to Excel
Telefonda bu adresi açın veya QR'ı okutun; tarayıcıdan 'Ana ekrana ekle' ile uygulama gibi kurulabilir. || Open this address or scan the QR on a phone; use 'Add to Home Screen' in the browser to install as an app.
Bağlantıyı kopyala || Copy link
Birincil telefon / tarayıcı bağlantısını panoya kopyala || Copy the primary phone / browser link to the clipboard
Bağlantı kopyalandı || Link copied
Raftaki ürün, stok kodu veya parti ara… || Search product, stock code or lot on this shelf…
Seçili satırları taşı  (Ctrl+Enter) || Move selected rows  (Ctrl+Enter)
Kopya sayısını {} yap || Set copy count to {}
Seçili etiketleri yazdır  (Ctrl+P) || Print selected labels  (Ctrl+P)
Kategori veya kod ara… || Search category or code…
ör. 01.1.01 veya RLM || e.g. 01.1.01 or RLM
Kategoriyi kaydet  (Ctrl+S) || Save category  (Ctrl+S)
Akıllı / AI doldur || Smart / AI fill
Akıllı ürün iyileştirme || Smart product enrichment
Malzemeyi ve özellikleri sor || Ask about the part and its specifications
Özellik veya konu || Specification or topic
Teknik özellik rehberi || Specification guide
Teknik belge ara || Find technical documentation
Araştırma yanıtı || Research answer
Parçayı tanı || Identify the part
Sorunuz || Your question
Örn. Gövde malzemesini nasıl doğrularım? Bu değer çalışma sıcaklığına göre değişir mi? || For example, how can I verify the housing material? Does this value depend on operating temperature?
Soruyu kopyala || Copy question
Tarayıcıda sor || Ask in browser
Marka ve üretici kodu girilmiş. Üretici belgesinde son ekleri de karşılaştırın. || Brand and part number have been entered. Compare any suffixes with the manufacturer's documentation.
Kesin ürün bilgisi için etiketten marka ve son ekleriyle birlikte üretici kodunu okuyun. || For exact product details, read the brand and complete part number, including suffixes, from the label.
Karttaki değer || Value on the product record
Ne anlama gelir? || What does it mean?
Neye göre değişir? || What affects it?
Nereden doğrulanır? || Where can I verify it?
Uygun değer nasıl seçilir? || How do I choose the right value?
Hazır soru panoya kopyalandı. || The prepared question was copied to the clipboard.
Üretici bilgileri araştırılıyor… || Looking up manufacturer information…
Araştırma yanıtı · Üretici kodu ve kaynak eşleşmesini kontrol edin. || Research answer · Check that the source matches the full part number.
Kaynak bağlantısı yok. Yanıtı kesin ürün bilgisi olarak kullanmayın. || No source link. Verify the answer before using it as a product specification.
Parçanın gövde, kaplama veya temas yüzeyinde kullanılan malzemeyi belirtir. Bunlar ayrı değerler olabilir. || Identifies the housing, coating or contact-surface material. Each can be specified separately.
Sıcaklık, kimyasal temas, nem, yük ve aşınma koşulları seçimi etkiler. Aynı model ailesinde farklı malzeme seçenekleri olabilir. || Temperature, chemical exposure, humidity, load and wear affect material selection. One model family can have several material variants.
Üretici kataloğundaki malzeme tablosunu tam ürün koduyla karşılaştırın. Gerekiyorsa malzeme belgesini isteyin. Renk ve fotoğraf malzeme sınıfını kanıtlamaz. || Find the full part number in the manufacturer's materials table. Request the material certificate if needed. Colour and photos cannot establish the material grade.
Parçanın montajı veya bağlantısı için kullanılan fiziksel ölçüdür. || A physical dimension used for fitting or connecting the part.
Ölçüler model, gövde boyutu veya montaj tipine göre değişir. Nominal ölçü, tolerans ve ölçüm noktası ayrı bilgilerdir. || Dimensions depend on the model, body size or mounting style. Nominal size, tolerance and measuring point are separate details.
Ölçülü teknik çizimde ilgili sembolü ve birimi bulun. Çizim bulunamazsa ölçümün nereden alındığını not edin ve toleransı katalogdan doğrulayın. || Find the symbol and unit on the dimensioned drawing. If the drawing is unavailable, record where you measured and verify the tolerance in the catalog.
Parçanın besleme veya çalışma değerini tanımlar. Nominal değer ve izin verilen aralık farklı olabilir. || Describes the supply or operating rating. The nominal value can differ from the permitted range.
Besleme türü (AC/DC), çalışma yükü, sıcaklık ve ürün varyantı önemlidir. Giriş, çıkış ve bobin değerleri ayrı değerlendirilir. || Supply type (AC/DC), load, temperature and product variant matter. Check input, output and coil ratings separately.
Etiketteki besleme bilgisi ile üretici katalog tablosunu eşleştirin. Ölçü birimini ve değerle birlikte verilen çalışma koşulunu kaydedin. || Match the label's supply details to the manufacturer's table. Record the unit and any operating condition attached to the value.
Rulmanın kapak, conta veya iç boşluk seçeneğini belirtir. Modelin son eki bu bilgiyi taşıyabilir. || Indicates the bearing shield, seal or internal clearance option. The model suffix may encode it.
Dönüş hızı, çalışma sıcaklığı, yük, geçme toleransı ve tozlu ya da ıslak ortam seçimi etkiler. || Speed, temperature, load, fit tolerance and exposure to dust or moisture affect the choice.
Üreticinin tam model için kod açıklamasını kontrol edin. Bir markanın son ekini başka markaya uygulamayın. || Check the manufacturer's designation guide for the exact model. Interpret suffixes using that manufacturer's guide.
Mahfazanın katı cisim ve su girişine karşı belirtilen koruma derecesidir. || Indicates the enclosure's specified protection against solid objects and water ingress.
Montaj şekli, konnektörün bağlı olması ve üreticinin belirttiği test koşulları sonucu etkileyebilir. || Mounting, connector fit and the manufacturer's test conditions can affect the rating.
Üretici veri sayfasında IP kodunu ve hangi montaj koşulunda geçerli olduğunu bulun. || Find the IP code and its mounting conditions in the manufacturer datasheet.
Parçanın hangi hedefi algıladığını veya sisteme nasıl bağlandığını gösterir. || Describes what the part detects or how it connects to the system.
Hedefin malzemesi, montaj şekli, besleme ve kontrol girişinin türü uygun varyantı belirler. || Target material, mounting, supply and controller input determine the suitable variant.
Tam modelin algılama, çıkış ve bağlantı şemasını kontrol edin. Benzer görünümlü parçaların pin dizilimi veya çıkışı farklı olabilir. || Check sensing, output and wiring for the exact model. Similar-looking parts may have different pinouts or outputs.
Akışkan devresindeki çalışma sınırını veya mekanik bağlantı ölçüsünü belirtir. || Indicates the fluid circuit operating limit or mechanical connection size.
Akışkan, sıcaklık, karşı port standardı ve ürün varyantı uyumluluğu belirler. || Compatibility depends on the fluid, temperature, mating port standard and variant.
Üreticinin çalışma aralığı ve port çizimine bakın. Bağlantının çapını ölçmek tek başına diş standardını doğrulamaz. || Consult the manufacturer's operating limits and port drawing. Diameter alone cannot establish the thread standard.
Bu alan, aynı parçanın varyantlarını ayırt etmek için kullanılır. || This field helps distinguish part variants.
Değer tam modele ve üreticinin belirttiği koşullara bağlıdır. Uygun değer makinenin orijinal parça şartıyla karşılaştırılır. || The value depends on the exact model and manufacturer conditions. Compare it with the machine's original part specification.
Tam üretici kodunu etiket veya ambalajdan okuyun. Katalogda alan adını, birimini ve hangi koşulda verildiğini bulun. || Read the full part number from the label or packaging. Find the field name, unit and applicable conditions in the catalog.
Parçanın ne işe yaradığını anlamak için ürün adını, markayı ve son ekleriyle birlikte üretici kodunu kontrol edin. || Use the product name, brand and full part number including suffixes to identify what the part does.
Aynı ailedeki parçalar görünüşte benzer olsa da ölçü, malzeme, elektrik bağlantısı veya çalışma sınırı değişebilir. || Parts in the same family can look similar while dimensions, material, connections or operating limits differ.
Önce parça etiketine ve makine parça listesine bakın. Ardından tam kodu üretici kataloğunda arayın. || Start with the part label and machine parts list. Then look up the full code in the manufacturer's catalog.
Makine parça listesinde aynı üretici kodunu arayın. Muadil seçerken montaj, işlev ve çalışma sınırlarını birlikte karşılaştırın. || Look for the same manufacturer part number in the machine parts list. For replacements, compare fit, function and operating limits together.
Aynı temas yüzeyini ve ortamla uyumluluğu doğrulayın. Kullanılan akışkan, sıcaklık aralığı ve yük bilinmeden bir malzeme sınıfı seçmeyin. || Check the contact surface and compatibility with the environment. Establish the fluid, temperature range and load before choosing a material grade.
Karşı parçanın ölçüsünü ve çizimdeki toleransı doğrulayın. Eski parçadaki aşınmayı nominal ölçü olarak kaydetmeyin. || Verify the mating dimension and drawing tolerance. Treat wear on an old part separately from its nominal size.
Makinenin besleme ve yük şartıyla üreticinin izin verdiği aralığı karşılaştırın. Gerekli AC/DC türünü ve bağlantıyı birlikte doğrulayın. || Compare the machine's supply and load with the manufacturer's allowed range. Verify the required AC/DC type and connection together.
Orijinal parçanın ölçülerini, kapak veya conta kodunu ve iç boşluğunu birlikte karşılaştırın. || Compare the original dimensions, shield or seal designation, and internal clearance together.
Makinenin bulunduğu ortamın koruma şartını ve ürünün o montaj biçimindeki derecesini karşılaştırın. || Compare the machine environment's protection requirement with the product rating for that mounting configuration.
Hedefi, montajı ve kontrol girişini belirleyin. Çıkış tipini ve pin şemasını makine çizimiyle eşleştirin. || Identify the target, mounting and controller input. Match output type and pinout to the machine drawing.
Akışkanı, çalışma sıcaklığını, en yüksek beklenen basıncı ve karşı portun diş standardını belirleyin. || Establish the fluid, operating temperature, maximum expected pressure and mating port thread standard.
Yerel analiz || Local analysis
Yerel analizle devam et || Continue with local analysis
Google’da araştır || Research on Google
Geçersiz devam listesi || Invalid list of products to resume
Yerel analizi çalıştır || Run local analysis
Yanıt yapıştır || Paste a response
Hazır sorgu || Prepared prompt
Yerel çıkarım || Local inference
Yapıştırılan metin || Pasted text
Ürün adı ve kodundan çıkarılan değerleri teknik etiketle karşılaştırın. || Check values inferred from the product name and code against the product label.
Ürün adı, marka ve model Google’a gönderilir. || The product name, brand and model are sent to Google.
Tarayıcıdan yanıt yapıştırabilirsiniz. Doğrudan arama için Ayarlar’dan API anahtarı ekleyin. || Paste a response from the browser. For direct search, add an API key in Settings.
Teknik özellikleri aktarmak için önerilen kategoriyi de seçin. || Select the suggested category to apply its technical fields.
Yeni özellikleri kaydetmek için kategoriye eklemeyi onaylayın. || Approve adding new fields to the category before saving them.
Son istek tamamlanınca tarama duracak. || Scanning will stop after the current request finishes.
Uygulanacak değişiklik bulunamadı. || There are no changes to apply.
Ürün adından / kodundan otomatik teknik özellik çıkar, Google AI'a sor veya yanıt yapıştır || Extract specs from product name/code automatically, ask Google AI, or paste a reply
AI ile iyileştir || Enrich with AI
Eksik marka, kategori, açıklama ve teknik özellikleri toplu analiz edip onaylı uygulayın || Analyze missing brand, category, description, and specs in bulk and apply with approval
Önerilen bilgiler forma uygulandı — kontrol edip Kaydet'e basın || Suggested details applied to the form — review and click Save
API anahtarını kaldır || Remove API key
Ücretsiz anahtar al || Get free key
Bağlantıyı test et || Test connection
Kayıtlı (değiştirmek için yeni anahtarı yazın) || Saved (enter a new key to replace it)
Yapay zeka ayarları kaydedildi || AI settings saved
Ürün iyileştirdi || Enriched product
Akıllı ürün bilgisi ve özellik bulucu || Smart product info & spec finder
Ürün kodundan otomatik teknik özellik çıkarın, Google AI'a sorun veya yanıt yapıştırıp onaylayarak uygulayın || Extract specs automatically from part code, ask Google AI, or paste a reply and approve
Hızlı yerel analiz (API'siz) || Quick local analysis (no API)
Tarayıcıda Google AI'a sor || Ask Google AI in browser
Google AI / Datasheet yanıtını yapıştır ve ayrıştır (API anahtarsız) || Paste & parse Google AI / datasheet reply (no API)
Hazır sorguyu kopyala || Copy ready prompt
Yanıtı ayrıştır || Parse reply
Önerilen bilgiler (uygulanacakları seçin) || Suggested details (select what to apply)
Önerilen yeni teknik özellikleri kategori tanımına da ekle || Also add suggested new technical properties to the category definition
Seçilenleri forma uygula || Apply selected to form
Ürünleri toplu iyileştir || Batch enrich products
Eksik marka, kategori, açıklama ve teknik özellikleri tespit eder; onayladığınız satırları güvenle günceller || Detects missing brand, category, description, and technical specs; safely updates approved rows
Teknik özelliği eksik ürünler || Products missing technical specs
Herhangi bir eksiği olanlar || Products with any missing detail
Kategorisi eksik ürünler || Products missing category
Markası eksik ürünler || Products missing brand
Açıklaması eksik ürünler || Products missing description
Hızlı yerel analiz (API'siz, anında) || Quick local analysis (no API, instant)
Analiz et || Analyze
Kapsamı seçip 'Analiz et'e basın. Hiçbir ürün siz onaylamadan değiştirilmez. || Pick a scope and click 'Analyze'. No product is changed without your approval.
Önerilen iyileştirmeler || Suggested improvements
Eklenecek / güncellenecek bilgiler || Details to add / update
Yeni kategori özelliği || New category field
Önerilen yeni teknik özellikleri ilgili kategorilere de ekle || Also add suggested new fields to their categories
Hazır sorgu kopyalandı || Prompt copied
Seçilen ürünlerde ek iyileştirme önerisi bulunamadı. || No additional enrichment suggestions found for the selected products.
Kaynaklar || Sources
Google AI Arama || Google AI Search
Google AI ile araştır || Research with Google AI
Google AI Arama ile ürün araştır || Research a part in Google AI Search
Google AI Arama’yı aç || Open Google AI Search
ChatGPT’yi aç || Open ChatGPT
Ürün araştır || Research a product
Ürünleri araştır || Research products
Araştırma yanıtını buraya yapıştırın. || Paste the research response here.
Hazır sorguyu Google AI Arama veya ChatGPT’de çalıştırın. Yanıtı yapıştırıp aktarılacak alanları seçin. || Run the prepared query in Google AI Search or ChatGPT. Paste the response and choose fields to import.
Google AI Arama’nın yanıtını buraya yapıştırın. || Paste the answer from Google AI Search here.
Hazır sorguyu Google AI Arama’da çalıştırın. Yanıtı buraya yapıştırıp aktarılacak alanları seçin. || Run the prepared query in Google AI Search. Paste the answer and choose fields to import.
Hazır araştırma sorgusu || Prepared research query
Sorguyu kopyala || Copy query
Seçili sorguyu Ctrl+C ile kopyalayın. || Press Ctrl+C to copy the selected query.
Yanıtta aktarılabilecek yeni bilgi bulunamadı. || The answer did not contain any new information to import.
Yanıttaki kaynaklar || Sources listed in the answer
Google AI Arama ile ürünleri incele || Review products with Google AI Search
Bir ürün seçin, araştırın ve gelen yanıttan aktarılacak alanları onaylayın. || Select a product, research it and review which fields to import from the answer.
Ürünleri listele || List products
Seçili ürünü araştır || Research the selected product
Onaylananları kaydet || Save reviewed products
Onaylanan ürünler || Reviewed products
Araştırma bekliyor || Awaiting research
Ürün onayını kaldır || Clear product approval
Teknik özellikleri aktarmak için bir kategori seçin. || Select a category to import technical specifications.
Hazır ürün sorgusunu tarayıcıda açın ve yanıtı inceleyin. || Open the prepared product query in your browser and review the answer.
Eksik bilgisi olan ürünler için araştırma sırasını açın. || Open the research queue for products with missing details.
Fatura / Paket listesi yükle… || Import invoice / packing list…
Excel (.xlsx), CSV, PDF veya fotoğraf fatura/paket listesinden malzemeleri tek seferde mal kabul yapın || Receive materials in bulk from an Excel (.xlsx), CSV, PDF, or photo invoice/packing list
Fatura / Paket Listesi ile Mal Kabul || Goods Receipt from Invoice / Packing List
Belge seç (Excel / PDF / Fotoğraf)… || Choose document (Excel / PDF / Photo)…
AI ile oku (Gemini) || Read with AI (Gemini)
Tablo / yanıt yapıştır || Paste table / reply
Belge / İrsaliye no (isteğe bağlı) || Document / Delivery note no (optional)
Tümünü seç || Select all
Hiçbiri || None
Seçilenleri toplu mal kabul yap || Bulk receive selected items
Tek satırı forma aktar || Transfer single row to form
Ürün eşleştir… || Match product…
Yeni ürün aç… || Create new product…
Belgedeki malzeme satırları || Document line items
Eşleşti || Matched
Eşleşmedi || Unmatched
Manuel || Manual
Excel (.xlsx), CSV, PDF veya fotoğraf seçin. || Select an Excel (.xlsx), CSV, PDF, or photo file.
Excel (.xlsx), CSV, PDF veya fotoğraf yükleyin — eşleşen satırları kontrol edip tek tıkla toplu mal kabul yapın. || Upload an Excel (.xlsx), CSV, PDF, or photo — review matched lines and bulk receive in one click.
Excel (.xlsx), CSV, PDF veya fatura/paket listesi fotoğrafı yükleyin. || Upload an Excel (.xlsx), CSV, PDF, or invoice/packing-list photo.
Belgede kayıtlı bir ürün kodu bulunamadı. Fotoğraf ise 'AI ile oku (Gemini)' deneyin. || No registered product code found in the document. If it's a photo, try 'Read with AI (Gemini)'.
Google AI (Gemini) belgeyi okuyor… || Google AI (Gemini) is reading the document…
Tablo çözümleniyor… || Parsing table…
Toplu mal kabul kaydediliyor… || Saving bulk goods receipt…
AI istemini kopyala || Copy AI prompt
Yapay zeka istemi panoya kopyalandı. || AI prompt copied to clipboard.
Panoya kopyalanamadı. || Could not copy to clipboard.
Tabloyu çözümle || Parse table
Excel / PDF tablosunu veya Gemini JSON yanıtını buraya yapıştırın… || Paste an Excel / PDF table or Gemini JSON response here…
API anahtarı olmadan: belge fotoğrafını Gemini'ye yükleyip istemi gönderin veya Excel satırlarını doğrudan yapıştırın. || Without an API key: upload the document photo to Gemini with the prompt, or paste Excel rows directly.
Katalogda bulunamadı — ürün seçerek eşleştirin. || Not found in catalog — select a product to match.
Forma aktar || Send to form
Mal kabul için seç || Select for goods receipt
Excel, CSV, PDF veya fotoğraf yükleyip kalemleri doğrudan mal kabul yapın || Upload an Excel, CSV, PDF, or photo to receive items directly
eşleşti || matched
eşleşmedi || unmatched
seçili || selected
Geçerli bir miktar girin. || Enter a valid quantity.
Bu belge daha önce mal kabul edilmiş. || This document has already been received.
"""
