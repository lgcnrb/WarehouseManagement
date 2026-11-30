# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""English dictionary — core and service messages. Format: 'Turkish || English' (one entry per line).
Lines containing {} are templates: the value in place of {} is carried over as is (or translated); use {0} {1}…
if the order changes. UI texts: i18n_en_ui.py. To find missing entries: python tools/i18n_extract.py"""

DATA = r"""
Beklenmeyen bir hata oluştu, işlem tamamlanmadı. || An unexpected error occurred; the operation was not completed.
Ayrıntılar: {} || Details: {}
Sürerse Ayarlar → Destek → 'Destek paketi oluştur' ile paketi gönderin. || If it persists, send the pack from Settings → Support → 'Create support pack'.
Yedekler: {} || Backups: {}
Sorun sürerse son sağlam yedeğe dönün. || If the problem persists, restore the last good backup.
Veri koruması işlemi durdurdu, hiçbir şey kaydedilmedi: || Data protection stopped the operation; nothing was saved:
Veritabanı şu an başka bir bilgisayardaki işlem nedeniyle meşgul. || The database is busy with an operation on another computer.
İşleminiz kaydedilmedi; birkaç saniye sonra tekrar deneyin. || Your operation was not saved; try again in a few seconds.
Veritabanı kontrolünde sorun bulundu: || The database check found problems:
Depo Yönetimi || Warehouse Management
Yönetici || Administrator
Mühendis || Engineer
Operatör || Operator
İzleyici || Viewer
Her şey: kullanıcılar, ayarlar, yedekleme ve mühendisin tüm yetkileri. || Everything: users, settings, backup and all engineer permissions.
Katalog, makineler, kurallar, sipariş ve rezervasyon, açık sayım ve sayım farkı onayı, raporlar, denetim kaydı, her işlemin iptali ve tüm depo işlemleri. || Catalog, machines, rules, orders and reservations, open counts and count approval, reports, audit log, cancelling any operation and all warehouse operations.
Stok ekle, adresleme, çıkış, transfer, alan işlemleri, kör sayım, etiket basma; yalnız kendi bugünkü işlemlerini iptal eder. Büyük sayım farkları mühendis onayına gider. || Add stock, putaway, issue, transfer, area operations, blind count, label printing; can only cancel their own operations from today. Large count differences go to an engineer for approval.
Yalnızca görüntüler: stok, ürünler, hareketler, raporlar. İşlem yapamaz. || View only: stock, products, movements, reports. Cannot perform operations.
Depo işlemleri (stok ekle, adresleme, çıkış, transfer, iade) || Warehouse operations (add stock, putaway, issue, transfer, return)
Sayım girişi (kör sayım) || Count entry (blind count)
Etiket basma || Label printing
Açık sayım ve stok düzeltme || Open count and stock adjustment
Sayım farkı onayı || Count difference approval
Herkesin işlemini iptal etme || Cancel anyone's operation
Ürün, kategori, adres ve makine yönetimi || Product, category, location and machine management
Kritik stok kuralları || Critical stock rules
Sipariş, rezervasyon, sayım planı || Orders, reservations, count plan
Denetim kaydı || Audit log
Kullanıcı yönetimi || User management
Ayarlar ve yedekleme || Settings and backup
Mal kabul || Goods receipt
Adres değişimi || Location change
Kullanım (çıkış) || Usage (issue)
Transfer ana → küçük || Transfer main → line-side
Transfer teslim (eski) || Transfer delivery (legacy)
Transfer küçük → ana || Transfer line-side → main
İade teslim (eski) || Return delivery (legacy)
Kullanımdan dönüş || Return from use
Sayım düzeltme || Count adjustment
Geri alma || Reversal
Alana verildi || Issued to area
Alandan iade || Returned from area
Parti ataması || Lot assignment
Parti bölme || Lot split
Yolda ayrıştırma || Transit split
Raf || Shelf
Giriş alanı || Receiving area
Yolda || In transit
Karantina || Quarantine
Ekipman alanı || Equipment area
adet || pcs
metre || m
rulo || roll
kutu || box
takım || set
litre || L
gram || g
paket || pack
çift || pair
Ana depo || Main warehouse
Küçük depo || Line-side store
Yolda (transit) || In transit
Bu veritabanı daha yeni bir uygulama sürümüyle güncellenmiş (şema {}, bu sürüm {}). Uygulamayı güncelleyin. || This database was updated by a newer app version (schema {}, this version {}). Update the app.
Yedekleme yalnızca dosya tabanlı SQLite için destekleniyor || Backup is only supported for file-based SQLite
Dosya bulunamadı || File not found
Geri yükleme yalnızca dosya tabanlı SQLite için destekleniyor || Restore is only supported for file-based SQLite
Seçilen dosya zaten kullanılan veritabanı || The selected file is the database already in use
Yedek kopyası klasörüne ulaşılamıyor: {} || Backup copy folder not reachable: {}
{} kayıtta kopuk bağlantı (yabancı anahtar) || {} records with broken links (foreign key)
Şema modelle uyumsuz, eksik: || Schema does not match the model, missing:
Bu bir SQLite veritabanı dosyası değil || This is not an SQLite database file
Dosya okunamadı: {} || Could not read file: {}
İç içe veritabanı işlemi: açık bir işlem sürerken aynı yerde ikincisi açıldı (kilitlenirdi). Dış işlem bitince çalıştırılmalı. || Nested database transaction: a second one was opened while one was in progress (it would deadlock). Run it after the outer transaction finishes.
{} (tablo) || {} (table)
Veritabanı dosyasında bozulma: || Database file corruption:
Veritabanı korumaları eksik: || Database guards missing:
Yedek dosyası bozuk (bütünlük kontrolü geçmedi) || Backup file is corrupt (integrity check failed)
Bu dosya depo uygulamasının veritabanı değil || This file is not a warehouse app database
Yedek daha yeni bir uygulama sürümüne ait (şema {}); önce uygulamayı güncelleyin || The backup belongs to a newer app version (schema {}); update the app first
WMS: Hareket defteri değiştirilemez; yanlış kayıt iptal (ters kayıt) ile düzeltilir || WMS: The movement ledger cannot be changed; a wrong entry is corrected by cancelling (counter-entry)
WMS: Hareket defterinden kayıt silinemez || WMS: Entries cannot be deleted from the movement ledger
WMS: Hareket miktarı 0'dan büyük olmalı || WMS: Movement quantity must be greater than 0
WMS: Hareketin kaynağı veya hedefi olmalı || WMS: A movement must have a source or a target
WMS: Stok eksiye düşemez || WMS: Stock cannot go negative
WMS: Bilinmeyen hareket türü || WMS: Unknown movement type
WMS: Hareketin yönü türüyle uyuşmuyor (giriş / çıkış / taşıma) || WMS: Movement direction does not match its type (in / out / move)
WMS: Bu hareket bu adres türünde yapılamaz (alan / yol kuralları) || WMS: This movement is not allowed for this location type (area / transit rules)
WMS: Ürün bu rafa tanımlı değil (tanımlı adres kuralı) || WMS: The product is not assigned to this shelf (assigned location rule)
WMS: Aynı parti aynı anda iki adreste olamaz || WMS: The same lot cannot be in two locations at once
WMS: Denetim kaydı değiştirilemez || WMS: The audit log cannot be changed
WMS: Denetim kaydı silinemez || WMS: The audit log cannot be deleted
Hareket defteri değiştirilemez; yanlış kayıt iptal (ters kayıt) ile düzeltilir || The movement ledger cannot be changed; a wrong entry is corrected by cancelling (counter-entry)
Hareket defterinden kayıt silinemez || Entries cannot be deleted from the movement ledger
Hareket miktarı 0'dan büyük olmalı || Movement quantity must be greater than 0
Hareketin kaynağı veya hedefi olmalı || A movement must have a source or a target
Stok eksiye düşemez || Stock cannot go negative
Bilinmeyen hareket türü || Unknown movement type
Hareketin yönü türüyle uyuşmuyor (giriş / çıkış / taşıma) || Movement direction does not match its type (in / out / move)
Bu hareket bu adres türünde yapılamaz (alan / yol kuralları) || This movement is not allowed for this location type (area / transit rules)
Ürün bu rafa tanımlı değil (tanımlı adres kuralı) || The product is not assigned to this shelf (assigned location rule)
Aynı parti aynı anda iki adreste olamaz || The same lot cannot be in two locations at once
Denetim kaydı değiştirilemez || The audit log cannot be changed
Denetim kaydı silinemez || The audit log cannot be deleted
Programın amacı || Purpose of the program
Bakım deposundaki her parçanın nerede ve ne kadar olduğunu hatasız takip etmek. Her hareket silinemez bir deftere yazılır; stok bu defterden hesaplanır. Yanlış işlem silinmez, 'Geri al' ile ters kayıt yazılır. || To track exactly where and how much of every part is in the maintenance store. Every movement is written to a permanent ledger and stock is calculated from it. A wrong operation is not deleted; 'Undo' writes a counter-entry.
Temel akış || Basic flow
1) Stok ekle: gelen malı giriş alanına alın (parti kodu yok). 2) Adresleme: giriş alanından ürünün tanımlı rafına koyun — parti kodu burada verilir, etiketini basıp kutuya yapıştırın. 3) Kullanım: parti etiketini okutun, makineyi ve teslim alanı seçin. 4) Sayım: rafları düzenli sayın. || 1) Add stock: take incoming goods into the receiving area (no lot code). 2) Putaway: move from receiving to the product's assigned shelf — the lot code is given here; print its label and stick it on the box. 3) Usage: scan the lot label, choose the machine and the recipient. 4) Counting: count shelves regularly.
Parti kodu || Lot code
Her kutunun benzersiz kodu (ör. 26110809300001). Okutunca ürün, raf ve miktar kendiliğinden dolar. Kutunun bir kısmı alınırsa alt parti (+01, +02…) oluşur ve yeni etiket basılır. || Each box's unique code (e.g. 26110809300001). Scanning it fills in product, shelf and quantity. If part of a box is taken, a sub-lot (+01, +02…) is created and a new label is printed.
Tanımlı adres || Assigned location
Bir ürün yalnız tanımlı raflarına konabilir. İlk adresleme rafı tanımlar; değiştirmek için Ürünler → ürün kartı → Tanımlı adresler. || A product can only be placed on its assigned shelves. The first putaway assigns the shelf; to change it use Products → product card → Assigned locations.
Gösterge paneli || Dashboard
Stok durumu || Stock status
İşlemler || Operations
Adres transferi || Address transfer
Sayım || Counting
Saha terminali || Field terminal
Siparişler || Orders
Rezervasyonlar || Reservations
Etiketler || Labels
Hareketler || Movements
Raporlar || Reports
Ürünler || Products
Stok kuralları || Stock rules
Kullanıcılar || Users
Ayarlar || Settings
Başlarken || Getting started
Yapılacaklar || To do
Bekleyen işler: adreslenmeyi bekleyen giriş, kritik stok, onay bekleyen sayım farkları, sayılacak raflar, son kullanması yaklaşanlar. Tıklayınca ilgili ekran açılır. || Pending work: receipts awaiting putaway, critical stock, count differences awaiting approval, shelves due for counting, items nearing expiry. Click to open the related screen.
Ne görürüm || What do I see
Ürün × adres × parti bazında güncel stok. Arama kutusuna Stok kodu, ad veya parti yazın. || Current stock by product × location × lot. Type a stock code, name or lot in the search box.
Stok ekle || Add stock
Gelen malı giriş alanına alır. Sipariş seçilirse gelen miktar siparişe bağlanır. Tanınmayan barkod okutulursa seçili ürüne bağlayabilir veya yeni ürün tanımlayabilirsiniz. || Takes incoming goods into the receiving area. If an order is selected the received quantity is linked to it. If an unknown barcode is scanned you can link it to the selected product or define a new product.
Adresleme || Putaway
Giriş alanındaki stoğu ürünün tanımlı rafına yerleştirir; parti kodu verilir, etiket basılır. || Places stock from the receiving area on the product's assigned shelf; a lot code is given and a label printed.
Kullanım || Usage
Makine ve teslim alan zorunludur. Başka iş emrine ayrılmış parçaya dokunursanız uyarı çıkar; aynı iş emrine çıkış rezervasyonu kendiliğinden kapatır. || Machine and recipient are mandatory. Touching a part reserved for another work order gives a warning; issuing to the same work order closes the reservation automatically.
Sayım düzeltme (tek ürün) || Count adjustment (single product)
Küçük fark hemen işlenir; büyük fark onaya gider (iki kişi kuralı). || A small difference is applied immediately; a large one goes for approval (two-person rule).
Geri al || Undo
Kayıttan sonra çıkan bildirimdeki 'Geri al' ters kayıt yazar; sonradan hareket görmüş stok geri alınamaz. || 'Undo' in the notification after saving writes a counter-entry; stock that has moved since cannot be undone.
Kaynak adresi seçin / okutun, taşınacak satırları işaretleyin, hedef rafı seçin. Hedef listesinde yalnız seçili ürünlerin konabileceği raflar vardır; kaynak adres listede yoktur. || Select / scan the source location, tick the rows to move, choose the target shelf. The target list only has shelves where the selected products can go; the source is not listed.
Kör sayım || Blind count
Sayan kişi sistem miktarını görmez. Her satır '— sayılmadı' ile başlar; rafta olmayanı 0 yazın. Bütün satırlar sayılmadan gönderilemez. Operatörler her zaman kör sayar. || The counter does not see the system quantity. Every row starts as '— not counted'; enter 0 for what is not on the shelf. It cannot be submitted until all rows are counted. Operators always count blind.
Farklar || Differences
Küçük farklar hemen 'Sayım düzeltme' olarak işlenir. Eşiği aşan fark ve tamamen kaybolan parti onaya gider; onaylanana kadar stok değişmez. || Small differences are applied immediately as 'Count adjustment'. Differences above the threshold and entirely missing lots go for approval; stock does not change until approved.
Onay (iki kişi kuralı) || Approval (two-person rule)
Onay bekleyenler sekmesinden mühendis / yönetici onaylar veya reddeder. Sayan kişi kendi sayımını onaylayamaz. Sayımdan sonra stok değiştiyse fark uygulanmaz: rafı yeniden sayın. || An engineer / administrator approves or rejects on the Pending approval tab. The counter cannot approve their own count. If stock changed after the count, the difference is not applied: recount the shelf.
Sayım planı || Count plan
Raflar kullanım sıklığına göre A (sık) / B / C (seyrek) sınıfındadır; süresi gelenler üstte. Aralıklar Ayarlar → Stok ve denetim'den değişir. || Shelves are classed A (frequent) / B / C (rare) by usage; those due are on top. Intervals are changed in Settings → Stock and audit.
Modlar || Modes
Tüketime ver · Adresle · Taşı · Sorgula (adres veya parti okut: ne nerede) · Say (raf adresini okut, partileri okutup say, SAYIMI GÖNDER). || Issue · Put away · Move · Query (scan location or lot: what is where) · Count (scan the shelf, scan and count lots, SUBMIT COUNT).
'Yeni sipariş' → 'Eksikleri ekle' ile kritik parçalar gelir. Mal gelince 'Mal geldi → Stok ekle'. || 'New order' → 'Add shortages' brings in critical parts. When goods arrive: 'Goods arrived → Add stock'.
Ne işe yarar || What it is for
Planlı bakım için parçayı şimdiden ayırır. Stok yerinden oynamaz; ayrılan miktar başka işe verilirken uyarı çıkar. Aynı iş emrine çıkış yapılınca rezervasyon kendiliğinden kapanır. || Sets a part aside now for planned maintenance. Stock does not move; issuing the reserved quantity to another job gives a warning. Issuing to the same work order closes the reservation automatically.
Stoktaki partilerin, adreslerin ve ürünlerin etiketini basın; Son baskılar'dan tekrar basılır. || Print labels for lots in stock, locations and products; reprint from Recent prints.
Bütün stok hareketleri. Yanlış kaydı seçip 'Geri al' — kayıt silinmez, ters kayıt yazılır. || All stock movements. Select a wrong entry and 'Undo' — nothing is deleted, a counter-entry is written.
Rapor seçin, dönemi ayarlayın; Excel veya PDF alın. Son kullanma raporu raf ömrü tanımlı parçaları gösterir. Ayarlar → Bildirim'den haftalık Excel raporu e-postayla gelebilir. || Choose a report, set the period; export Excel or PDF. The expiry report shows parts with a shelf life. A weekly Excel report can be emailed (Settings → Notifications).
Kullanıcı, ayar, ürün tanımı değişiklikleri ve sayım onayları. Kayıtlar silinemez. || User, setting and product definition changes, and count approvals. Entries cannot be deleted.
Ürün kartı || Product card
Marka, üretici kodu, kategori, teknik özellikler, kritik stok kuralları, tanımlı adresler, tedarikçi barkodları, raf ömrü (ay), muadil parçalar ve fotoğraf. || Brand, manufacturer code, category, technical specs, critical stock rules, assigned locations, supplier barcodes, shelf life (months), equivalent parts and photo.
Min / max || Min / max
Min = kritik seviye, max = hedef. 'Kullanıma göre öner' son kullanımdan ana depo için değer hesaplar; işaretlediklerinizi uygular. || Min = critical level, max = target. 'Suggest from usage' calculates main warehouse values from recent usage and applies the ones you tick.
Roller || Roles
Önemli || Important
Yedek kopyası klasörünü (ağ / USB) mutlaka ayarlayın. Güncelleme klasörü ayarlanırsa yeni sürüm bütün bilgisayarlarda bildirilir. || Always set up the backup copy folder (network / USB). If an update folder is set, a new version is announced on all computers.
Hata || Error
Uyarı || Warning
Bilgi || Info
Sorun bulunmadı || No problems found
Veritabanı sağlığı || Database health
Anlık stok tablosu defterden farklı || Stock table differs from the ledger
{} adres / ürün / partide fark || differences in {} location / product / lot rows
Ayarlar → Stok tutarlılığını kontrol et; sürerse son sağlam yedeğe dönün || Settings → Check stock consistency; if it persists, restore the last good backup
Ayarlar → Stok tutarlılığını kontrol et → yeniden kur || Settings → Check stock consistency → rebuild
Eksi stok || Negative stock
Aynı parti birden çok adreste || Same lot in several locations
Parti bölme / kod verme dengesiz || Lot split / code assignment unbalanced
işlem {} · {}: fark {} (yeniden etiketleme miktarı değiştirmemeli) || operation {} · {}: difference {} (relabelling must not change quantity)
Uzun süredir adreslenmemiş giriş stoğu || Receiving stock not put away for a long time
{} · {}: {} · {} gündür girişte || {} · {}: {} · in receiving for {} days
Pasif ürünün stoğu var || Inactive product has stock
Sayım yapıp Stok düzeltme ile düzeltin || Count and correct with Stock adjustment
Partinin gerçekte nerede olduğunu sayın; fazlayı Stok düzeltme ile düzeltin || Count where the lot really is; correct the excess with Stock adjustment
Destek isteyin; Ayarlar → Destek paketi oluştur || Ask for support; Settings → Create support pack
Girişte stok beklerken rafa yeni mal kabul || New receipt to a shelf while stock waits in receiving
Mükerrer kayıt şüphesi || Possible duplicate entry
İşlemler → Mal kabul → Adresleme ile rafa yerleştirin || Shelve it with Operations → Goods receipt → Putaway
Kapatılmamış ekipman alanı || Equipment area not closed
{} · {}: {} · {} gündür alanda || {} · {}: {} · in the area for {} days
Ürünü yeniden etkinleştirin veya stoğu çıkış / düzeltme ile kapatın || Reactivate the product or clear the stock with an issue / adjustment
Rafa koymak için Adresleme kullanılmalıydı. Bu kabul yanlışsa Hareketler'den geri alın (sonradan o partiden çıkış yapıldıysa geri alınamaz: rafı sayıp fazlayı Stok düzeltme ile düşün), sonra giriş stoğunu Adresleme ile rafa yerleştirin. || Putaway should have been used to shelve it. If this receipt is wrong, undo it from Movements (if that lot was issued since, it cannot be undone: count the shelf and remove the excess with Stock adjustment), then shelve the receiving stock with Putaway.
İki kez kaydedildiyse fazlasını Hareketler'den geri alın || If it was saved twice, undo the extra one from Movements
İşlemler → Kullanım → Alandan geri al || Operations → Usage → Return from area
Yolda kalmış stok (eski akış) || Stock left in transit (old flow)
Teslim alınması gereken adrese Stok düzeltme / taşıma ile işleyin || Book it to the receiving location with Stock adjustment / move
Rafta partisiz stok || Stock without lot on shelf
Eski kayıt; çıkışta sorun değildir. Etiketlemek için Etiketler → Stoktaki partiler || Legacy entry; no problem for issues. To label it: Labels → Lots in stock
Aktif || Active
Giriş yaptı || Signed in
Hesap kilitlendi || Account locked
Kullanıcı oluşturdu || Created user
Kullanıcı güncelledi || Updated user
Kullanıcı sildi || Deleted user
Kilit açtı || Unlocked
Parola değişti || Password changed
Parola sıfırladı || Reset password
Ürün kaydetti || Saved product
Ürün durumu || Product status
Ayar değiştirdi || Changed setting
Excel aktardı || Imported Excel
Demo verisi yüklendi || Demo data loaded
Pasif || Inactive
Kilitli || Locked
Parola bekliyor || Awaiting password
Kullanıcı adı veya parola hatalı || Wrong username or password
Parola en az {} karakter olmalı || Password must be at least {} characters
Parola hem harf hem rakam içermeli || Password must contain both letters and digits
Kullanıcı adı en az 3 karakter olmalı (harf, rakam, . veya _) || Username must be at least 3 characters (letters, digits, . or _)
Geçersiz rol || Invalid role
Bu kullanıcı adı zaten kayıtlı || This username is already registered
Çok fazla hatalı deneme. Hesap {} dk sonra tekrar denenebilir || Too many failed attempts. Try again in {} min
Bu hesap devre dışı. Yöneticinizle görüşün || This account is disabled. Contact your administrator
Mevcut parola hatalı || Current password is wrong
Yeni parola eskisiyle aynı olamaz || The new password cannot be the same as the old one
Kullanıcı bulunamadı || User not found
Kendi hesabınızı pasife alamaz veya yönetici rolünüzü kaldıramazsınız || You cannot deactivate your own account or remove your administrator role
rol {} → {} || role {} → {}
ad değişti || name changed
Kendi hesabınızı silemezsiniz || You cannot delete your own account
{} stok işlemi yapmış; geçmiş korunsun diye silinemez. Pasife alabilirsiniz || {} has stock operations; it cannot be deleted so history is kept. You can deactivate it
Stok || Stock
Hesap || Account
hatalı parola sınırı aşıldı || failed password limit exceeded
Son aktif yönetici devre dışı bırakılamaz, silinemez veya rolü değiştirilemez || The last active administrator cannot be disabled, deleted or have their role changed
aktifleştirildi || activated
pasife alındı || deactivated
ilk girişte parola değiştirmeli || must change password at first sign-in
parola zorunluluğu kaldırıldı || password change requirement removed
değişiklik yok || no change
Kategori adı boş olamaz || Category name cannot be empty
Bu kategori zaten var || This category already exists
Ürünü bulunan kategori silinemez || A category with products cannot be deleted
Ürün kodu boş olamaz || Product code cannot be empty
Bu marka ve koda sahip ürün zaten kayıtlı || A product with this brand and code is already registered
Ürün bulunamadı || Product not found
Barkod çok kısa || Barcode too short
Bu bir stok kodu; barkod olarak bağlanamaz || This is a stock code; it cannot be linked as a barcode
{} barkodu zaten {} ürününe bağlı || Barcode {} is already linked to product {}
Kod öneki 2–6 harf/rakam olmalı ve harfle başlamalı (örn. KNV) || Code prefix must be 2–6 letters/digits and start with a letter (e.g. KNV)
'{}' öneki başka bir kategoride kullanılıyor || Prefix '{}' is used by another category
Stokta küsuratlı miktar var ({} {}); birim '{}' yapılamaz. Önce sayım düzeltmesi yapın || Stock has a fractional quantity ({} {}); unit cannot be set to '{}'. Make a count adjustment first
başka ürün || another product
Fark yok || No difference
İşlendi || Applied
Onay bekliyor || Awaiting approval
Onaylandı || Approved
Reddedildi || Rejected
Yeniden sayılmalı || Recount needed
Geri alındı || Undone
Sayım #{} {} satır #{}: {} → {} (sayan {}) || Count #{} {} row #{}: {} → {} (counted by {})
Yalnız raf veya giriş alanı sayılır || Only shelves or the receiving area can be counted
Sayılacak satır yok || No rows to count
Bu satır onay beklemiyor || This row is not awaiting approval
Kendi sayımınızı onaylayamazsınız (iki kişi kuralı) — başka bir mühendis / yönetici onaylamalı || You cannot approve your own count (two-person rule) — another engineer / administrator must approve
Sayım #{} satır #{} reddedildi || Count #{} row #{} rejected
Sayım #{} || Count #{}
Sayılan miktar negatif olamaz (sayılmayan satır gönderilemez) || Counted quantity cannot be negative (uncounted rows cannot be submitted)
{} '{}' ile sayılıyor; tam sayı girin || {} is counted in '{}'; enter a whole number
Sayım #{} onayı (sayan: {}) || Count #{} approval (counted by: {})
Genel || General
Başlık satırı bulunamadı: 'Ürün Kodu' sütunu gerekli || Header row not found: a 'Ürün Kodu' (product code) column is required
Dosyadaki 'Parti' sütunu kullanılmadı: parti kodlarını sistem otomatik verir. || The 'Parti' column in the file was not used: the system assigns lot codes automatically.
Adres || Location
Stok Kodu || Stock Code
Parti || Lot
Marka || Brand
Üretici Kodu || Manufacturer Code
Ürün Adı || Product Name
Kategori || Category
Miktar || Quantity
Birim || Unit
Zaman || Time
İşlem || Operation
Nereden || From
Nereye || To
Kullanıcı || User
Referans || Reference
Not || Note
Ürün Kodu || Product Code
Kullanılabilir || Available
Fiyat || Price
Tedarikçi || Supplier
Açıklama || Description
{} {}: '{}' tam sayı olmalı ({}), stok girilmedi || {} {}: '{}' must be a whole number ({}), stock not entered
Excel başlangıç stoğu || Excel opening stock
Çerçeve 4 kenarda da tam görünmeli || The frame must be fully visible on all 4 sides
{} dpi · döndürme {}° · ofset {}/{} mm || {} dpi · rotation {}° · offset {}/{} mm
Adres etiketi || Location label
Parti: {} || Lot: {}
Miktar: {} || Qty: {}
Yazıcı || Printer
Etiket yazıcısı (ZPL) || Label printer (ZPL)
+{} çeşit || +{} items
Firma / depo adı || Company / warehouse name
Stok kodu (büyük başlık) || Stock code (large heading)
Ürün adı || Product name
Marka + üretici kodu || Brand + manufacturer code
Basım tarihi || Print date
A4 · 2×5 (105×57 mm) || A4 · 2×5 (105×57 mm)
Etiket yazıcısı · 100×50 mm || Label printer · 100×50 mm
Etiket yazıcısı · 60×40 mm || Label printer · 60×40 mm
Etiket yazıcısı · 50×30 mm || Label printer · 50×30 mm
Şablon adı boş olamaz || Template name cannot be empty
Hazır şablonun adı kullanılamaz; farklı bir ad verin || A built-in template's name cannot be used; choose another name
Etiket çok küçük (en az 20 × 12 mm) || Label too small (at least 20 × 12 mm)
Döndürme 0, 90, 180 veya 270 olmalı || Rotation must be 0, 90, 180 or 270
ZPL ile 90° / 270° döndürme desteklenmiyor; yazıcıda etiket yönünü ayarlayın || 90° / 270° rotation is not supported with ZPL; set the label orientation on the printer
Yan yana {} etiket A4 genişliğine sığmıyor ({} mm > 210 mm) || {} labels side by side do not fit the A4 width ({} mm > 210 mm)
Alt alta {} etiket A4 yüksekliğine sığmıyor ({} mm > 297 mm) || {} labels stacked do not fit the A4 height ({} mm > 297 mm)
Tanınmayan QR içeriği: {} || Unrecognised QR content: {}
Tanınmayan QR içeriği: {} — beklenen STOKKODU&ÜRETİCİKODU&PARTİ&ADET || Unrecognised QR content: {} — expected STOCKCODE&MFRCODE&LOT&QTY
Şifresiz (25) || Unencrypted (25)
Pazartesi || Monday
Salı || Tuesday
Çarşamba || Wednesday
Perşembe || Thursday
Cuma || Friday
Cumartesi || Saturday
Pazar || Sunday
{} haftalık rapor · {} – {} || {} weekly report · {} – {}
Kritik stok — siparişi verilmemiş || Critical stock — not ordered
Kritik stok — siparişte || Critical stock — on order
Küçük depoda kritik || Critical in line-side store
Geciken siparişler || Overdue orders
Değişimi gecikmiş / yaklaşan || Replacement overdue / due soon
Adreslenmeyi bekleyen giriş stoğu || Receiving stock awaiting putaway
Onay bekleyen sayım farkları || Count differences awaiting approval
Son kullanma tarihi geçen / yaklaşan || Expired / nearing expiry
{} günlük özet · {} || {} daily summary · {}
Haftalık rapor ekte: || Weekly report attached:
Parola şifrelenemedi / çözülemedi (başka Windows kullanıcısında kaydedilmiş olabilir) || Password could not be encrypted / decrypted (it may have been saved by another Windows user)
SMTP sunucusu boş || SMTP server is empty
Alıcı e-posta adresi yok || No recipient email address
{} · {} — {} (min {}) · {} || {} · {} — {} (min {}) · {}
{} · {} — {} · siparişte {} || {} · {} — {} · on order {}
{} · {} · beklenen {} || {} · {} · expected {}
{} · {} {} — son değişim {}, ort. {} gün ({}) || {} · {} {} — last replaced {}, avg. {} days ({})
{} · {} — sistem {}, sayılan {} (sayan {}) || {} · {} — system {}, counted {} (by {})
{} · parti {} · {} — {} ({} gün) || {} · lot {} · {} — {} ({} days)
Yedek kopyası alınamadı || Backup copy failed
· {} konu || · {} topics
· sorun yok || · no issues
<p>Bugün dikkat gerektiren bir durum yok.</p> || <p>Nothing needs attention today.</p>
Bugün dikkat gerektiren bir durum yok. || Nothing needs attention today.
Geçersiz e-posta adresi: {} || Invalid email address: {}
E-posta gönderilemedi: {} || Email could not be sent: {}
Açık || Open
Kısmen geldi || Partially received
Tamamlandı || Completed
Kapatıldı || Closed
İptal || Cancelled
Makine adı boş olamaz || Machine name cannot be empty
'{}' adında bir makine zaten var || A machine named '{}' already exists
Makine bulunamadı || Machine not found
Siparişte en az bir ürün ve miktar olmalı || An order must have at least one product and quantity
Geçersiz durum || Invalid status
Sipariş bulunamadı || Order not found
{} için mal gelmiş; iptal edilemez, 'Kapat' kullanın || Goods have arrived for {}; it cannot be cancelled, use 'Close'
Sipariş bulunamadı: {} || Order not found: {}
{} siparişi {}; mal bağlanamaz || Order {} is {}; goods cannot be linked
Bu ürün {} siparişinde yok || This product is not on order {}
Muadil stok kodu bulunamadı: {} || Equivalent stock code not found: {}
Fotoğraf açılamadı: {} || Could not open photo: {}
{} '{}' ile sayılıyor; miktar tam sayı olmalı || {} is counted in '{}'; quantity must be a whole number
kullanım || usage
{} ürüne önerilen min/max uygulandı || Suggested min/max applied to {} products
(makine belirtilmemiş) || (no machine given)
Stok değeri || Stock value
Kategoriye göre değer || Value by category
Kullanılabilir stok: yoldaki, karantinadaki ve ekipman alanındaki miktar hariç (anlık durum). || Available stock: excluding quantities in transit, quarantine and equipment areas (current status).
Dönem hareket özeti || Period movement summary
En çok hareket gören (kabul + tüketim) || Most moved (receipts + consumption)
İptal edilen işlemler, iptal ettikleri işlemden düşülmüştür. Farklı birimler (adet, kg…) toplam satırında birlikte toplanır; ürün bazında okuyun. || Cancelled operations are deducted from the operations they cancel. Different units (pcs, kg…) are added together in the total row; read per product.
Tüketim ve yeterlilik || Consumption and coverage
En çok tüketilen || Most consumed
Günlük ortalama = dönem tüketimi / {} gün. 'Kaç gün yeter' = mevcut kullanılabilir / günlük ort. || Daily average = period consumption / {} days. 'Days of cover' = currently available / daily avg.
Kritik stok ve sipariş önerisi || Critical stock and order suggestion
Önerilen sipariş = hedef (max; yoksa 2 × min) − mevcut. Tahmini bitiş son 90 günün tüketim ortalamasıyla hesaplanır. Bu rapor tarih aralığından bağımsız, anlık durumdur. || Suggested order = target (max; otherwise 2 × min) − current. Estimated run-out uses the last 90 days' average consumption. This report is the current status, independent of the date range.
0–30 gün || 0–30 days
31–90 gün || 31–90 days
91–180 gün || 91–180 days
180+ gün || 180+ days
Parti yaşlandırma || Lot ageing
Yaş grubuna göre değer || Value by age group
Partisiz stokta yaş, ürünün partisiz ilk girişinden hesaplanır. Yoldaki stok hariçtir. || For stock without a lot, age is counted from the product's first lot-less receipt. Stock in transit is excluded.
Atıl stok || Dead stock
En çok değer bağlayan || Most value tied up
Sayım farkları || Count differences
En büyük eksikler || Largest shortages
Eksik çıkan miktarlar kayıp, fire veya kayıt dışı çıkış olabilir; düzenli tekrarlayan ürünleri inceleyin. || Shortages may be loss, scrap or unrecorded issues; investigate products that recur regularly.
Kullanıcı işlem raporu || User activity report
Kullanıcıya göre işlem || Operations by user
Bir işlem birden fazla partiye bölündüyse tek işlem sayılır. Yüksek iptal oranı, eğitim ihtiyacına işaret edebilir. || An operation split over several lots counts as one. A high cancellation rate may indicate a training need.
ABC analizi || ABC analysis
Tüketim değerinin dağılımı || Distribution of consumption value
A: tüketim değerinin ilk %80'i (sıkı takip, sık sayım), B: sonraki %15, C: kalan %5 — kalemin kümülatif paydaki orta noktasına göre. Fiyatı girilmemiş ürünler değer 0 olduğundan C'ye düşer. || A: first 80% of consumption value (close tracking, frequent counts), B: next 15%, C: remaining 5% — by the item's midpoint in the cumulative share. Products without a price have value 0 and fall into C.
Kullanım özeti || Usage summary
En sık kullanılan (işlem sayısı) || Most frequently used (operations)
Kullanılan = Tüketime ver + Alandan geri al'da kullanılan − kullanılmadan dönen; iptal edilen işlemler hariç. 'Kaç gün yeter' = depodaki miktar / günlük ortalama ({} gün). || Used = Issue to consumption + used in Return from area − unused returns; cancelled operations excluded. 'Days of cover' = quantity in store / daily average ({} days).
Makineye göre kullanım || Usage by machine
Makineye göre kullanım sayısı || Usage count by machine
Kullanım geçmişi || Usage history
Eksik / sipariş listesi || Shortage / order list
Önerilen miktar = hedef (yoksa 2 × min) − mevcut. Tahmini bitiş, son 90 günün kullanım ortalamasıyla hesaplanır. 'Siparişte' = açık siparişlerde gelmeyi bekleyen miktar; dolu olanı tekrar sipariş etmeyin. Anlık durumdur. || Suggested quantity = target (otherwise 2 × min) − current. Estimated run-out uses the last 90 days' average usage. 'On order' = quantity awaited on open orders; do not reorder those. Current status.
Eksik çıkan miktarlar kayıt dışı kullanım veya kayıp olabilir; tekrarlayan parçaları inceleyin. || Shortages may be unrecorded usage or loss; investigate recurring parts.
GECİKTİ || OVERDUE
YAKLAŞIYOR || DUE SOON
Değişim sıklığı || Replacement frequency
En sık değişenler (ort. gün, az = sık) || Most frequently replaced (avg. days, lower = more often)
Aynı gün yapılan birden çok çıkış tek değişim sayılır. Durum: son değişimden beri geçen süre ortalamanın %120'sini aştıysa GECİKTİ, %80'ine ulaştıysa YAKLAŞIYOR. Ortalama için en az iki değişim gerekir. Yedek parçayı önceden hazırlamak için kullanın. || Several issues on the same day count as one replacement. Status: OVERDUE if time since the last replacement exceeds 120% of the average, DUE SOON if it reaches 80%. At least two replacements are needed for an average. Use it to prepare spare parts in advance.
Yaşlanan stok || Ageing stock
En yaşlı partiler (gün) || Oldest lots (days)
Eşik: {} gün ('Atıl gün' alanından değiştirilir). Kauçuk kayış / bant, conta, yağ gibi zamanla bozulan parçalarda eski partiyi önce kullanın (FIFO) veya kontrol edin. || Threshold: {} days (changed in the 'Idle days' field). For parts that deteriorate over time such as rubber belts, seals and oil, use the oldest lot first (FIFO) or inspect it.
Son kullanma || Expiry
Raf ömrü ürün kartında (ay) tanımlanır. Süresi yaklaşan partiyi önce kullanın; geçmiş olanı kontrol edip gerekirse Sayım / düzeltme ile hurdaya ayırın. || Shelf life is set on the product card (months). Use lots nearing expiry first; inspect expired ones and scrap them via Counting / adjustment if needed.
Hangi parçadan ne kadar kullanıldı, ne kadar süre yeter || How much of each part was used and how long it will last
Hangi makine / hat için hangi parça, ne kadar ve ne için || Which part for which machine / line, how much and for what
Her kullanım tek tek: tarih, parça, miktar, makine, ne için, kim || Every usage one by one: date, part, quantity, machine, purpose, who
Kritik ve uyarı seviyesindeki parçalar, önerilen miktar || Parts at critical and warning level, suggested quantity
Sayımda fazla / eksik çıkan parçalar || Parts found over / short in counts
Makine × parça: ortalama kaç günde bir değişiyor, sonraki ne zaman || Machine × part: average days between replacements, when the next is due
Eşikten uzun süredir depoda duran partiler (kayış, conta… yaşlanır) || Lots in store longer than the threshold (belts, seals… age)
Raf ömrü tanımlı parçalarda süresi geçen / yaklaşan partiler || Expired / nearing-expiry lots of parts with a shelf life
Ürün ve depo bazında kullanılabilir miktar × fiyat || Available quantity × price by product and warehouse
Kabul, tüketim, transfer, iade ve sayım farkı (iptaller düşülmüş) || Receipts, consumption, transfers, returns and count differences (net of cancellations)
Ortalama günlük tüketim ve stokun kaç gün yeteceği || Average daily consumption and days of cover
Min seviyenin altındakiler, önerilen sipariş ve tahmini bitiş || Items below min, suggested order and estimated run-out
Partilerin depoda bekleme süresi ve bağlı değer || Time lots have spent in store and value tied up
Uzun süredir hareket görmeyen stok ve bağlı değer || Stock without movement for a long time and value tied up
Sayımda fazla / eksik çıkanlar ve değer etkisi || Count overages / shortages and value impact
Kim, ne kadar ve hangi işlemi yaptı; iptal oranı || Who did how many of which operations; cancellation rate
Tüketim değerine göre ürün sınıflaması (A/B/C) || Product classification by consumption value (A/B/C)
Toplam stok değeri || Total stock value
Stoklu ürün || Products in stock
Fiyatı girilmemiş || Without price
{} üründe birim fiyat yok; bu ürünlerin değeri 0 sayıldı. || {} products have no unit price; their value was counted as 0.
Tüketim değeri || Consumption value
Tüketilen ürün || Products consumed
14 günden az yetecek || Less than 14 days of cover
Kritik || Critical
Uyarıda || Warning
Tahmini sipariş tutarı || Estimated order value
180 günden eski partilerde {} değerinde stok var; önce bunların kullanılması önerilir. || Lots older than 180 days hold stock worth {}; using these first is recommended.
Atıl ürün || Dead items
Bağlı değer || Value tied up
Eşik || Threshold
{} gün || {} days
Fazla (değer) || Over (value)
Eksik (değer) || Short (value)
Net etki || Net impact
Kabul || Receipt
Yerleştirme || Putaway
Çıkış || Issue
Transfer || Transfer
İade || Return
Alan || Area
Toplam işlem || Total operations
Aktif kullanıcı || Active users
A sınıfı || Class A
{} ürün || {} products
B sınıfı || Class B
C sınıfı || Class C
Kullanım işlemi || Usage operations
Kullanılan parça çeşidi || Distinct parts used
Makine / hat || Machine / line
Makinesi yazılmamış || No machine given
{} kullanımda makine / hat yazılmamış; bu kayıtlar '{}' altında toplandı. || {} usages have no machine / line; these were grouped under '{}'.
Farklı makine || Distinct machines
Eksi miktarlar kullanılmadan depoya dönen parçalardır. || Negative quantities are parts returned to store unused.
Siparişte (açık) || On order (open)
Siparişi verilmemiş || Not ordered
Fazla çıkan || Found over
Eksik çıkan || Found short
Makine × parça || Machine × part
Değişimi gecikmiş || Replacement overdue
Değişimi yaklaşan || Replacement due soon
Eşiği aşan parti || Lots over threshold
1 yılı geçen || Over 1 year
Süresi geçmiş parti || Expired lots
Yaklaşan || Due soon
İzlenen parti || Tracked lots
Anlık durum || Current status
Tüketim || Consumption
Sayım farkı || Count difference
İşlem sayısı || Operations
GEÇTİ || EXPIRED
Anlık durum · || Current status ·
Stok kodu || Stock code
Ürün || Product
Toplam || Total
Birim fiyat || Unit price
Değer || Value
Tüketim (çıkış) || Consumption (issue)
Transfer (ana→küçük) || Transfer (main→line-side)
İade (küçük→ana) || Return (line-side→main)
Net değişim || Net change
Günlük ort. || Daily avg.
Mevcut || Current
Kaç gün yeter || Days of cover
Son hareket || Last movement
Durum || Status
Depo || Warehouse
Min || Min
Hedef || Target
Önerilen sipariş || Suggested order
Tedarik (gün) || Lead time (days)
Tahmini bitiş || Est. run-out
Tahmini tutar || Est. value
İlk giriş || First receipt
Yaş (gün) || Age (days)
Yaş grubu || Age group
Hareketsiz (gün) || Idle (days)
Net || Net
Düzeltme sayısı || Adjustments
Değer etkisi || Value impact
İptal oranı % || Cancel rate %
Son işlem || Last operation
Sınıf || Class
Pay % || Share %
Kümülatif % || Cumulative %
Kullanılan || Used
Kullanım sayısı || Usage count
Makine sayısı || Machines
Depoda || In store
Son kullanım || Last used
Ne için || Purpose
Kullanılmadan döndü || Returned unused
Tarih || Date
Teslim alan || Received by
İş emri || Work order
Kaydeden || Recorded by
Nereden / nereye || From / to
Değişim sayısı || Replacements
İlk || First
Son || Last
Ort. aralık (gün) || Avg. interval (days)
Son değişimden beri || Since last replacement
Tahmini sonraki || Est. next
YAKLAŞTI || NEAR
İYİ || OK
Kalan gün || Days left
KRİTİK || CRITICAL
UYARI || WARNING
YETERLİ || OK
Özet || Summary
Bakım deposu rapor paketi || Maintenance store report pack
Rapor || Report
Satır || Rows
Öne çıkanlar || Highlights
Oluşturma: {} || Created: {}
Evet || Yes
Hayır || No
Not: {} || Note: {}
Grafik verisi || Chart data
Kullanıldı || Used
{} adet başka iş emirlerine ayrılmış ({}); bu çıkıştan sonra onlara {} kalır || {} pcs are reserved for other work orders ({}); after this issue {} will remain for them
Miktar 0'dan büyük olmalı || Quantity must be greater than 0
İş emri no zorunlu || Work order no. is required
Ayrılabilir miktar {} {} (depodaki − başka işlere ayrılmış); {} ayrılamaz. Eksik için sipariş açın. || Reservable quantity is {} {} (in store − reserved for other jobs); {} cannot be reserved. Open an order for the shortage.
Bu rezervasyon açık değil || This reservation is not open
Adres bulunamadı: {} || Location not found: {}
Geçersiz adres: {} || Invalid location: {}
Geçersiz depo: {} || Invalid warehouse: {}
Kaynak veya hedef adres gerekli || A source or target location is required
Ürün bulunamadı veya pasif || Product not found or inactive
{} '{}' ile sayılıyor; miktar tam sayı olmalı ({} girildi) || {} is counted in '{}'; quantity must be a whole number ({} entered)
{} yalnız tanımlı adresine konabilir: {}. {} bu ürüne tanımlı değil (gerekirse Ürünler → ürün kartı → Tanımlı adresler). || {} can only be placed at its assigned location: {}. {} is not assigned to this product (if needed: Products → product card → Assigned locations).
{} adresinde {}: {} {} var, {} isteniyor || {1} at {0}: {2} {3} available, {4} requested
{} partisinden ayrıldı || split from lot {}
Nereden ve nereye aynı adres || From and to are the same location
Yerleştirme hedefi raf adresi olmalı: {} || Putaway target must be a shelf: {}
Kaynak ve hedef adres aynı || Source and target are the same location
Yoldaki stoktan çıkış yapılamaz || Stock in transit cannot be issued
Transfer yalnızca depo adresinden gönderilebilir: {} || Transfers can only be sent from a warehouse location: {}
Hedef adres geçerli değil || Target location is not valid
İade yalnızca depo adresinden gönderilebilir: {} || Returns can only be sent from a warehouse location: {}
Kullanımdan dönüş, çıkış yapılmış miktarı aşamaz: {} için en çok {} {} dönebilir ({} girildi). || A return from use cannot exceed the issued quantity: at most {1} {2} of {0} can return ({3} entered).
Hedef bir ekipman alanı olmalı: {} || Target must be an equipment area: {}
Alana yalnızca depo adresinden verilebilir: {} || Issues to an area can only come from a warehouse location: {}
Alana yalnızca küçük depodan verilir; önce Taşı ile küçük depoya gönderin: {} || Items are issued to an area only from the line-side store; first send it there with Move: {}
Kaynak bir ekipman alanı olmalı: {} || Source must be an equipment area: {}
{} alanında {} var; kullanılan 0 ile {} arasında olmalı || Area {} holds {}; used must be between 0 and {}
Sayılan miktar negatif olamaz || Counted quantity cannot be negative
Hareket bulunamadı || Movement not found
Geri alınacak hareket geçersiz || The movement to undo is invalid
Geri alma kaydı tekrar geri alınamaz. Yanlışlıkla geri aldıysanız işlemi aynı ürün, adres ve miktarla yeniden girin; Hareketler'de iki kayıt da iz olarak kalır. || A reversal cannot be undone again. If you undid it by mistake, enter the operation again with the same product, location and quantity; both entries remain in Movements as a trail.
Sistem kaydı geri alınamaz || A system entry cannot be undone
#{} no'lu işlem zaten geri alınmış || Operation #{} has already been undone
Min değer 0 veya üstü, max değer min değerden küçük olamaz || Min must be 0 or more, and max cannot be less than min
Taşınacak satır seçilmedi || No rows selected to move
Stok zaten {} adresinde; aynı adrese ikinci kez adreslenemez || Stock is already at {}; it cannot be put away to the same location again
Taşınacak miktar girilmedi || No quantity entered to move
Adres 'DEPO:ADRES' biçiminde olmalı (örn. ANA:A1-1): {} || Location must be in 'WAREHOUSE:ADDRESS' form (e.g. ANA:A1-1): {}
{} adresinde {} ({}): {} {} var, {} isteniyor || {1} ({2}) at {0}: {3} {4} available, {5} requested
{} partisi bölünemez: {} adresinde kalan olur, aynı parti iki yerde bulunamaz. (Kısmi taşımada sistem otomatik alt parti verir.) || Lot {} cannot be split: some would remain at {} and the same lot cannot be in two places. (For partial moves the system creates a sub-lot automatically.)
{} · {} partisi zaten {} adresinde; aynı parti {} adresine ayrıca adreslenemez. || {} · lot {} is already at {}; the same lot cannot also be put away to {}.
Tanımlı adres yalnız raf olabilir: {} || An assigned location can only be a shelf: {}
{} adresinde {} stoğu var; tanımdan çıkarmadan önce stoğu tanımlı başka bir adrese taşıyın. || {} holds stock of {}; move it to another assigned location before removing the assignment.
Mal kabul adresi {} deposunda bir raf veya giriş alanı olmalı: {} || The receipt location must be a shelf or receiving area in warehouse {}: {}
Taşıma yalnız raf / giriş alanı arasında yapılır: {} || Moves are only between shelves / receiving area: {}
{} alanında bu üründen stok yok || No stock of this product in area {}
Partisiz stoğa parti kodu verildi || Lot code assigned to stock without a lot
Yalnızca kendi yaptığınız işlemleri geri alabilirsiniz || You can only undo your own operations
Önceki günlerin işlemlerini yalnızca yönetici veya depo sorumlusu geri alabilir || Only an administrator or engineer can undo operations from previous days
Yoldaki iadeler ayrı iade yoluna taşındı || Returns in transit moved to a separate return route
{} · {} partisi {} adresinde değil; şu an {} adresinde ({} {}). Bu parti zaten oraya adreslenmiş. || {} · lot {} is not at {}; it is currently at {} ({} {}). This lot is already put away there.
Adreslemede parti kodu verildi || Lot code assigned at putaway
Uygulama || Application
Oluşturulma || Created
İşletim sistemi || Operating system
Veri klasörü || Data folder
Veritabanı || Database
Şema sürümü || Schema version
{} (uygulama {}) || {} (app {})
Son otomatik yedek || Last automatic backup
Sağlık kontrolü || Health check
Yazıcılar || Printers
Varsayılan yazıcı || Default printer
(paketlenmiş) || (packaged)
Kayıtlar || Records
{} ürün · {} hareket · {} kullanıcı · {} etiket baskısı || {} products · {} movements · {} users · {} label prints
Etiket şablonu || Label template
Veritabanı okuma || Database read
HATA: {} || ERROR: {}
sorun yok || no issues
okunamadı: {} || could not read: {}
sürücü || driver
Etkinleştirme kaydedilemedi (uygulama klasörü ve kayıt defteri yazılamıyor) || The activation could not be saved (neither the app folder nor the registry is writable)
Stok kodu (büyük başlık) || Stock code (large heading)
Stok kodu || Stock code
"""
