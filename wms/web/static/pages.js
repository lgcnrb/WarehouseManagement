// Copyright (c) 2026 Selim Birincioğlu. MIT License.
// Depo Yönetimi web arayüzü — masaüstü uygulamasının depo işlemleri.
"use strict";

Object.assign(L, {
  partSearch: "Parça adı, stok veya IFS kodu ara…", partWarehouse: "Stok filtresi", partSort: "Sıralama",
  partFields: "Kart alanları",
  partAll: "Tüm parçalar", partByName: "Parça adına göre",
  partAdvanced: "Gelişmiş filtreler", partReset: "Sıfırla", partCategory: "Kategori", partBrand: "Marka",
  partAllCategories: "Tüm kategoriler", partAllBrands: "Tüm markalar", partPhoto: "Fotoğraf durumu", partAnyPhoto: "Tümü",
  partMinMain: "Ana depo en az", partMinSmall: "Küçük depo en az",
  partColumns: "Sütun sayısı", partAutoColumns: "Otomatik", partPhotoSize: "Fotoğraf boyutu",
  stockWarehouses: "Depo filtresi", stockWarehouse: "Depo",
  partPhotoAuto: "Izgaraya göre", partPhotoSmall: "Küçük fotoğraf", partPhotoMedium: "Orta fotoğraf",
  partPhotoLarge: "Büyük fotoğraf",
  partPrev: "Önceki sayfa", partNext: "Sonraki sayfa",
  partStale: "Parça stokları güncellenemedi. Son yüklenen miktarlar gösteriliyor.",
  quickActions: "Hızlı işlemler", partsShortcut: "Parça stokları",
  noMatchingParts: "Aramaya uyan parça yok.",
  hello: "Merhaba,", receive: "Mal geldi", putaway: "Rafa koy", noProductHere: "Bu işlem için uygun ürün yok", noFreeShelf: "Boş raf yok",
  noFreeShelfNote: "Bu ürünün rafı yok ve boş raf kalmadı: önce Adresler sayfasında raf oluşturun.", newProduct: "Yeni ürün", noExpiry: "— yok (kutuda son kullanma tarihi yoksa boş bırakın)",
  pastExpiry: "Girilen son kullanma tarihi geçmiş.", exportIncludesAll: "Excel tüm eşleşmeleri içerir", resetFilters: "Süzgeçleri temizle",
  emptyStockFilter: "Bu süzgeçlere uyan stok yok. Aramayı temizleyin veya başka bir depo seçin.",
  emptyMovementFilter: "Bu süzgeçlere uyan hareket yok. Tarih aralığını genişletin veya süzgeçleri temizleyin.",
  emptyProductFilter: "Eşleşen ürün yok. Aramayı temizleyin veya başka bir kategori seçin.",
  nameRequired: "Ürün adını yazın (en az 3 harf)", catRequired: "Kategori seçin: stok kodu kategoriye göre verilir",
  skuAuto: "Stok kodunu kaydedince sistem verir (ör. KNV-0001).", modelL: "Model / üretici kodu", ifsL: "IFS kodu",
  ifsOptional: "İsteğe bağlı", ifsPending: "Yönetici onayı bekleniyor.", ifsNone: "Yazarsanız yönetici onayına gider.",
  ifsHave: "IFS kodu kayıtlı. Yeni kod yazarsanız yönetici onayına gider.", ifsApproval: "IFS onayı",
  ifsEmpty: "Onay bekleyen IFS kodu yok", ifsSub: "Kodları karşılaştırıp onaylayın. Onaylanan kod sipariş listesine girer. Birden çok satır seçebilirsiniz.", ifsYok: "IFS yok", ifsWait: "onay bekliyor",
  ifsNow: "Kayıtlı IFS", ifsNew: "Yeni IFS", ifsBy: "Giren", ifsOk: "Onayla", ifsNo: "Reddet",
  moreInfo: "Diğer bilgiler (raf, stok sınırı, fotoğraf, barkod…)", specPick: "Başka özellik seçin…",
  specHint: "Bilmediklerinizi boş bırakın.", specNoCat: "Önce kategori seçin; özellikleri burada çıkar.",
  specNew: "Kategoriye yeni özellik…", specName: "Özellik", specNumber: "Sayı (birimiyle)", specUnit: "Birim",
  likeBtn: "Benzer üründen doldur…", saveNew: "Kaydet ve yeni", numberField: "alanı sayı olmalı",
  editLoc: "Adresi düzenle", locCode: "Raf kodu", locRename: "Kodu değiştir", locDelete: "Adresi sil",
  locProducts: "Bu rafa tanımlı ürünler", locNone: "Bu rafa tanımlı ürün yok", locAdd: "Ürün ekle…", locDrop: "Seçileni kaldır",
  locQty: "Raftaki miktar", locOpen: "Düzenlemek veya silmek için rafa dokunun.", locAsk: "adresi silinsin mi?",
  lcProduct: "Ürün etiketinde QR ile birlikte:", lcLot: "Parti etiketinde QR ile birlikte:",
  lcLocation: "Adres etiketinde QR ile birlikte:", lcEquipment: "Ekipman etiketinde QR ile birlikte:", lcDefault: "Varsayılan",
  lcText: "Ek yazı (isteğe bağlı): bu tür etiketlerin hepsine basılır",
  qualityTab: "Veri kalitesi", brandsTab: "Markalar", suppliersTab: "Tedarikçiler", specsTab: "Teknik değerler",
  similarTab: "Benzer adlar", listUsed: "Kullanan ürün", listBuiltin: "Hazır seçenek",
  listAdd: "Yeni ekle", listRename: "Düzelt", listMerge: "Birleştir…", listKeep: "Korunacak ad", listSimilarWarning: "Benzer kayıtlar",
  enterDate: "Tarih gir…", shelfDefNote: "Ürünün tanımlı rafı. Değiştirmek için: Ürünler → ürün kartı → Tanımlı adresler.", defined: "tanımlı",
  entryArea: "giriş alanı", willEnter: "girecek", lotNow: "bu kayıt için parti kodu şimdi verilir, etiketini basıp ürüne yapıştırın.", shelfW: "Raf", addrT: "Adres transferi",
  usage: "Kullanım", count: "Sayım", refresh: "Yenile", kItems: "Kalem sayısı", kQty: "Toplam adet", kCrit: "Kritik stok",
  kSmall: "Küçük depo", kArea: "Alanda", kToday: "Bugün işlem", kUse: "Kullanım", activeItems: "aktif kalem", available: "kullanılabilir",
  inWarning: "uyarıda", transferNeeded: "transfer gerekli", levelsOk: "seviyeler yeterli", waitUse: "kullanım bekliyor",
  noArea: "alanda ürün yok", todayOps: "bugünkü işlem", machinesN: "makine", todo: "Yapılacaklar", todoSub: "Bekleyen işler — tıklayınca ilgili ekran açılır",
  noTodo: "✓ Bekleyen iş yok — giriş alanı boş, kritik / alan bekleyen ürün yok.", critCard: "Kritik stok uyarıları",
  critSub: "Min seviyesine yaklaşan ürünler", all: "Tümü", allOk: "Tüm ürünler yeterli seviyede", trCard: "Transfer önerileri",
  trSub: "Küçük depo hedefinin altındakiler", trOk: "Küçük depo hedef seviyelerinde", pull: "çek", notInMain: "Ana depoda yok",
  inSmall: "Küçük depoda", inMain: "Ana depoda", recCard: "Son hareketler", recSub: "Depodaki canlı akış", noMoves: "Henüz hareket yok",
  trend: "Giriş / çıkış trendi", trendSub: "Dışarıdan giren ve depodan çıkan adetler", d7: "7 gün", d30: "30 gün", d90: "90 gün",
  inL: "Giriş", outL: "Çıkış", cats: "Kategori dağılımı", catsSub: "Kullanılabilir stok", top: "En çok kullanılan parçalar",
  topSub: "Son 30 gün, miktar", whs: "Depolara göre stok", heat: "Raf doluluk haritası", heatSub: "Göz bazında toplam adet",
  dead: "Atıl stok", deadSub: "60 gündür hareket görmeyenler", noDead: "Atıl stok bulunmuyor", idleDays: "gündür", neverMoved: "hiç hareket yok",
  main: "Ana", small: "Küçük", excelOut: "Excel'e aktar", ekipman: "Ekipman alanı",
  stockCode: "Stok kodu", product: "Ürün", brand: "Marka", maker: "Üretici kodu", category: "Kategori", unit: "Birim", where: "Nerede",
  defShelf: "Tanımlı raf", inArea: "Alanda olanlar", waiting: "Adresleme bekleyenler", stockList: "Depodaki stok",
  // operations
  g1: "1 · Mal geldi", g2: "2 · Rafa koy", g3: "3 · Küçük depoya gönder", g4: "4 · Alana ver", areaOut: "Alana ver", issue: "Kullanıldı", areaClose: "Kullanılmayanı geri getir",
  transfer: "Küçük depoya gönder", saveOp: "İşlemi kaydet", scanRecv: "Tedarikçi barkodunu veya ürün etiketini okutun, sonra Enter",
  transferShelfStock: "Raflardaki stok", transferShelfSearch: "Ara: Stok kodu, ürün, parti, adres…",
  transferShelfHelp: "Satıra tıklayın: ürün, kaynak raf ve parti seçilir; sonra nereye gideceğini seçin. Arama yazdıkça süzer.",
  scanLot: "PARTİ etiketini okutun, sonra Enter", scanAny: "Parti barkodunu okutun (veya raf / ürün etiketi), sonra Enter",
  fProduct: "Ürün", fShelf: "Raf (tanımlı adres)", fExpiry: "Son kullanma (SKT)",
  fLot: "Parti", fEntry: "Giriş alanı", fToShelf: "Hangi rafa", fFrom: "Nereden", fTo: "Nereye", fArea: "Hangi alana",
  fBatch: "Parti", fQtyMove: "Taşınan miktar", fQtyGive: "Verilen miktar", fQtyUse: "Tüketilen miktar", fQtyBack: "İade edilen miktar",
  fEqArea: "Ekipman alanı", fRetWh: "Hangi depoya iade", fMachine: "Makine · ne için", autoLot: "Otomatik — en eski parti önce",
  choose: "Seçin", chooseProduct: "Ürünü seçin veya etiketini okutun", newLots: "Yeni partiler", printLabels: "Etiketleri yazdır (PDF)",
  giveLot: "Parti kodu ver", undo: "Geri al", saved: "Kaydedildi", shelfNew: "Ürünün bu depoda rafı yok: boş raf önerildi, değiştirilebilir",
  firstShelf: "Ürünün tanımlı rafı yok: ilk adresleme rafı tanımlar", chooseMachine: "Makineyi seçin", noWaiting: "Giriş alanında adreslenecek ürün yok",
  noAreaItems: "Alanda parça yok", noSmallStock: "Küçük depoda stoğu olan ürün yok",
  whenReceive: "Tedarikçiden ürün geldiğinde: ürünü ve gelen toplam miktarı girin; kutuda son kullanma tarihi varsa SKT'yi yazın. Kaydedince PARTİ KODU verilir: etiketini basıp ürüne yapıştırın.",
  whenPutaway: "Ürünü rafa koyarken: önce PARTİ ETİKETİNİ okutun (ya da yandaki listeden partiyi seçin), sonra rafı seçin / okutun. Miktar partinin tamamıdır, değiştirilemez. Parti kodu olmadan adresleme yapılmaz.",
  whenTransfer: "Akışın 3. adımı: ana depodaki ürünü küçük depoya gönderin (alana yalnızca küçük depodan verilir). Küçük depodan ana depoya geri almak veya rafını değiştirmek için de kullanılır. Tek adımda tamamlanır.",
  whenAreaOut: "1) Parçayı makineye / hatta verirken. Küçük depodan alınır, ekipman alanına geçer; henüz tüketilmiş sayılmaz. Ürün ana depodaysa önce 'Küçük depo' adımında Taşı ile gönderin.",
  whenIssue: "2) Parça kullanıldığında: alandaki (veya doğrudan raftaki) miktar stoktan düşer. Alandakiler listenin başındadır.",
  whenClose: "3) Alanda kullanılmayan parça depoya geri getirildiğinde: seçilen deponun giriş alanına döner.",
  // labels
  lProduct: "Ürün etiketi", lLots: "Stoktaki partiler", lLoc: "Adres etiketleri", lEquip: "Ekipman etiketleri", what: "1 · Ne basılacak?", whatSub: "Birden fazla öğe seçebilirsiniz (Ctrl / Shift ile) · Tümünü seç",
  tpl: "2 · Etiket ve şablon", labelQty: "Etiketteki miktar", copies: "Kopya", skip: "Tabakada boş geç", selectAll: "Tümünü seç", clear: "Temizle",
  items: "öğe", history: "Son baskılar", savePdf: "PDF kaydet", print: "Yazdır", sample: "Örnek önizleme — soldan öğe seçin", qrContent: "QR içeriği:",
  template: "Şablon", output: "Çıktı", content: "İçerik",
  // address transfer
  srcCard: "1 · Kaynak adres ve taşınacaklar", srcSub: "Adresi seçin / okutun, taşınacak satırları işaretleyin, miktarı gerekirse değiştirin",
  srcPick: "Kaynak adres (ör. ANA:GIRIS, ANA:A1-1)", srcScan: "Raf veya parti barkodunu okutun", dstCard: "2 · Hedef adres",
  dstPick: "Hedef adres — kaynak adresi önce seçin", note: "Not (isteğe bağlı)", srcFirst: "Kaynak adresi seçin veya adres QR'ını okutun",
  move: "Taşı", none: "Hiçbiri", have: "Mevcut", toMove: "Taşınacak", pickSrcFirst: "Kaynak adres seçin veya okutun",
  // reservations
  resForm: "Parça ayır", resFormSub: "Planlı bakım / iş emri için gereken parçayı ayırın", wo: "İş emri no", machineOpt: "Makine (isteğe bağlı)",
  needDate: "Gerekli tarih", reserve: "Ayır", resList: "Ayrılan parçalar", open: "Açık", used: "Kullanıldı", unreserve: "Ayırmayı kaldır",
  needed: "Gerekli", status: "Durum", inStoreRes: "Depoda / ayrılan", by: "Kaydeden", workOrder: "İş emri",
  // counting
  tOpen: "Sayım aç", tCount: "Say", tReview: "Onay", tHist: "Geçmiş", openCard: "Sayılacak rafları seçin",
  openSub: "Ctrl / Shift ile birden çok raf seçin. Hiç sayılmamış ve en uzun süredir sayılmayan raflar üstte.", shelfSearch: "Raf ara (ör. ANA:A, KUCUK)",
  shelf: "Raf", itemsN: "Kalem", lastCount: "Son sayım", neverCounted: "Hiç sayılmadı", notePh: "Not (isteğe bağlı): ör. ay sonu sayımı",
  openSel: "Seçili rafları sayıma aç", toCount: "Sayılacak raflar", toCountSub: "Birini seçin veya rafın QR'ını okutun", no: "No", opener: "Açan",
  countCard: "Rafta ne görüyorsanız yazın", countSub: "Etiketi okutun, gördüğünüz miktarı yazın. Rafta yoksa 0 yazın.", countScan: "Raf, IFS, ürün veya parti kodunu okutun",
  counted: "Sayılan", notCounted: "— sayılmadı", submitCount: "Sayımı gönder", leftToCount: "satır sayılmadı. Her satırı sayın; rafta yoksa 0 yazın.",
  revCard: "Onay bekleyen sayımlar", revSub: "Sayılmış, farkı olan raflar", counter: "Sayan", diff: "Fark", diffs: "Farklar",
  diffsSub: "Onaylanana kadar stok değişmez. Onaylayan, sayan kişi olamaz.", system: "Sistem", recount: "Yeniden saydır", approve: "Onayla ve stoğa işle",
  waitCard: "Sayılmayı bekleyenler", waitSub: "Gerekmiyorsa kapatın", cancelSel: "Seçili sayımı kapat",
  closeCounts: "Sayımı kapat", closeAsk: "Seçili rafların sayımı kapatılsın mı? Stok değişmez.", closeNoDiff: "Farkları işlemeden kapat",
  closeNoDiffAsk: "Sayım kapatılsın mı? Farklar stoğa işlenmez.", closeNeed: "Açık sayımı olan bir raf seçin", histRows: "Satır", noDiff: "Farksız",
  applied: "İşlenen fark", accuracy: "Sayım doğruluğu", countFirst: "Soldan bir sayım seçin", noOpen: "Açık sayım yok. Yönetici sayım açtığında burada görünür.",
  // terminal
  tAreaOut: "Alana ver", tIssue: "Kullanıldı", tBack: "Geri getir", st1: "Parçayı okut", st2a: "Hangi alana", st2i: "Makine · ne için", st2r: "Hangi depoya",
  st3: "Miktar", st4: "Kaydet", scanPart: "Parti barkodunu veya ürün etiketini okutun", scanFirst: "Parçanın etiketini okutun", saveBig: "KAYDET",
  hintOut: "Parti / ürün etiketini okutun → miktar → KAYDET. Parça küçük depodan alana geçer; henüz tüketilmiş sayılmaz. Teslim alan olarak sizin adınız yazılır.",
  hintIssue: "Kullanılan parçanın etiketini okutun → makineyi (ve isterseniz ne için) seçin → miktar → KAYDET. Önce alandaki stoktan düşer; alanda yoksa raftan.",
  hintBack: "Alanda artan parçanın etiketini okutun → dönüş deposu (geldiği depo) → miktar → KAYDET.",
  // movements
  allOps: "Tüm işlemler", allUsers: "Tüm kullanıcılar", cancelSelOp: "Seçili işlemi iptal et / geri al", time: "Zaman", ref: "Referans",
  undoReason: "Geri alma nedeni", why: "Neden", movSearch: "Stok kodu, parti, ürün, adres, referans ara…",
  // reports
  pickReport: "Rapor seç", mostUsed: "En sık kullanılan (işlem sayısı)", thisMonth: "Bu ay", lastMonth: "Geçen ay", last30: "Son 30 gün",
  last90: "Son 90 gün", thisYear: "Bu yıl", allCats: "Tüm kategoriler", allLines: "Tüm hatlar", allMachines: "Tüm makineler", allParts: "Tüm parçalar",
  line: "Hat", machine: "Makine", part: "Parça", exportX: "Dışa aktar", allWh: "Tüm depolar",
  // audit
  year: "1 yıl", auditSearch: "Kullanıcı, işlem veya ayrıntı ara…", detail: "Ayrıntı",
  // locations
  howCard: "Adres nasıl oluşturulur?", howText: "Ana depoda raf kodunu harf, bölme ve kat ile oluşturun (ör. A3-2). Küçük depoda ürünler raf adresi olmadan, miktarlarıyla izlenir.",
  bulkCard: "Toplu adres üret", bulkSub: "Raf harfi + bölme + kat", rowsL: "Sıra harfleri", baysL: "Bölme sayısı", levelsL: "Kat sayısı",
  genBtn: "Adresleri üret", oneCard: "Tek adres ekle", oneSub: "Depoyu seçin, raf kodunu yazın", shelfCode: "Raf kodu", add: "Ekle",
  kinds: "Ürün çeşidi", pieces: "Adet", willCreate: "adres:",
  // products
  importX: "Excel'den aktar", categories: "Kategoriler", deactivate: "Pasife al", activate: "Aktifleştir", newProduct: "Yeni ürün",
  prodSearch: "Stok kodu, marka, üretici kodu, ad veya açıklama ara…", showInactive: "Pasife alınanlar", products2: "ürün",
  specs: "Özellikler", inArea2: "Alanda", editProduct: "Ürünü düzenle", basic: "Temel bilgiler", tech: "Teknik özellikler", name: "Ad",
  description: "Açıklama", supplier: "Tedarikçi", shelfLife: "Raf ömrü (ay)", rulesH: "Kritik stok kuralları", minAna: "Ana depo min",
  maxAna: "Ana depo max", minK: "Küçük depo min", maxK: "Küçük depo max", addresses: "Tanımlı adresler", barcodes: "Tedarikçi barkodları (her satıra bir)",
  alts: "Muadil parçalar (stok kodları, virgülle)", photo: "Fotoğraf", removePhoto: "Fotoğrafı kaldır", catName: "Kategori adı", prefix: "Stok kodu öneki",
  fields: "Teknik alanlar (Etiket | tip | birim — her satıra bir)", newCat: "Yeni kategori", delete: "Sil", importDone: "Excel aktarıldı",
  // rules
  rulesTitle: "Kritik stok kuralları", suggest: "Kullanıma göre öneri", saveChanges: "Değişiklikleri kaydet", ruleSearch: "Ürün ara…",
  sugTitle: "Kullanıma göre min / max önerisi", used2: "Kullanım", daily: "Günlük", curMinMax: "Şimdiki min / max", sugMinMax: "Önerilen min / max",
  apply: "Seçilenleri uygula", unsaved: "kaydedilmemiş değişiklik",
  // machines
  machList: "Makine / hat listesi", machListSub: "Kullanım kayıtlarında makine yazı ile listeden seçilir", machSearch: "Makine, hat, üretici, model ara…",
  station: "İstasyon", parts: "Parça", newMachine: "Yeni makine", fitParts: "Makineye uyan parçalar", fitSub: "Elle eklenen ve kullanımdan öğrenilen parçalar",
  inStore: "Depoda", lastChange: "Son değişim", avgGap: "Ort. aralık", source: "Kaynak", addFit: "Makineye uyan parça ekle…",
  remove: "Çıkar", toUse: "Tüketime ver", fitNote: "Değişim aralığı: parçanın kaç günde bir değişmesi gerektiği (ya da periyodik olmadığı). Son değişimden (hiç değişmediyse makineye bağlandığı günden) itibaren süre dolmak üzereyken ve geçince bildirim gelir. Ort. aralık: geçmiş değişimlerin ortalaması.",
  pickMachine: "Soldan bir makine seçin", makerM: "Üretici", model: "Model", serial: "Seri no", active: "Aktif", passive: "Pasif", noteL: "Not",
  // users
  kUsers: "Kullanıcı", kActive: "Aktif", kLocked: "Kilitli", kPw: "Parola bekleyen", accounts: "hesap", passives: "pasif", noLocked: "kilitli hesap yok",
  tUsers: "Kullanıcılar", tRoles: "Rol yetkileri", tAudit: "Denetim kaydı", userSearch: "Kullanıcı adı veya ad soyad ara…", allRoles: "Tüm roller",
  fullName: "Ad soyad", role: "Rol", lastLogin: "Son giriş", d30b: "30 gün", detailCard: "Ayrıntı", recentAct: "Son etkinlik", noAct: "Henüz etkinlik yok",
  resetPw: "Parola sıfırla", unlock: "Kilidi aç", newUser: "Yeni kullanıcı", webAccess: "Web arayüzüne girebilir", mustChange: "Bir sonraki girişte parolasını değiştirsin",
  accActive: "Hesap aktif (giriş yapabilir)", tempPw: "Geçici parola — kullanıcıya güvenli bir yoldan iletin", perm: "Yetki", created: "oluşturma",
  pickUser: "Soldan bir kullanıcı seçin",
});
const tone = s => s === "KRİTİK" ? "danger" : s === "UYARI" ? "warning" : s === "YETERLİ" ? "success" : s === "PASİF" ? "" : "muted";
const pill = (text, tn) => h("span", { class: "pill " + (tn || ""), text: tr(text) });
const clip = text => ({ t: text, tip: text, cls: "ell" });      // a long name must not push the other columns off the screen
const selRow = (tb, fn) => { const k = tb.selected()[0]; if (k === undefined) return toast(t("choose"), "err"); return fn(k); };
function lotsBox(lots) {
  if (!lots || !lots.length) return null;
  return msg("info", `${t("newLots")}: ${lots.map(l => l.batch).join(", ")}`,
    can("labels") ? btn(t("savePdf"), "download", "", () => labelsPdf({ lots }).catch(fail)) : null);
}
async function labelsPdf(payload) {
  return labelDownload("labels_pdf", payload, "etiketler.pdf");
}
const fileB64 = f => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(f); });
function svgEl(tag, attrs) { const e = document.createElementNS("http://www.w3.org/2000/svg", tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); return e; }
// ================================================================ Gösterge paneli
ROUTES.dashboard = async root => {
  let days = 30, heatWh = "ANA";
  let request = 0, loaded = false;
  const feedback = h("div", { class: "dashboard-feedback" });
  const first = (ME.full_name || "").split(/\s+/)[0];
  const today = new Date().toLocaleDateString(loc(), { day: "numeric", month: "long", year: "numeric", weekday: "long" });
  const mine = new Set((ME.nav || []).map(n => n.key));
  const quick = [
    ["operations", "#/operations/receive", "receive", "inbox", "primary"],
    ["operations", "#/operations/putaway", "putaway", "pin"],
    ["addr_transfer", "#/addr_transfer", "addrT", "truck"],
    ["area_ops", "#/area_ops/area_out", "areaOut", "upload"],
    ["stock_adjust", "#/stock_adjust/count", "count", "edit"],
    ["part_quantities", "#/part_quantities", "partsShortcut", "box"],
  ].filter(([page]) => mine.has(page) || ME.hosted?.[page]);
  const hero = h("section", { class: "dashboard-hero" });
  header(hero, "dashboard", [btn("", "refresh", "ghost", () => load(true), t("refresh"))],
    first ? `${t("hello")} ${first}` : undefined, today).classList.add("dashboard-header");
  if (quick.length) {
    hero.append(h("div", { class: "dashboard-quick" }, h("h2", { text: t("quickActions") }),
      h("div", { class: "dashboard-links" }, quick.map(([page, href, label, icon, variant]) =>
        linkBtn(t(label), icon, href, ["area_ops", "stock_adjust"].includes(page) ? `${variant || ""} quick-field` : variant)))));
  }
  root.append(hero, feedback);
  const navTo = (page, href) => (mine.has(page) ? () => go(href || "#/" + page) : null);
  const op = can("operate") && mine.has("operations");
  const K = {
    products: kpi(t("kItems"), "box", "primary", navTo("products")),
    qty: kpi(t("kQty"), "layers", "primary", navTo("stock")),
    crit: kpi(t("kCrit"), "alert", "danger", can("rules") && mine.has("rules") ? () => go("#/rules") : navTo("reports", "#/reports/shortage")),
    small: kpi(t("kSmall"), "truck", "warning", op ? () => go("#/operations/transfer") : navTo("stock")),
    area: kpi(t("kArea"), "archive", "warning", mine.has("area_ops") ? () => go("#/area_ops") : op ? () => go("#/operations/issue") : navTo("stock")),
    today: kpi(t("kToday"), "activity", "success", navTo("movements")),
    use: kpi(t("kUse"), "activity", "primary", navTo("reports", "#/reports/usage_summary")),
  };
  const todo = h("div", { class: "grid3" }), crit = h("div", { class: "list" }), trl = h("div", { class: "list" }), rec = h("div", { class: "list" });
  const trendBox = h("div"), donut = h("div"), topBox = h("div"), whBox = h("div"), heatBox = h("div"), deadBox = h("div", { class: "list" });
  if (ME.role === "OPERATOR") root.append(card(t("todayTitle"), t("todaySub"), [], todo),   // operators: the day's own work only
    h("div", { class: "row" }, card(t("trCard"), t("trSub"), [], trl), card(t("recCard"), t("recSub"), [], rec)));
  else root.append(h("div", { class: "kpis dashboard-kpis" }, Object.values(K)), card(t("todo"), t("todoSub"), [], todo),
    h("div", { class: "row" }, card(t("critCard"), t("critSub"), [linkBtn(t("all"), null, can("rules") ? "#/rules" : "#/stock", "link")], crit),
      card(t("trCard"), t("trSub"), [], trl), card(t("recCard"), t("recSub"), [], rec)),
    h("div", { class: "row dashboard-charts" }, h("div", { class: "w2" }, card(t("trend"), t("trendSub"), [seg([["7", t("d7")], ["30", t("d30")], ["90", t("d90")]], "30", v => { days = +v; load(true); })],
      trendBox, h("div", { class: "legend" }, h("span", {}, h("i", { class: "lg-in" }), t("inL")), h("span", {}, h("i", { class: "lg-out" }), t("outL"))))),
      card(t("cats"), t("catsSub"), [], donut)),
    h("div", { class: "row" }, card(t("top"), t("topSub"), [], topBox, h("b", { text: t("whs") }), whBox),
      card(t("heat"), t("heatSub"), [seg([["ANA", t("main")], ["KUCUK", t("small")]], "ANA", v => { heatWh = v; load(true); })], heatBox),
      card(t("dead"), t("deadSub"), [], deadBox)));
  async function load(interactive = false) {
    const id = ++request;
    if (interactive) feedback.replaceChildren(loadingState());
    try {
      const d = await rd("dashboard", { days, heat: heatWh });
      if (id !== request || !root.isConnected) return false;
      draw(d);
      loaded = true;
      feedback.replaceChildren();
      return true;
    } catch (e) {
      if (id === request && root.isConnected) {
        feedback.replaceChildren(retryState(t(loaded ? "dashboardStale" : "pageUnavailable"), e.message, () => load(true)));
      }
      return false;
    }
  }
  function draw(d) {
    const k = d.kpis;
    K.products.set(fmt(k.products), t("activeItems")); K.qty.set(fmt(k.total_qty), t("available"));
    K.crit.set(fmt(k.critical), `${k.warning} ${t("inWarning")}`, k.critical ? "danger" : "success");
    K.small.set(fmt(d.small), d.small ? t("transferNeeded") : t("levelsOk"), d.small ? "warning" : "success");
    K.area.set(fmt(k.area), k.area ? t("waitUse") : t("noArea")); K.today.set(fmt(k.moves_today), t("todayOps"));
    K.use.set(fmt(k.used_30), `30 ${t("d30").replace(/\d+\s*/, "")} · ${k.machines_30} ${t("machinesN")}`);
    todo.replaceChildren(...(d.todo.length ? d.todo.map(x => h("button", { class: "todo " + x.tone, type: "button", disabled: !x.allowed,
      onclick: () => go(x.href), text: `${x.n}  ${tr(x.text)}  ›` })) : [h("div", { class: "muted", text: t("noTodo") })]));
    crit.replaceChildren(...(d.critical.length ? d.critical.map(c => h("div", { class: "li" }, h("div", { class: "main" },
      h("a", { href: "#/product/" + c.product_id }, h("b", { text: c.name })), h("div", { class: "muted small", text: `${c.code} · ${tr(c.wh_name)} · ${fmt(c.qty)} / min ${fmt(c.min)} ${tr(c.unit)}` }),
      h("div", { class: "prog" }, h("i", { style: `width:${Math.max(2, Math.min(100, c.qty / Math.max(c.min * 2, 1) * 100))}%;background:var(--${tone(c.status)})` }))),
      pill(c.status, tone(c.status)))) : [h("div", { class: "muted", text: t("allOk") })]));
    trl.replaceChildren(...(d.transfers.length ? d.transfers.map(g => h("div", { class: "li" }, h("div", { class: "main" }, h("b", { text: g.name }),
      h("div", { class: "muted small", text: `${t("inSmall")} ${fmt(g.current)} / ${t("target")} ${fmt(g.max)} · ${t("inMain")} ${fmt(g.main_qty)}` })),
      can("operate") && g.qty > 0 ? linkBtn(`${fmt(g.qty)} ${tr(g.unit)} ${t("pull")}`, "truck", "#/operations/transfer/" + g.product_id) : g.qty === 0 ? pill(t("notInMain"), "danger") : null))
      : [h("div", { class: "muted", text: t("trOk") })]));
    rec.replaceChildren(...(d.recent.length ? d.recent.map(m => h("div", { class: "li" }, h("span", { class: "tone-" + (META.moveTone[m.type] || "muted"), text: "●" }),
      h("div", { class: "main" }, h("div", {}, h("b", { text: tr(m.type_label) }), ` · ${fmt(m.qty)} ${tr(m.unit)} ${m.name}`),
        h("div", { class: "muted small", text: `${m.user || "sistem"} · ${[m.from, m.to].filter(x => x && x !== "—").join(" → ")} · ${dts(m.ts)}` }))))
      : [h("div", { class: "muted", text: t("noMoves") })]));
    trendBox.replaceChildren(barChart(d.trend)); donut.replaceChildren(donutChart(d.cats));
    topBox.replaceChildren(hbars(d.top)); whBox.replaceChildren(hbars(d.whs.map(([n, v]) => [tr(n), v])));
    heatBox.replaceChildren(heatGrid(d.heat));
    deadBox.replaceChildren(...(d.dead.length ? d.dead.map(x => h("div", { class: "li" }, h("div", { class: "main" }, h("b", { text: x.name }), h("div", { class: "muted small", text: x.code })),
      pill(`${x.idle > 3000 ? t("neverMoved") : x.idle + " " + t("idleDays")} · ${fmt(x.qty)} ${tr(x.unit)}`, "warning"))) : [h("div", { class: "muted", text: t("noDead") })]));
  }
  live(load);
  await load();
};
function barChart(tr_) {
  const W = 800, H = 200, pad = 24, n = tr_.labels.length, max = Math.max(1, ...tr_.in, ...tr_.out);
  const s = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, class: "chart", preserveAspectRatio: "none" });
  const bw = Math.max(1, (W - pad) / n / 2.6);
  const series = [[t("inL"), tr_.in, "--chart1"], [t("outL"), tr_.out, "--chart0"]];
  tr_.labels.forEach((l, i) => {
    const x = pad + i * (W - pad) / n;
    series.forEach(([name, values, col], j) => {
      const v = values[i];
      const hh = (H - pad) * v / max, r = svgEl("rect", { x: x + j * (bw + 1), y: H - pad - hh, width: bw, height: hh, rx: 2, fill: `var(${col}, var(--primary))` });
      const ti = svgEl("title", {}); ti.textContent = `${name} · ${day(l)}: ${fmt(v)}`; r.append(ti); s.append(r);
    });
    if (i % Math.ceil(n / 12) === 0) { const tx = svgEl("text", { x, y: H - 6, "font-size": 11, fill: "var(--muted)" }); tx.textContent = l.slice(8, 10) + "." + l.slice(5, 7); s.append(tx); }
  });
  return h("div", {}, h("div", { class: "trend-key" }, series.map(([name, values, col]) =>
    h("span", {}, h("i", { class: "sw", style: `background:var(${col})` }), `${name} (${fmt(values.reduce((a, b) => a + b, 0))})`))), s);
}
function donutChart(rows) {
  const tot = rows.reduce((a, [, v]) => a + v, 0) || 1, cols = ["--chart0", "--chart1", "--chart2", "--chart3", "--chart4", "--chart5", "--chart6"];
  const s = svgEl("svg", { viewBox: "0 0 120 120", width: 150, height: 150 });
  let a0 = -Math.PI / 2;
  const top = rows.slice(0, 6), rest = rows.slice(6).reduce((a, [, v]) => a + v, 0);
  const parts = rest ? [...top, ["…", rest]] : top;
  parts.forEach(([n, v], i) => {
    const a1 = a0 + 2 * Math.PI * v / tot, large = a1 - a0 > Math.PI ? 1 : 0;
    const p = (r, a) => `${60 + r * Math.cos(a)} ${60 + r * Math.sin(a)}`;
    const pct = Math.round(v / tot * 100);
    const slice = svgEl("path", { d: `M ${p(56, a0)} A 56 56 0 ${large} 1 ${p(56, a1)} L ${p(36, a1)} A 36 36 0 ${large} 0 ${p(36, a0)} Z`, fill: `var(${cols[i % 7]})` });
    const title = svgEl("title", {}); title.textContent = `${tr(n)}: ${fmt(v)} (${pct}%)`; slice.append(title);
    s.append(slice);
    a0 = a1;
  });
  return h("div", { class: "donut" }, s, h("div", { class: "list" }, parts.map(([n, v], i) => h("div", { class: "li small", title: `${tr(n)}: ${fmt(v)} (${Math.round(v / tot * 100)}%)` },
    h("i", { class: "sw", style: `background:var(${cols[i % 7]})` }), h("span", { class: "main", text: tr(n) }), h("b", { text: fmt(v) })))));
}
function hbars(rows) {
  const max = Math.max(1, ...rows.map(r => r[1]));
  return h("div", { class: "list" }, rows.map(([n, v]) => h("div", { class: "hbar", title: `${n} — ${fmt(v)}` }, h("span", { class: "nm", text: n }),
    h("div", {}, h("div", { class: "b", style: `width:${Math.max(2, v / max * 100)}%` })), h("span", { class: "n", text: fmt(v) }))));
}
function heatGrid(d) {
  if (!d.rows.length) return h("div", { class: "muted", text: "—" });
  const max = Math.max(1, ...d.cells.map(c => c.qty)), cell = {}; d.cells.forEach(c => (cell[c.row + "|" + c.bay] = c));
  const g = h("div", { class: "heat", style: `grid-template-columns: 24px repeat(${d.bays.length}, minmax(14px, 1fr))` });
  g.append(h("div"), ...d.bays.map(b => h("div", { text: b })));
  d.rows.forEach(r => { g.append(h("div", { text: r }), ...d.bays.map(b => { const c = cell[r + "|" + b];
    return h("div", { title: c ? `${r}${b}: ${fmt(c.qty)} · ${c.items}` : "", style: c ? `background: color-mix(in srgb, var(--primary) ${Math.round(10 + 80 * c.qty / max)}%, var(--surface2))` : "" }); })); });
  return g;
}

// ================================================================ Stok
ROUTES.part_quantities = async root => {
  const state = rememberList(root, "part_quantities");
  const savedScroll = state.scroll || 0;
  let page = state.page || 0, revision = 0, loaded = false;
  const search = srch(t("partSearch"));
  search.input.value = state.q || "";
  search.input.setAttribute("aria-label", t("partSearch"));
  search.classList.add("part-quantities-search");
  search.input.addEventListener("input", debounce(resetPage, 130));
  const warehouse = sel([["all", t("partAll")]], "all", { onchange: resetPage });
  const sort = sel([["name", t("partByName")]], "name", { onchange: resetPage });
  const allCategories = ["", t("partAllCategories")], allBrands = ["", t("partAllBrands")];
  const category = sel([allCategories], "", { onchange: resetPage });
  const brand = sel([allBrands], "", { onchange: resetPage });
  const photoStatus = sel([["", t("partAnyPhoto")]], "", { onchange: resetPage });
  const minMain = inp("number", "", { min: 0, max: 1e12, step: 0.001, placeholder: "0", onchange: resetPage });
  const minSmall = inp("number", "", { min: 0, max: 1e12, step: 0.001, placeholder: "0", onchange: resetPage });
  const grid = h("div", { class: "part-quantities-grid", tabindex: "-1" });
  const photoRatios = { auto: 1.8, small: 2.6, medium: 1.55, large: 1.15 };
  const columnOptions = [["0", t("partAutoColumns")], ...Array.from({ length: 6 }, (_, i) => [String(i + 1), String(i + 1)])];
  const photoOptions = [["auto", t("partPhotoAuto")], ["small", t("partPhotoSmall")],
    ["medium", t("partPhotoMedium")], ["large", t("partPhotoLarge")]];
  const viewChoice = (opts, key) => {
    let value;
    try { value = localStorage.getItem(key); } catch (e) { /* storage unavailable */ }
    const control = sel(opts, opts.some(([id]) => id === value) ? value : opts[0][0]);
    control.addEventListener("change", () => {
      try { localStorage.setItem(key, control.value); } catch (e) { /* storage unavailable */ }
      updateView();
    });
    return control;
  };
  const columns = viewChoice(columnOptions, "wms-part-columns");
  const photoSize = viewChoice(photoOptions, "wms-part-photo-size");
  const cardFields = [["photo", "photo", true], ["sku", "stockCode", true], ["ifs", "ifsL", true],
    ["brand", "brand", false], ["model", "modelL", false], ["category", "category", false],
    ["main", "ana", true], ["small", "kucuk", true]];
  const defaultFields = cardFields.filter(([, , show]) => show).map(([key]) => key);
  let visibleFields = new Set(defaultFields), lastResult;
  try {
    const saved = JSON.parse(localStorage.getItem("wms-part-card-fields"));
    if (Array.isArray(saved)) visibleFields = new Set(saved);
  } catch (e) { /* storage unavailable */ }
  const fields = h("details", { class: "part-card-fields" },
    h("summary", { class: "btn", text: t("partFields") }),
    h("div", { class: "part-card-options" }, ...cardFields.map(([key, title]) => h("label", {},
      h("input", { type: "checkbox", checked: visibleFields.has(key), onchange: event => {
        if (event.target.checked) visibleFields.add(key);
        else visibleFields.delete(key);
        try { localStorage.setItem("wms-part-card-fields", JSON.stringify([...visibleFields])); } catch (e) { /* storage unavailable */ }
        if (lastResult) draw(lastResult);
      } }), t(title)))));
  function updateView() {
    grid.style.setProperty("--part-columns", Number(columns.value) || 99);
    grid.style.setProperty("--part-photo-ratio", photoRatios[photoSize.value]);
  }
  updateView();
  const feedback = h("div", { hidden: true });
  const count = h("span", { class: "muted", role: "status" });
  const pageButton = (full, short, icon, offset) => {
    const control = btn(h("span", {}, h("span", { class: "part-page-full", text: t(full) }),
      h("span", { class: "part-page-short", text: tr(short) })), icon, "", () => turn(offset));
    control.setAttribute("aria-label", t(full));
    return control;
  };
  const prev = pageButton("partPrev", "Önceki", "chevrons-left", -1);
  const next = pageButton("partNext", "Sonraki", "chevrons-right", 1);
  const footer = h("div", { class: "part-quantities-footer", hidden: true }, count, h("div", { class: "bar" }, prev, next));
  function resetPage() {
    root.scrollTop = 0;
    return load(0);
  }

  async function turn(delta) {
    if (await load(page + delta)) {
      grid.focus({ preventScroll: true });
      root.scrollTop = 0;
    }
  }

  function syncOptions(select, options) {
    const value = select.value;
    const items = options.map(([key, label]) => [String(key), label]);
    if (!items.some(([key]) => key === value)) items.push([value, select.selectedOptions[0].text]);
    if (items.length === select.length && items.every(([key, label], i) => select.options[i].value === key && select.options[i].text === label)) return;
    select.replaceChildren(...items.map(([key, label]) => h("option", { value: key, text: label })));
    select.value = value;
  }

  function draw(result) {
    lastResult = result;
    const { rows, total, page_size: pageSize, filters } = result;
    state.page = page = result.page;
    syncOptions(warehouse, filters.warehouse);
    syncOptions(sort, filters.sort);
    syncOptions(photoStatus, filters.photo);
    syncOptions(category, [allCategories, ...result.categories]);
    syncOptions(brand, [allBrands, ...result.brands.map(value => [value, value])]);
    const start = page * pageSize, end = start + rows.length;
    const focusId = grid.contains(document.activeElement) && document.activeElement.dataset.part;
    grid.replaceChildren(...(rows.length ? rows.map(partCard)
      : [h("p", { class: "muted part-empty", text: t("noMatchingParts") })]));
    if (focusId) (grid.querySelector(`[data-part="${focusId}"]`) || grid).focus({ preventScroll: true });
    const range = total ? `${fmt(start + 1)}–${fmt(end)} / ${fmt(total)}` : fmt(0);
    count.textContent = `${range} ${t("records")}`;
    footer.hidden = false;
    prev.disabled = page === 0;
    next.disabled = end >= total;
  }

  function partCard(part) {
    const photo = h("div", { class: "part-card-photo" }, ic("box"));
    const slots = part.photo_slots;
    if (visibleFields.has("photo") && slots.length) {
      let index = 0;
      const url = () => "/api/photo?" + new URLSearchParams({ id: part.id, slot: slots[index] });
      photo.append(h("img", { src: url(), loading: "lazy", decoding: "async", alt: "", onerror: event => {
        const img = event.currentTarget;
        if (++index < slots.length) img.src = url();
        else img.remove();
      } }));
    }
    const quantity = (name, value) => h("div", { class: value > 0 ? "in-stock" : "" },
      h("dt", { text: name }), h("dd", { text: fmt(value) }));
    const research = productSearchUrl(part);
    const codes = [visibleFields.has("sku") && (part.sku || "—"),
      visibleFields.has("ifs") && (part.ifs_code ? `IFS ${ifsCell(part).t}` : t("ifsYok"))].filter(Boolean).join(" · ");
    const details = [
      ["brand", "brand", part.brand],
      ["model", "modelL", part.model],
      ["category", "category", part.category]
    ].filter(([key]) => visibleFields.has(key));
    const counts = [["main", "ana", part.main_qty], ["small", "kucuk", part.small_qty]]
      .filter(([key]) => visibleFields.has(key));
    return h("article", { class: "part-card" }, visibleFields.has("photo") ? photo : null,
      h("h2", {}, h("button", { type: "button", class: "part-name", "data-part": part.id, text: part.name || "—",
        title: part.name, onclick: () => productInfo(part.id) })),
      codes || research ? h("div", { class: "part-card-id" },
        codes ? h("span", { class: "muted part-card-code", text: codes, title: codes }) : null,
        research ? productSearchLink(research, true) : null) : null,
      details.length ? h("div", { class: "part-card-details" }, ...details.map(([, title, value]) =>
        h("div", {}, h("span", { class: "muted", text: t(title) }), h("span", { text: value || "—" })))) : null,
      counts.length ? h("dl", {}, ...counts.map(([, name, value]) => quantity(t(name), value))) : null);
  }

  async function load(targetPage = page, restore = false) {
    const current = ++revision;
    if (!minMain.reportValidity() || !minSmall.reportValidity()) return false;
    const filters = { q: search.input.value, warehouse: warehouse.value, sort: sort.value, category: category.value,
      brand: brand.value, photo: photoStatus.value, min_main: minMain.value, min_small: minSmall.value };
    Object.assign(state, filters);
    state.page = targetPage;
    state.labels = Object.fromEntries(Object.entries({ warehouse, sort, category, brand, photo: photoStatus })
      .map(([key, control]) => [key, control.selectedOptions[0]?.text]));
    try {
      const result = await rd("part_stock_catalog", { ...filters, page: targetPage });
      if (current !== revision || !root.isConnected) return false;
      draw(result);
      loaded = true;
      feedback.hidden = true;
      if (restore) root.scrollTop = savedScroll;
      return true;
    } catch (error) {
      if (current === revision && root.isConnected) {
        feedback.hidden = false;
        feedback.replaceChildren(retryState(t(loaded ? "partStale" : "pageUnavailable"), error.message, () => load(targetPage)));
      }
      return false;
    }
  }

  const field = (key, control) => h("label", {}, h("span", { text: t(key) }), control);
  const view = h("details", { class: "part-display", open: !matchMedia("(max-width: 640px)").matches },
    h("summary", { class: "btn" }, ic("sliders"), tr("Görünüm")),
    h("div", { class: "part-view-controls" }, field("partColumns", columns), field("partPhotoSize", photoSize), fields));
  header(root, "part_quantities", [view]).classList.add("part-quantities-header");
  const advanced = h("div", { id: "part-advanced", class: "part-filter-fields", hidden: true },
    field("partCategory", category), field("partBrand", brand), field("partPhoto", photoStatus),
    field("partMinMain", minMain), field("partMinSmall", minSmall));
  const toggle = btn(t("partAdvanced"), "sliders", "", () => {
    if (!advanced.hidden && (!minMain.reportValidity() || !minSmall.reportValidity())) return;
    advanced.hidden = !advanced.hidden;
    toggle.setAttribute("aria-expanded", String(!advanced.hidden));
  });
  toggle.setAttribute("aria-expanded", "false");
  toggle.setAttribute("aria-controls", advanced.id);
  const activeFilterCount = h("span", { class: "part-filter-count", hidden: true });
  toggle.append(activeFilterCount);
  function updateFilterCount() {
    const active = [category.value, brand.value, photoStatus.value].filter(Boolean).length
      + [minMain.value, minSmall.value].filter(value => Number(value) > 0).length;
    activeFilterCount.hidden = !active;
    activeFilterCount.textContent = active ? String(active) : "";
  }
  advanced.addEventListener("change", updateFilterCount);
  const reset = btn(t("partReset"), "refresh", "ghost", () => {
    for (const control of [search.input, category, brand, photoStatus, minMain, minSmall]) control.value = "";
    warehouse.value = "all";
    sort.value = "name";
    updateFilterCount();
    resetPage();
  });
  const filters = h("div", { class: "part-filters" }, h("div", { class: "part-filter-row" }, search,
    field("partWarehouse", warehouse), field("partSort", sort), h("div", { class: "bar part-filter-actions" }, toggle, reset)), advanced);
  root.append(filters, feedback, footer, grid);
  for (const [key, control] of Object.entries({ warehouse, sort, category, brand, photo: photoStatus })) {
    if (state[key] === undefined || state[key] === control.value) continue;
    if (!Array.from(control.options).some(option => option.value === state[key]))
      control.append(h("option", { value: state[key], text: state.labels?.[key] || state[key] }));
    control.value = state[key];
  }
  minMain.value = state.min_main || "";
  minSmall.value = state.min_small || "";
  updateFilterCount();
  live(load);
  await load(page, true);
};

ROUTES.stock = (root, query = "") => {
  const state = rememberList(root, "stock/" + query);
  const savedScroll = state.scroll || 0;
  let wh = state.wh || "", q = state.q ?? query, loadedFilter, loadedSummary = "";
  let sequence = 0, stockCurrent = false, copyRows = new Map();
  const xl = linkBtn(h("span", { text: t("excelOut") }), "download", "/api/x/stock", "stock-export");
  xl.title = t("excelOut");
  xl.setAttribute("aria-label", xl.title);
  const info = h("span", { class: "muted" });
  const feedback = h("div", { hidden: true });
  const warehouseNames = { ANA: t("ana"), KUCUK: t("kucuk"), EKIPMAN: t("ekipman") };
  const canCorrect = can("stock_correct");
  const copy = btn(tr("Satırı kopyala"), "copy", "", async () => {
    const key = tb.selected()[0], row = copyRows.get(key);
    if (!stockCurrent || !row) return;
    try {
      const text = [row.sku, row.ifs, row.name, row.location, row.batch, fmt(row.qty), tr(row.unit)]
        .map(value => String(value ?? "").replace(/[\t\r\n]+/g, " ")).join("\t");
      await navigator.clipboard.writeText(text);
      toast(tr("Satır kopyalandı"), "ok");
    } catch (error) { fail(error); }
  });
  copy.disabled = true;
  const tb = table([{ t: t("place"), b: 1 }, { t: t("stockWarehouse") }, { t: t("typeCol") }, { t: t("stockCode"), b: 1 },
    { t: t("ifsL") },
    { t: t("product"), wrap: 1 },
    { t: t("qty"), n: 1, b: 1 }, { t: t("unit") }, { t: t("lot") }, { t: t("brand") }, { t: t("maker") }, { t: t("category") },
    ...(canCorrect ? [{ t: "" }] : [])], [],
    { select: "single", empty: t("emptyStockFilter"), onOpen: k => productInfo(k.split("|")[0]),
      onSelect: keys => { copy.disabled = !stockCurrent || !copyRows.has(keys[0]); },
      batchSize: matchMedia("(max-width: 640px)").matches ? 30 : undefined,
      sort: state.sort, desc: state.desc, onSort: (column, asc) => Object.assign(state, { sort: column, desc: !asc }),
      visibleRows: state.visibleRows, onMore: count => { state.visibleRows = count; } });
  tb.el.classList.add("stock-results");
  live(() => load());                  // data saved elsewhere: reload
  const load = async (restore = false) => {
    if (!root.isConnected) return false;
    const revision = ++sequence, filters = { q, wh };
    const filterKey = JSON.stringify(filters);
    const changed = !restore && loadedFilter !== filterKey;
    Object.assign(state, filters);
    reset.hidden = !q.trim() && !wh;
    if (changed) state.visibleRows = 0;
    stockCurrent = false;
    copy.disabled = true;
    xl.removeAttribute("href");
    feedback.hidden = true;
    if (changed) {
      info.textContent = t("loading");
      tb.el.inert = true;
    }
    let d;
    try { d = await rd("stock_rows", filters); }
    catch (error) {
      if (revision !== sequence || !root.isConnected) return false;
      const showLast = loadedFilter === filterKey;
      feedback.replaceChildren(retryState(t(showLast ? "stockStale" : "pageUnavailable"), error.message, load));
      feedback.hidden = false; tb.el.hidden = !showLast; tb.el.inert = false;
      info.textContent = showLast ? loadedSummary : "";
      tb.el.querySelectorAll(".stock-action-cell button").forEach(button => { button.disabled = true; });
      return false;
    }
    if (revision !== sequence || !root.isConnected) return false;
    stockCurrent = true;
    tb.el.hidden = false;
    tb.el.inert = false;
    xl.href = "/api/x/stock?" + new URLSearchParams(filters);
    const totals = new Map();
    if (d.rows.length === d.count) for (const r of d.rows) totals.set(r.unit, (totals.get(r.unit) || 0) + r.qty);
    const detail = [...totals].map(([unit, quantity]) => `${fmt(quantity)} ${tr(unit)}`);
    info.textContent = d.rows.length < d.count ? `${fmt(d.rows.length)} / ${fmt(d.count)} ${t("records")} · ${t("exportIncludesAll")}`
      : [`${fmt(d.count)} ${t("records")}`, ...detail.slice(0, 3)].join(" · ") + (detail.length > 3 ? " …" : "");
    info.title = detail.join("\n");
    loadedFilter = filterKey;
    loadedSummary = info.textContent;
    copyRows = new Map();
    tb.setRows(d.rows.map(r => {
      const eligible = r.wh === "ANA" && ["NORMAL", "GIRIS"].includes(r.kind) || r.location === "KUCUK:STOK";
      const unit = tr(r.unit);
      const key = `${r.product_id}|${r.location}|${r.batch || ""}`;
      copyRows.set(key, r);
      return { key, cells: [
        { t: r.location, cls: "stock-address-cell" + (r.wh === "KUCUK" ? " stock-secondary-cell" : "") },
        { v: warehouseNames[r.wh] || tr(r.wh), cls: "stock-warehouse-cell",
          node: () => h("span", { class: "warehouse-badge", "data-warehouse": r.wh, text: warehouseNames[r.wh] || tr(r.wh) }) },
        { t: tr(r.kind_name), cls: "stock-secondary-cell" },
        { t: r.sku, cls: "stock-secondary-cell" },
        { t: r.ifs, cls: "stock-secondary-cell stock-ifs-cell" },
        { v: r.name, cls: "stock-product-cell", node: () => h("button", { type: "button", class: "stock-product-link",
          onclick: e => { if (e.detail < 2) productInfo(r.product_id); } },
          h("span", { text: r.name }), h("small", { class: "stock-mobile-only", text: [r.sku, r.ifs && `IFS ${r.ifs}`].filter(Boolean).join(" · ") })) },
        { v: r.qty, cls: "stock-quantity-cell",
          node: () => h("span", {}, fmt(r.qty), h("small", { class: "stock-mobile-only", text: " " + unit })) },
        { t: unit, cls: "stock-secondary-cell" }, { t: r.batch || "—", cls: "stock-lot-cell" },
        { ...clip(r.brand), cls: "ell stock-secondary-cell" }, { ...clip(modelOf(r)), cls: "ell stock-secondary-cell" },
        { t: tr(r.category) || "—", cls: "stock-secondary-cell" },
        ...(canCorrect ? [{ cls: "stock-action-cell" + (eligible ? "" : " stock-secondary-cell"),
          node: eligible ? () => {
            const control = btn(tr("Stok düzelt"), "edit", "ghost", () => {
              if (stockCurrent) stockCorrection(r.product_id, { location: r.location, batch: r.batch }, load);
            });
            control.disabled = !stockCurrent;
            return control;
          } : null }] : [])
      ] };
    }), true, changed);
    copy.disabled = !copyRows.has(tb.selected()[0]);
    if (restore) root.scrollTop = savedScroll;
    return true;
  };
  const search = srch(t("stockSearch"), v => { q = v; load(); });
  search.input.setAttribute("aria-label", t("stockSearch"));
  search.input.value = q;
  header(root, "stock", [copy, xl]).classList.add("stock-header");
  const warehouses = seg([["", t("all")], ...Object.entries(warehouseNames)], wh, v => { wh = v; load(); });
  warehouses.classList.add("stock-warehouses");
  warehouses.setAttribute("role", "group");
  warehouses.setAttribute("aria-label", t("stockWarehouses"));
  const reset = btn(t("resetFilters"), "x", "ghost", () => {
    q = wh = warehouses.value = search.input.value = ""; warehouses.redraw(); load();
  });
  info.setAttribute("role", "status");
  root.append(h("div", { class: "bar stock-filters" }, search, warehouses, h("div", { class: "bar stock-filter-meta" }, info, reset)),
    card(null, null, null, feedback, tb.el));
  root.lastChild.classList.add("fill");
  return load(true);
};

// ================================================================ İşlemler (4 adım, masaüstündeki form + sağ liste + ürün bilgisi)
const OPS = { receive: ["g1", "receive", "whenReceive"], putaway: ["g2", "putaway", "whenPutaway"], transfer: ["g3", "transfer", "whenTransfer"],
  area_out: ["g4", "areaOut", "whenAreaOut"], issue: ["g4", "issue", "whenIssue"], area_close: ["g4", "areaClose", "whenClose"] };
const GROUP_OPS = { g1: ["receive"], g2: ["putaway"], g3: ["transfer"], g4: ["area_out", "issue", "area_close"] };
ROUTES.area_ops = (root, op, preset) =>
  ROUTES.operations(root, GROUP_OPS.g4.includes(op) ? op : "area_out", preset, true);
ROUTES.operations = async (root, op = "receive", preset, areaPage = false) => {
  const hasAreaPage = ME.nav.some(n => n.key === "area_ops");
  const addrOn = !!(ME.hosted || {}).addr_transfer;     // Address transfer: a tab here, not a menu page
  if (op === "addr" && !addrOn) op = "receive";
  if (op !== "addr" && !OPS[op]) op = "receive";
  const grp = op === "addr" ? "addr" : OPS[op][0];
  const badge = SHELL ? SHELL.badges.operations : 0;
  const heading = header(root, areaPage ? "area_ops" : "operations");
  if (areaPage) heading.classList.add("area-heading");
  const steps = n => [...Object.keys(GROUP_OPS).filter(g => g !== "g4" || !hasAreaPage)
    .map(g => [g, t(g) + (g === "g2" && n ? ` · ${n}` : "")]),
    ...(addrOn ? [["addr", tr("Adres transferi")]] : [])];
  const grpSeg = seg(steps(badge), grp, g => go("#/operations/" + (g === "addr" ? "addr" : GROUP_OPS[g][0])), true);
  grpSeg.setAttribute("aria-label", t("op"));
  if (!areaPage) STEP_BADGE = n => grpSeg.redraw(steps(n));   // Putaway count follows the shell badge
  if (op === "addr") { root.append(h("div", { class: "operation-steps" }, grpSeg)); return addrTransfer(root, false); }
  root.append(h("div", { class: areaPage ? "operation-steps area-steps" : "operation-steps" }, areaPage ? null : grpSeg,
    GROUP_OPS[grp].length > 1 ? seg(GROUP_OPS[grp].map(o => [o, t(areaPage && o === "area_close" ? "areaReturnShort" : OPS[o][1])]), op,
      o => go("#/" + (areaPage ? "area_ops" : "operations") + "/" + o)) : null));
  const left = h("div", { class: "card operation-form" }), side = h("div", { class: "col" }), infoCard = card(t("productInfo"), null, []);
  const infoHint = op === "transfer" ? tr("QR okutun veya ürün seçin; ürünün stok, parti ve kural bilgileri burada görünür.") : t("chooseProduct");
  const infoBody = h("div", { class: "muted", text: infoHint }); infoCard.append(infoBody);
  const fieldContext = op === "area_out"
    ? responsiveDetails(t("fieldDetails"), "area-context", infoCard, side)
    : h("div", { class: "col" }, side, infoCard);
  root.append(h("div", { class: op === "transfer" ? "row ops-transfer" : "row" },
    h("div", { class: "w3 col" }, left), h("div", { class: "w2 col" }, fieldContext)));
  const out = h("div");
  left.append(h("div", { class: "hd" }, h("div", { class: "tt" }, h("b", { text: t(OPS[op][1]) }), h("div", { class: "sub", text: t(OPS[op][2]) }))));
  let infoVersion = 0;
  const showInfo = async pid => {
    const version = ++infoVersion;
    if (!pid) { infoBody.className = "muted"; return infoBody.replaceChildren(infoHint); }
    const d = await api("product?id=" + pid).catch(() => null); if (!d || version !== infoVersion) return;
    const p = d.product;
    infoBody.className = "";
    put(infoBody, h("div", { class: "prod" }, d.photo ? h("img", { src: `/api/photo?id=${p.id}`, alt: "" }) : null, h("div", {},
      h("h3", { text: p.sku }), h("b", { text: p.name }), h("div", { class: "muted small", text: `${p.brand} ${modelOf(p)} · ${tr(p.category || "Kategorisiz")} · ${t("unitW")} ${tr(p.unit)}` }))),
      d.tech.length ? h("div", { class: "small" }, h("b", { text: t("techInfo") + ": " }), d.tech.map(([a, b]) => `${a}: ${b}`).join(" · ")) : null,
      h("div", { class: "small" }, h("b", { text: `${t("available")}: ${fmt(d.totals.ANA + d.totals.KUCUK)} ${tr(p.unit)}` }), ` · ${t("area").toLowerCase()} ${fmt(d.totals.area)}`),
      h("b", { class: "small", text: `${t("place")} · ${t("lot")}` }),
      h("table", { class: "kv small" }, h("tbody", {}, d.stock.slice(0, 8).map(r => h("tr", {}, h("td", { text: r.location }), h("td", { text: r.batch_label || t("noLot") }), h("td", { class: "n", text: `${fmt(r.qty)} ${tr(p.unit)}` }))))),
      d.machines.length ? h("div", { class: "small" }, h("b", { text: t("machines") + ": " }), d.machines.slice(0, 6).join(", ")) : null,
      h("div", { class: "small" }, h("b", { text: t("definedShelves") + ": " }), [...(d.addresses.ANA || []), ...(d.addresses.KUCUK || [])].join(", ") || "—"),
      d.last_move ? h("div", { class: "muted small", text: `${t("lastMove")}: ${dt(d.last_move)}` }) : null);
  };
  const done = (r, extra, onUndo) => out.replaceChildren(msg("ok", "✓ " + t("saved") + ": " + r.text, r.movement_id ? btn(t("undo"), "undo", "", async e => {
    e.currentTarget.disabled = true; try { const x = await api("undo", { movement_id: r.movement_id }); out.replaceChildren(msg("info", x.text)); refreshShell(); onUndo?.(); } catch (er) { fail(er); }
  }) : null), extra || "");
  if (op === "receive") return opReceive(left, side, out, showInfo, done, preset);
  if (op === "putaway") return opPutaway(left, side, out, showInfo, done, preset);
  return opField(op, left, side, out, showInfo, done, preset);
};
function numRows(rows) {                             // the desktop's numbered form rows: "1 · Ürün"
  let n = 0;
  return form(rows.filter(Boolean).map(([l, f]) => [l === null ? null : `${++n} · ${l}`, f]));
}
function responsiveDetails(title, cls, ...body) {
  const breakpoint = matchMedia("(max-width: 900px)");
  const details = h("details", { class: "field-details " + cls, open: !breakpoint.matches },
    h("summary", { text: title }), h("div", { class: "col field-detail-body" }, ...body));
  const width = new ResizeObserver(() => {
    if (!details.isConnected) width.disconnect();
    else if (compact !== breakpoint.matches) {
      compact = breakpoint.matches;
      details.open = !compact;
    }
  });
  let compact = breakpoint.matches;
  width.observe(details);
  return details;
}
// Product field: a pick-only list (no typing — products are defined on the Products page), only the products valid for
// the operation, with where / how much. scope: receive | transfer | area_out | issue | area_close
const SCOPE = {
  receive: [p => true, p => ""],
  transfer: [p => p.ana + p.kucuk > 0, p => `rafta ${fmt(p.ana + p.kucuk)} ${tr(p.unit)}`],
  area_out: [p => p.kucuk > 0, p => `küçük depoda ${fmt(p.kucuk)} ${tr(p.unit)}`],
  issue: [p => p.area + p.ana + p.kucuk > 0, p => p.area ? `alanda ${fmt(p.area)} · depoda ${fmt(p.ana + p.kucuk)} ${tr(p.unit)}` : `depoda ${fmt(p.ana + p.kucuk)} ${tr(p.unit)}`],
  area_close: [p => p.area > 0, p => `alanda ${fmt(p.area)} ${tr(p.unit)}`],
};
function productCombo(scope, onPick) {
  if (matchMedia("(max-width: 640px)").matches) return mobileOperationProduct(scope, onPick);
  const [ok, where] = SCOPE[scope] || SCOPE.receive;
  const box = sel([]);
  let items = [];
  const label = p => `${[p.sku, modelOf(p)].filter(Boolean).join(" · ")} — ${p.name}` + (where(p) ? `   · ${where(p)}` : "");
  box.reload = async () => {
    const cur = box.value;
    items = (await api("products?limit=5000").catch(() => [])).filter(ok);
    box.replaceChildren(h("option", { value: "", text: items.length ? t("chooseProduct") : t("noProductHere"), disabled: true }),
      ...items.map(p => h("option", { value: String(p.id), text: label(p) })));
    box.value = items.some(p => String(p.id) === cur) ? cur : "";
  };
  box.addEventListener("change", () => { const p = items.find(x => String(x.id) === box.value); if (p) onPick(p); });
  box.setId = id => { box.value = items.some(p => p.id === id) ? String(id) : ""; };
  box.reload();
  return box;
}
const ST = {
 "sNeedProd": "Ürünü seçin: QR etiketini okutun veya listeden seçin.",
 "sNeedQty": "Miktar 0'dan büyük olmalı.",
 "sShelfDef": "Raf: {s} (tanımlı).",
 "sShelfNew": "Raf: {s} — kaydedince ürünün tanımlı rafı olur.",
 "sNeedShelf": "Ürünün rafı yok: Raf listesinden boş bir raf seçin (zorunlu).",
 "sExp": "Üretici SKT: {d} (partiye geçer).",
 "sRecv1": "{q} {p} → ANA:GIRIS (giriş alanı) girecek · bu kayıt için parti kodu şimdi verilir; etiketini basıp ürüne yapıştırın.",
 "sNeedLot": "Önce parti etiketini okutun veya yandaki listeden partiyi seçin. Parti kodu olmadan adresleme yapılmaz.",
 "sNeedTo": "Nereye konacağını seçin.",
 "sPut": "{frm} → {to}: {what} (parti {lot}) — partinin tamamı rafa yerleştirilecek; giriş alanından düşer.",
 "sNeedFrom": "Nereden alınacağını seçin.",
 "sSame": "{sku} zaten {to} adresinde; aynı adrese ikinci kez adreslenemez. Başka bir hedef adres seçin.",
 "sNeedMach": "Hangi makine / hat için kullanılacağını seçin — kullanım raporları bu bilgiyle hazırlanır.",
 "sBadMach": "'{m}' makine listesinde yok. Listeden seçin.",
 "sAreaMax": "Alanda yalnızca {have} var; daha fazlası girilemez.",
 "sAreaRest": "Alanda {rest} kalır.",
 "sAreaBack": "{frm} alanından {what} {wh} giriş alanına iade edilir.",
 "sAreaUse": "{frm} alanından {what} tüketildi sayılır, stoktan düşer.",
 "sTooMuch": "{frm} adresinde yalnızca {have} var{b}; {q} istendi.",
 "sLeft": "Kalan: {rest}.",
 "sBatch": "(parti {lot})",
 "sWhX": "depolar arası transfer ({dir})",
 "sAnaKucuk": "ana → küçük",
 "sKucukAna": "küçük → ana",
 "sAddr": "adres değişimi",
 "sTransfer": "{frm} → {to}: {what} taşınacak · {kind}, tek adımda.",
 "sIssue": "{frm} adresinden {what} depodan çıkacak (tüketim).",
 "sAreaOut": "{frm} adresinden {what} → {to} alanına verilecek; kullanılabilir stoktan düşer.",
 "sSplit": "Parti bölünür: {lot} partisinden {take} alınır (yeni alt parti kodu verilir, etiketini basın); {rest} {lot} partisiyle yerinde kalır."
};
Object.assign(L, ST);
const tf = (k, v = {}) => t(k).replace(/\{(\w+)\}/g, (_, n) => (v[n] ?? ""));
// The desktop's live summary under the form: blue = information missing, green = ready, red = not possible.
// The save button is enabled only when the operation can be saved (same as the desktop).
// check: the operation's parameters → the server adds the desktop's warnings (same rules: services/op_warnings.py);
// with warnings the box turns yellow and the button says "Uyarılara rağmen kaydet", like the desktop.
function summaryBox(saveBtn) {
  const el = h("div", { class: "msg info", role: "status" });
  const label = saveBtn ? [...saveBtn.childNodes].find(n => n.nodeType === 3) : null;
  const plain = label ? label.textContent : "";
  let token = 0;
  const show = (text, tone, extra) => {
    el.className = "msg " + { ok: "ok", need: "info", bad: "err", warn: "warn" }[tone];
    el.replaceChildren(h("b", { text: { ok: "✓", need: "•", bad: "✕", warn: "⚠" }[tone] + "  " }), text,
      ...(extra || []).map(x => h("div", { class: "warn-line" }, h("b", { text: "⚠  " }), x)));
    if (saveBtn) saveBtn.disabled = !(tone === "ok" || tone === "warn");
    if (label) label.textContent = tone === "warn" ? t("saveAnyway") : plain;
  };
  el.set = (text, tone, check) => {
    const mine = ++token;
    show(text, tone);
    if (!check || !(tone === "ok" || tone === "warn")) return;
    rd("op_warnings", check).then(r => {
      if (mine === token && r.warnings && r.warnings.length) show(text, "warn", r.warnings);
    }).catch(() => {});
  };
  return el;
}
L.saveAnyway = "Uyarılara rağmen kaydet";
L.eqAll = "Tümü"; L.eqPerson = "Kimde ne var"; L.eqPlace = "Nerede ne var"; L.eqCal = "Kalibrasyon";
L.eqSearch = "Kod, ad, seri no, model ara…"; L.eqList = "Ekipman listesi"; L.eqListSub = "Etiketi okutun ya da arayın";
L.eqCode = "Kod"; L.eqName = "Ekipman"; L.eqType = "Tür"; L.eqQty = "Adet"; L.eqWho = "Kimde"; L.eqWhere = "Nerede";
L.eqCalCol = "Kalibrasyon"; L.eqStatus = "Durum"; L.eqAllPeople = "Tüm kişiler"; L.eqAllPlaces = "Tüm yerler";
L.eqAllTypes = "Tüm türler"; L.eqScrap = "Hurdalar"; L.eqPick = "Soldan bir ekipman seçin"; L.eqDetail = "Ayrıntı";
L.eqDetailSub = "Bilgiler, fotoğraflar ve geçmiş"; L.eqHistory = "Geçmiş"; L.eqAcquired = "Alış / teslim";
L.eqCalLast = "Son kalibrasyon"; L.eqCalNext = "Sonraki kalibrasyon"; L.eqCert = "Sertifika no"; L.eqNote = "Not";
L.eqNone = "Ekipman yok — masaüstünde Ekipman sayfasından eklenir"; L.eqNoMatch = "Bu süzgece uyan ekipman yok";
L.eqSum = "{n} kayıt · {p} adet · {w} tanesi kişilerde"; L.eqBroken = "{n} arızalı / bakımda";
L.eqCalLate = "kalibrasyonu geçen {n}"; L.eqCalSoon = "kalibrasyonu yaklaşan {n}"; L.eqDaysPast = "{n} gün geçti";
L.eqDays = "{n} gün"; L.eqUser = "Kullanıcı"; L.eqWhen = "Tarih"; L.eqChange = "Değişiklik";
L.eqEditDesk = "Kayıtlar masaüstünde düzenlenir";
L.platePhoto = "Etiket fotoğrafı"; L.todayTitle = "Bugün yapılacaklar"; L.todaySub = "Size düşen işler — tıklayın, ilgili ekran açılır"; L.sarf = "Sarf"; L.catPreview = "Ürün formunda: {x}"; L.catDelQ = "'{x}' silinsin mi?"; L.suggTitle = "Küçük depoya transfer önerileri";
L.suggSub = "Küçük depo hedefinin altındakiler · Çek'e basınca form dolar, raf kendiliğinden seçilir";
L.suggLine = "Küçük depoda {cur} / hedef {max} · Ana depoda {main} {unit}"; L.pull = "çek"; L.noMain = "Ana depoda yok";
L.shelfSearch = "Raf ara (ör. A4, Z1-2)"; L.plate = "Etiket bilgileri (makinenin üzerindeki plakadan)";
L.pickProp = "özellik seçin"; L.asOnPlate = "Etiketteki gibi"; L.addProp = "Ekle";
function plateEditor(props, init) {             // nameplate rows: property from the list + value (list / number + unit / code)
  const rows = new Map(), meta = n => props.find(p => p.name === n) || { name: n, unit: null, values: [] };
  const pick = sel([["", "— " + t("pickProp") + " —"], ...props.map(p => [p.name, p.name])]);
  const adder = h("div", { class: "bar" }, pick, btn(t("addProp"), "plus", "", () => { add(pick.value); pick.value = ""; }));
  const box = h("div", { class: "col" }, adder);
  function add(name, val = "") {
    if (!name || rows.has(name)) return;
    const p = meta(name);
    const input = p.unit === null ? sel([["", "—"], ...[...new Set([...p.values, ...(val ? [val] : [])])].map(v => [v, v])], val)
      : p.unit === "#" ? inp("text", val, { placeholder: t("asOnPlate") })
      : inp("number", val ? String(parseFloat(String(val).replace(",", "."))) : "", { step: "any", min: 0 });
    const row = h("div", { class: "bar" }, h("span", { text: name, style: "min-width:150px" }), input,
      p.unit && p.unit !== "#" ? h("span", { class: "muted", text: p.unit }) : null, btn("", "trash", "", () => { rows.delete(name); row.remove(); }));
    rows.set(name, { input, p });
    box.insertBefore(row, adder);
  }
  Object.entries(init || {}).forEach(([k, v]) => add(k, v));
  return { el: box, value: () => Object.fromEntries([...rows].map(([k, { input, p }]) => [k, input.value && p.unit && p.unit !== "#" ? input.value + " " + p.unit : input.value]).filter(([, v]) => v)) };
} L.deactQ = "Neden pasife alınıyor? Hareketi varsa pasife alınır (geçmiş korunur), hiç hareketi yoksa silinir.";
L.deactNote = "Diğer seçildiyse açıklama"; L.deactNeed = "Nedeni seçin (Diğer için açıklama yazın)";
const DEACT = ["Tedarikçi değişti", "Ürün değişti / yeni model geldi", "Üretimden kalktı, tedarik edilemiyor", "Muadil ürüne geçildi",
  "Makine kaldırıldı / artık kullanılmıyor", "Hatalı veya mükerrer kayıt", "Diğer"];
L.replaceGap = "Değişim aralığı"; L.nextReplace = "Sonraki değişim"; L.notPeriodic = "periyodik değil"; L.notSet = "Belirtilmedi";
L.everyDays = "her {n} gün"; L.daysLate = "{n} gün gecikti"; L.daysLeft = "{n} gün kaldı"; L.todayW = "bugün";
L.otherDays = "ya da gün sayısı yazın"; L.replaceQ = "Bu parça kaç günde bir değişmeli?";
L.reasonOpt = "Neden (isteğe bağlı)"; L.typeCol = "Tür"; L.stockSearch = "Stok kodu, IFS, ürün, parti veya adres ara…"; L.labelSearch = "Stok kodu, IFS, ürün, parti, adres veya ekipman ara…";
L.fieldDetails = "Ürün ayrıntıları ve stok listesi";
L.fieldOptions = "Elle ürün seç · parti ve alan";
L.fieldAvailable = "Küçük depoda kullanılabilir";
L.fieldFirstLot = "En eski parti";
L.fieldScanCode = "Stok kodu, IFS veya parti";
L.areaReturnShort = "Geri getir";
L.countProgress = "{done} / {total} satır sayıldı";
L.countReceived = "Sayım kaydedildi";
L.chooseAnotherShelf = "Başka raf seç";
L.waitSearch = "Ara: Stok kodu, ürün, parti, adres…";
L.waitingSub = "Her satır bir parti. Satıra tıklayın: parti seçilir, sonra rafı seçin. Partisiz satıra önce parti kodu verilir.";
L.definedShelf = "Tanımlı raf"; L.firstPutaway = "— ilk adresleme"; L.inReceiving = "girişte"; L.lots = "parti";
function withUnit(input, unit) {          // "2 adet" like the desktop spin box suffix
  const u_ = h("span", { class: "suffix", text: unit || "" });
  const box = h("div", { class: "unitbox" }, input, u_);
  box.setUnit = x => (u_.textContent = x);
  return box;
}
function addMonthsIso(months) {
  const d = new Date();
  d.setMonth(d.getMonth() + months);
  return iso(d);
}
function qtyStepper(qtyInput, unitBox, getMax, onUpdate) {
  const step = delta => {
    const cur = Number(qtyInput.value) || 0;
    const max = getMax ? getMax() : 0;
    let next = Math.max(0, Number((cur + delta).toFixed(3)));
    if (max > 0 && delta > 0 && next > max) next = max;
    qtyInput.value = next;
    onUpdate?.();
  };
  const maxBtn = btn(t("all"), null, "", () => {
    const max = getMax ? getMax() : 0;
    if (max > 0) { qtyInput.value = Number(max.toFixed(3)); onUpdate?.(); }
  });
  maxBtn.hidden = true;
  const pills = h("div", { class: "quick-pills" },
    ...[-1, 1, 5, 10].map(d => btn(d < 0 ? "−1" : "+" + d, null, "", () => step(d))),
    maxBtn);
  const el = h("div", { class: "qty-stepper" }, unitBox, pills);
  el.sync = () => {
    const max = getMax ? getMax() : 0;
    maxBtn.hidden = !(max > 0);
    if (max > 0) maxBtn.textContent = `${t("all")} (${fmt(max)})`;
  };
  return el;
}
function rememberRecentProduct(p) {
  if (!p || !p.id || !p.sku) return;
  try {
    const cur = JSON.parse(sessionStorage.getItem("wms-recent-prods") || "[]");
    const next = [{ id: p.id, sku: p.sku, name: p.name || "" }, ...cur.filter(x => x.id !== p.id)].slice(0, 5);
    sessionStorage.setItem("wms-recent-prods", JSON.stringify(next));
  } catch (e) { /* storage unavailable */ }
}
function recentChipsBar(onPick) {
  const box = h("div", { class: "recent-chips", hidden: true });
  box.draw = () => {
    let list = [];
    try { list = JSON.parse(sessionStorage.getItem("wms-recent-prods") || "[]"); } catch (e) { list = []; }
    box.hidden = !list.length;
    box.replaceChildren(...(list.length ? [h("span", { class: "muted small", text: tr("Son ürünler:") }),
      ...list.map(p => btn(p.sku, null, "chip-btn", () => onPick(p), `${p.sku} — ${p.name}`))] : []));
  };
  box.draw();
  return box;
}

function receiveDocumentDialog(initial, remember, onApply, onBatchDone) {
  let data = { pages: [], rows: [], unmatched: [], doc_ref: "", doc_hash: "", duplicate: null, ...initial };
  let items = [], reading = false, savingBatch = false, batchCommitted = false, bulkBtn;

  const file = inp("file", "", { accept: ".xlsx,.csv,.tsv,.pdf,.jpg,.jpeg,.png,.webp,image/*", hidden: true });
  const chooseFile = btn(tr("Belge seç…"), "upload", "primary", () => file.click());
  const aiBtn = btn(tr("Gemini’de aç"), "search", "", () => runAi());
  const pasteBtn = btn(tr("Tablo / yanıt yapıştır"), "copy", "", () => {
    pasteBox.hidden = !pasteBox.hidden;
    if (!pasteBox.hidden) pasteArea.focus();
  });

  const pasteArea = h("textarea", {
    rows: 5,
    placeholder: tr("Excel / PDF tablosunu veya Gemini JSON yanıtını buraya yapıştırın…"),
  });
  const pastePrompt = "Bu fatura / paket listesi / irsaliye görsellerindeki TÜM malzeme kalemlerini çıkar ve SADECE geçerli JSON dön: "
    + '{"doc_ref":"","items":[{"code":"","ifs":"","name":"","qty":1,"unit":"adet","page":1}]}';
  const geminiLink = h("a", { class: "btn", href: "https://gemini.google.com/", target: "_blank",
    rel: "noopener noreferrer", text: tr("Gemini’de aç") });
  const copyPrompt = async () => {
    try {
      await navigator.clipboard.writeText(data.ai_prompt || pastePrompt);
      toast(tr("Yapay zeka istemi panoya kopyalandı."), "ok");
    } catch (e) {
      toast(tr("Panoya kopyalanamadı."), "err");
      promptText.hidden = false;
      promptText.value = data.ai_prompt || pastePrompt;
      promptText.focus();
      promptText.select();
    }
  };
  const copyPromptBtn = btn(tr("AI istemini kopyala"), "copy", "", copyPrompt);
  const promptText = h("textarea", { readonly: true, rows: 4, hidden: true,
    "aria-label": tr("AI istemi") });
  const parsePasteBtn = btn(tr("Tabloyu çözümle"), "check", "primary", async () => {
    if (reading || !pasteArea.value.trim()) return;
    reading = true; syncControls();
    status.textContent = tr("Tablo çözümleniyor…");
    try {
      const result = await api("w/receive_document", { pasted: pasteArea.value, doc_hash: data.doc_hash });
      if (!modal.box.isConnected) return;
      applyResult({ ...result, pages: data.pages?.length ? data.pages : result.pages,
        doc_ref: result.doc_ref || docRef.value.trim() });
      pasteBox.hidden = true;
      pasteArea.value = "";
    } catch (e) { status.textContent = e.message; }
    finally { reading = false; syncControls(); }
  });
  const pasteBox = h("div", { class: "card receipt-doc-paste", hidden: true },
    h("div", { class: "muted small", text: tr("API anahtarı olmadan: belge fotoğrafını Gemini'ye yükleyip istemi gönderin veya Excel satırlarını doğrudan yapıştırın.") }),
    promptText,
    pasteArea,
    h("div", { class: "bar" }, geminiLink, copyPromptBtn, parsePasteBtn),
  );

  const whSel = sel([["ANA", t("ana")], ["KUCUK", t("kucuk")]], "ANA");
  const docRef = inp("text", data.doc_ref || "", { placeholder: tr("İsteğe bağlı") });
  docRef.addEventListener("input", () => syncControls());
  const dupBanner = h("div", { hidden: true });
  const selectAllBtn = btn(tr("Tümünü seç"), null, "", () => {
    for (const it of items) { if (it.id && Number(it.qty) > 0) it.checked = true; }
    drawRows();
  });
  const selectNoneBtn = btn(tr("Hiçbiri"), null, "", () => {
    for (const it of items) it.checked = false;
    drawRows();
  });
  const addRowBtn = btn(tr("Belgeye satır ekle…"), "plus", "", () => editDraft(null));
  const summaryPill = h("span", { class: "muted small" });
  const unmatchedNotice = h("div", { class: "receipt-doc-notice", role: "status", hidden: true });
  const qtyNotice = h("span", { role: "status" });
  const qtyReview = h("div", { class: "receipt-doc-notice bar", hidden: true }, qtyNotice,
    btn(tr("İlk eksik miktara git"), "edit", "sm", () =>
      rowsEl.querySelector(".receipt-doc-qty[aria-invalid='true']")?.focus()));

  const page = sel([], "", { "aria-label": tr("Belge sayfası") });
  const image = h("img", { class: "receipt-document-image", alt: tr("Belge önizlemesi"), hidden: true });
  const text = h("pre", { class: "receipt-document-text" });
  const transcript = h("details", { hidden: true }, h("summary", { text: tr("Okunan metin") }), text);
  const warning = h("div", { class: "muted small" });
  const previewCol = h("div", { class: "col receipt-document-preview" }, page, image, warning, transcript);
  const rowsEl = h("div", { class: "receipt-document-rows" });
  const reviewGrid = h("div", { class: "receipt-document-review" }, previewCol, h("div", { class: "col" }, rowsEl));
  reviewGrid.dataset.view = "rows";
  const viewToggle = seg([["rows", tr("Belge satırları")], ["preview", tr("Belge önizlemesi")]], "rows",
    value => { reviewGrid.dataset.view = value; }, true);
  viewToggle.classList.add("receipt-review-switch");
  viewToggle.setAttribute("aria-label", tr("Belge görünümü"));
  const status = h("div", { class: "muted small", role: "status" });

  function buildItems(res) {
    if (Array.isArray(res.draft_rows)) return res.draft_rows.map(r => ({ ...r }));
    const list = [];
    for (const r of (res.rows || [])) {
      list.push({
        checked: r.qty != null && Number(r.qty) > 0,
        id: r.id, sku: r.sku || "", name: r.name || "", unit: r.unit || "adet",
        decimals: r.decimals ?? 0, qty: r.qty ?? "",
        match_kind: r.match_kind || "", doc_code: r.doc_code || "", doc_ifs: r.doc_ifs || "",
        doc_name: r.doc_name || "", doc_unit: r.doc_unit || "", doc_qty: r.doc_qty, match_issue: r.match_issue,
        page: r.page || 1, line: r.line || "",
      });
    }
    for (const u of (res.unmatched || [])) {
      list.push({
        checked: false, id: null, sku: "", name: "", unit: u.unit || "adet",
        decimals: u.decimals ?? 0,
        qty: u.qty ?? "", match_kind: "", match_issue: u.match_issue || "", doc_code: u.doc_code || "", doc_ifs: u.doc_ifs || "",
        doc_name: u.doc_name || "", doc_unit: u.doc_unit || "", doc_qty: u.doc_qty,
        page: u.page || 1, line: u.line || "",
      });
    }
    return list;
  }

  function validSelected() {
    return items.filter(it => it.checked && it.id && validQuantity(it));
  }

  function validQuantity(it) {
    const qty = Number(it.qty);
    return qty > 0 && qty <= 1e7 && (it.decimals > 0 || Number.isInteger(qty));
  }

  function isDuplicateBlocked() {
    const dup = data.duplicate;
    if (!dup) return false;
    if (dup.reason === "file") return true;
    if (dup.reason === "items") return !docRef.value.trim();
    if (dup.reason === "doc_ref") {
      const norm = v => String(v || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
      const orig = norm(dup.doc_ref);
      return !!(orig && norm(docRef.value) === orig);
    }
    return true;
  }

  function syncControls() {
    const busy = reading || savingBatch;
    const blocked = isDuplicateBlocked();
    if (data.duplicate && blocked) {
      dupBanner.hidden = false;
      dupBanner.replaceChildren(msg("err", data.duplicate.message || tr("Bu belge daha önce mal kabul edilmiş.")));
    } else {
      dupBanner.hidden = true;
      dupBanner.replaceChildren();
    }
    file.disabled = chooseFile.disabled = pasteBtn.disabled = parsePasteBtn.disabled = busy;
    addRowBtn.disabled = busy || !(data.pages?.length || data.rows?.length || data.unmatched?.length);
    aiBtn.disabled = busy || !(data.pages || []).some(p => p.image);
    const chosen = validSelected();
    const matchedCount = items.filter(it => it.id).length;
    const unmatchedCount = items.length - matchedCount;
    unmatchedNotice.hidden = unmatchedCount === 0;
    unmatchedNotice.textContent = !unmatchedCount ? "" : tr(can("catalog")
      ? "Katalogda bulunmayan {} kalem var. Satırı seçip mevcut ürünle eşleştirin veya yeni ürün oluşturun."
      : "Katalogda bulunmayan {} kalem var. Mevcut ürünle eşleştirin veya yöneticinize bildirin.").replace("{}", unmatchedCount);
    const needsQuantity = items.filter(it => it.id && !validQuantity(it)).length;
    qtyReview.hidden = !needsQuantity;
    qtyNotice.textContent = needsQuantity
      ? tr("{} eşleşen kalem için miktarı belgeden kontrol edip girin.").replace("{}", needsQuantity) : "";
    const totalQty = chosen.reduce((a, b) => a + (Number(b.qty) || 0), 0);
    if (items.length) {
      summaryPill.textContent = `${matchedCount} ${tr("eşleşti")} · ${unmatchedCount} ${tr("eşleşmedi")} · ${chosen.length} ${tr("seçili")} (${fmt(totalQty)})`;
    } else {
      summaryPill.textContent = "";
    }
    if (bulkBtn) {
      bulkBtn.disabled = busy || blocked || !chosen.length;
      const label = chosen.length
        ? `${tr("Seçilenleri toplu mal kabul yap")} (${chosen.length})`
        : tr("Seçilenleri toplu mal kabul yap");
      bulkBtn.replaceChildren(ic("check"), label);
    }
  }

  function showPage() {
    const active = (data.pages || [])[Number(page.value) - 1];
    const hasImg = !!(active && active.image);
    const hasText = !!(active && active.text);
    image.hidden = !hasImg;
    transcript.hidden = !hasText;
    if (hasImg) image.src = "data:image/jpeg;base64," + active.image;
    else image.removeAttribute("src");
    text.textContent = active?.text || "";
    warning.textContent = tr(active?.warning || "");
    const hasPreview = (data.pages || []).some(p => p.image || p.text || p.warning);
    previewCol.hidden = !hasPreview;
    viewToggle.hidden = !hasPreview;
    if (!hasPreview) {
      viewToggle.value = reviewGrid.dataset.view = "rows";
      viewToggle.redraw();
    }
    reviewGrid.classList.toggle("receipt-doc-single", !hasPreview);
  }
  page.addEventListener("change", showPage);

  function editDraft(previous) {
    if (reading || savingBatch) return;
    const row = previous || {};
    const name = inp("text", row.doc_name || "", { maxlength: 240 });
    const code = inp("text", row.doc_code || "", { maxlength: 120 });
    const ifs = inp("text", row.doc_ifs || "", { maxlength: 40, placeholder: "1-03-15-00000-01350" });
    const qty = inp("text", row.qty || row.doc_qty || "", { maxlength: 14, inputmode: "decimal" });
    const value = row.doc_unit || row.unit || "";
    const unit = sel([["", tr("Birim belirtilmemiş")],
      ...[...new Set([...(data.unit_choices || []), value])].filter(Boolean).map(u => [u, tr(u)])], value);
    const update = corrected => {
      const index = items.indexOf(previous);
      if (index < 0) items.push(corrected);
      else if (corrected) items[index] = corrected;
      else items.splice(index, 1);
      drawRows();
    };
    const body = h("div", { class: "col" },
      h("p", { class: "muted small", text: row.line || tr("Önizlemedeki belgeye bakarak satırı düzenleyin.") }),
      form([[tr("Belgedeki ürün adı"), name], [tr("Model / stok kodu"), code], [tr("IFS kodu"), ifs],
        [t("qty"), qty], [tr("Belgedeki birim"), unit]]));
    dialog(tr(previous ? "Satırı düzelt…" : "Belgeye satır ekle…"), body, [
      ...(previous ? [{ text: tr("Taslak satırını çıkar"), icon: "trash", cls: "",
        onclick: () => update(null) }] : []),
      { text: tr("Taslağa uygula"), icon: "check", onclick: async () => {
        const fields = { name: name.value.trim(), code: code.value.trim(), ifs: ifs.value.trim(),
          qty: qty.value.trim(), unit: unit.value };
        const sameIdentity = ["name", "code", "ifs"].every(key => fields[key] === (row["doc_" + key] || ""));
        if (sameIdentity && row.id) fields.product_id = row.id;
        const corrected = await api("w/receive_document_row", fields);
        update({ ...corrected, qty: corrected.qty ?? "", line: row.line || "",
          page: row.page || Number(page.value) || 1,
          checked: !!(row.checked && row.id === corrected.id && corrected.qty) });
      } },
    ]);
  }

  function drawRows() {
    const cards = items.map(it => {
      const cb = h("input", {
        type: "checkbox",
        checked: it.checked,
        disabled: !it.id,
        "aria-label": tr("Mal kabul için seç"),
      });
      cb.addEventListener("change", () => { it.checked = cb.checked; syncControls(); });

      const qInput = inp("number", it.qty, {
        min: it.decimals ? 0.001 : 1,
        max: 1e7,
        step: it.decimals ? "any" : 1,
        inputmode: "decimal",
        class: "receipt-doc-qty",
        "aria-label": [t("qty"), it.sku || it.doc_code || it.name].filter(Boolean).join(" · "),
      });
      const flagQuantity = () => {
        const missing = !!it.id && !validQuantity(it);
        qInput.setAttribute("aria-invalid", String(missing));
        qInput.placeholder = missing ? tr("Miktar gerekli") : "";
      };
      flagQuantity();
      qInput.addEventListener("input", () => {
        const wasMissing = !validQuantity(it);
        it.qty = qInput.value === "" ? "" : Number(qInput.value);
        if (it.id && wasMissing && validQuantity(it)) {
          it.checked = cb.checked = true;
        }
        flagQuantity();
        syncControls();
      });

      const docTitle = [it.doc_ifs, it.doc_code, it.doc_name].filter(Boolean).join(" · ") || it.line;
      const badge = it.id
        ? h("span", { class: "pill success", text: it.match_kind ? `${tr("Eşleşti")} · ${tr(it.match_kind)}` : tr("Eşleşti") })
        : h("span", { class: "pill warning", text: tr("Eşleşmedi") });

      const prodLabel = it.id
        ? h("div", { class: "receipt-doc-prod" }, h("strong", { text: `${it.sku} · ${it.name}` }),
          it.match_issue ? h("div", { class: "muted small", text: tr(it.match_issue) }) : null)
        : h("div", { class: "muted small", text: tr(it.match_issue || "Katalogda bulunamadı — ürün seçerek eşleştirin.") });

      const linkProduct = (p, kind) => {
        it.id = p.id;
        it.sku = p.sku || "";
        it.name = p.name || "";
        it.unit = p.unit || "adet";
        if (it.doc_unit && it.doc_unit !== it.unit) it.qty = "";
        it.decimals = ["adet", "kutu", "takım", "rulo", "paket", "çift"].includes(it.unit.toLowerCase()) ? 0 : 3;
        if (!validQuantity(it)) it.qty = "";
        it.match_kind = kind;
        it.match_issue = "";
        it.checked = Number(it.qty) > 0;
        drawRows();
      };
      const pickBtn = btn(it.id ? tr("Değiştir") : tr("Ürün seç"), "search", "sm", () =>
        pickProduct(p => linkProduct(p, "Manuel")));
      const newBtn = !it.id && can("catalog") ? btn(tr("Yeni ürün oluştur…"), "plus", "sm", () =>
        productEdit(null, { name: it.doc_name || it.doc_code || "", model: it.doc_code,
          unit: it.doc_unit || "adet", ifs: it.doc_ifs }, p => linkProduct(p, "Yeni ürün"))) : null;

      const toFormBtn = it.id ? btn(tr("Forma aktar"), null, "sm", async () => {
        if (isDuplicateBlocked()) { toast(data.duplicate.message || tr("Bu belge daha önce mal kabul edilmiş."), "err"); return; }
        const q = Number(it.qty);
        if (!validQuantity(it)) { toast(tr("Geçerli bir miktar girin."), "err"); return; }
        try {
          await onApply(it.id, q);
          modal.close();
        } catch (e) { status.textContent = e.message; }
      }) : null;

      const card = h("div", { class: "receipt-doc-item" + (it.id ? "" : " receipt-doc-unmatched") },
        h("div", { class: "receipt-doc-top" },
          cb,
          badge,
          h("span", { class: "muted small", text: `${tr("Sayfa")} ${it.page}` }),
          h("span", { class: "receipt-doc-source", text: docTitle }),
        ),
        prodLabel,
        h("div", { class: "receipt-doc-foot" },
          h("div", { class: "receipt-doc-qtybox" }, qInput, h("span", { class: "muted small", text: tr(it.unit || "adet") })),
          h("div", { class: "bar" }, btn(tr("Satırı düzelt…"), "edit", "sm", () => editDraft(it)),
            pickBtn, newBtn, toFormBtn),
        ),
      );
      card.addEventListener("click", () => {
        if ((data.pages || []).length >= it.page) {
          page.value = String(it.page);
          showPage();
        }
      });
      return card;
    });
    if (!cards.length && (data.pages || []).length) {
      cards.push(h("p", { class: "muted", text: tr("Belgede kayıtlı bir ürün kodu bulunamadı. Fotoğraf ise 'AI ile oku (Gemini)' deneyin.") }));
    } else if (!cards.length) {
      cards.push(h("p", { class: "muted", text: tr("Excel (.xlsx), CSV, PDF veya fatura/paket listesi fotoğrafı yükleyin.") }));
    }
    rowsEl.replaceChildren(...cards);
    syncControls();
  }

  function applyResult(result) {
    data = { pages: [], rows: [], unmatched: [], doc_ref: "", doc_hash: "", duplicate: null, ...result };
    aiBtn.replaceChildren(ic("search"), tr(data.ai_available ? "AI ile oku (Gemini)" : "Gemini’de aç"));
    geminiLink.href = data.ai_browser_url || "https://gemini.google.com/";
    remember(data);
    docRef.value = data.doc_ref || "";
    items = buildItems(data);
    page.replaceChildren(...(data.pages || []).map(p => h("option", { value: p.number, text: `${tr("Sayfa")} ${p.number}` })));
    page.hidden = (data.pages || []).length <= 1;
    status.textContent = "";
    showPage();
    drawRows();
  }

  async function runAi() {
    if (reading || !(data.pages || []).some(p => p.image)) return;
    if (!data.ai_available) {
      pasteBox.hidden = false;
      window.open(geminiLink.href, "_blank", "noopener,noreferrer");
      await copyPrompt();
      return;
    }
    reading = true; syncControls();
    status.textContent = tr("Google AI (Gemini) belgeyi okuyor…");
    try {
      const result = await api("w/receive_document", { mode: "ai", pages: data.pages });
      if (!modal.box.isConnected) return;
      applyResult(result);
    } catch (e) { status.textContent = e.message; }
    finally { reading = false; syncControls(); }
  }

  file.addEventListener("change", async () => {
    const choice = file.files[0];
    if (!choice || reading) return;
    if (choice.size > 16 * 1024 * 1024) {
      status.textContent = tr("16 MB veya daha küçük bir belge seçin.");
      return;
    }
    reading = true; syncControls();
    status.textContent = tr("Belge okunuyor…");
    try {
      const result = await api("w/receive_document", { file: await fileB64(choice), filename: choice.name });
      if (!modal.box.isConnected) return;
      applyResult(result);
    } catch (error) { status.textContent = error.message; }
    finally { reading = false; file.value = ""; syncControls(); }
  });

  const modal = dialog(tr("Mal kabul belgesi"), h("div", { class: "col" },
    h("div", { class: "receipt-source bar" }, chooseFile, file,
      h("span", { class: "muted small", text: tr("PDF, fotoğraf, Excel veya CSV") }),
      h("details", { class: "receipt-alternatives" },
        h("summary", { class: "btn ghost", text: tr("Diğer okuma seçenekleri") }),
        h("div", { class: "bar" }, aiBtn, pasteBtn))),
    pasteBox,
    h("div", { class: "receipt-doc-meta" },
      h("label", {}, h("span", { class: "muted small", text: tr("Depo") }), whSel),
      h("label", {}, h("span", { class: "muted small", text: tr("Belge / İrsaliye no") }), docRef)),
    h("div", { class: "bar receipt-doc-commands" },
      selectAllBtn,
      selectNoneBtn,
      addRowBtn,
      summaryPill,
    ),
    dupBanner,
    unmatchedNotice,
    qtyReview,
    status,
    viewToggle,
    reviewGrid,
  ), [{
    text: tr("Seçilenleri toplu mal kabul yap"),
    icon: "check",
    cls: "primary",
    onclick: async () => {
      const chosen = validSelected();
      if (!chosen.length || savingBatch || isDuplicateBlocked()) return false;
      if (data.doc_hash && chosen.length < items.length) {
        const prompt = tr("Belgede {} kalem var. Seçili {} kalem kaydedilirse belge işlenmiş sayılır.")
          .replace("{}", items.length).replace("{}", chosen.length);
        if (!await ask(prompt, tr("Seçili kalemleri kaydet"))) return false;
      }
      savingBatch = true; syncControls();
      status.textContent = tr("Toplu mal kabul kaydediliyor…");
      try {
        const res = await act("receive_batch", {
          wh: whSel.value,
          doc_ref: docRef.value.trim(),
          doc_hash: data.doc_hash || "",
          items: chosen.map(it => ({ product_id: it.id, qty: Number(it.qty) })),
        });
        batchCommitted = true;
        remember({ pages: [], rows: [], unmatched: [], doc_ref: "", doc_hash: "", duplicate: null });
        if (onBatchDone) onBatchDone(res);
      } catch (e) {
        status.textContent = e.message;
        savingBatch = false; syncControls();
        return false;
      }
      savingBatch = false;
    },
  }], true);
  modal.box.addEventListener("close", () => {
    if (!batchCommitted) remember({ ...data, doc_ref: docRef.value.trim(), draft_rows: items });
  });
  bulkBtn = modal.box.querySelector(".dlg-actions .btn:last-child");
  applyResult(data);
}

async function opReceive(left, side, out, showInfo, done) {
  let P = null, D = null;
  let documentReview = { pages: [], rows: [], unmatched: [], doc_ref: "" };
  const combo = productCombo("receive", p => look({ id: p.id }));
  const qty = inp("number", 1, { min: 0, step: "any" });
  const qtyBox = withUnit(qty, tr("adet"));
  const expSel = sel([["", t("noExpiry")], ["d", t("enterDate")]]), exp = inp("date", "", { hidden: true });
  const expQuick = h("div", { class: "quick-pills" }, ...[[6, "+6 ay"], [12, "+1 yıl"], [24, "+2 yıl"]].map(([m, lbl]) =>
    btn(tr(lbl), null, "", () => { expSel.value = "d"; exp.hidden = false; exp.value = addMonthsIso(m); sum(); })));
  const noExpiry = h("span", { class: "muted", text: t("expiryFree"), hidden: true });
  let lookupVersion = 0, previousId, saving = false;
  function resetExpiry() { expSel.value = ""; exp.value = ""; exp.hidden = true; }
  expSel.addEventListener("change", () => { exp.hidden = expSel.value !== "d"; if (!exp.hidden) exp.focus(); sum(); });
  const shelf = sel([]), dl = h("span"), shelfSel = sel([]), shelfNote = h("div", { class: "muted small" });
  shelfSel.disabled = true; shelf.hidden = true;
  let summary;
  const sum = () => {
    if (!P) return summary.set(tf("sNeedProd"), "need");
    const q = Number(qty.value) || 0, unit = tr(P.unit);
    if (q <= 0) return summary.set(tf("sNeedQty"), "need");
    if (P.whole && !Number.isInteger(q)) return summary.set(tr("Bu ürünün miktarını tam sayı olarak girin."), "bad");
    if (expSel.value === "d" && !exp.value) return summary.set(tr("SKT tarihini girin veya SKT yok seçeneğini seçin."), "need");
    const raf = D.defined.length ? " " + tf("sShelfDef", { s: D.defined.join(", ") }) : shelf.value.trim()
      ? " " + tf("sShelfNew", { s: shelf.value.trim().toUpperCase() }) : null;
    if (raf === null) return summary.set(tf("sNeedShelf"), "need");
    const skt = expSel.value === "d" && exp.value ? " " + tf("sExp", { d: day(exp.value) }) : "";
    const pr = `${P.sku} · ${P.name}`;
    const text = tf("sRecv1", { q: `${fmt(q)} ${unit}`, p: pr }) + skt + raf;
    const past = skt && exp.value < iso(new Date());
    summary.set(text + (past ? " · " + t("pastExpiry") : ""), past ? "warn" : "ok",
      { op: "receive", id: P.id, qty: q, expiry: expSel.value === "d" ? exp.value : "" });
    if (saving) save.disabled = true;
  };
  const qtyCtrl = qtyStepper(qty, qtyBox, null, sum);
  [qty, exp].forEach(x => x.addEventListener("input", sum)); shelf.addEventListener("change", sum);
  const recentBar = recentChipsBar(p => look({ id: p.id }));
  const save = btn(t("saveOp"), "check", "primary big", async () => {
    if (saving || !P) return;
    saving = true;
    save.disabled = true;
    try { const r = await act("receive", { product_id: P.id, wh: "ANA", qty: qty.value,
        expiry: expSel.value === "d" ? exp.value : "", shelf: D.defined.length ? "" : shelf.value });
      rememberRecentProduct(P); recentBar.draw();
      done(r, lotsBox(r.lots)); resetExpiry(); await look({ id: P.id }, false); } catch (e) { out.replaceChildren(msg("err", e.message)); }
    saving = false; sum();
  });
  summary = summaryBox(save);
  const look = async (q, clear = true) => {
    if (saving && clear) return;
    const revision = ++lookupVersion;
    if (clear) out.replaceChildren();
    P = null; sum();
    let result;
    try { result = await rd("receive_lookup", { ...q, wh: "ANA" }); }
    catch (e) { if (revision === lookupVersion) out.replaceChildren(msg("err", e.message)); return; }
    if (revision !== lookupVersion) return;
    D = result;
    P = D.product;
    if (P.id !== previousId || P.has_expiry === false) resetExpiry();
    previousId = P.id;
    noExpiry.hidden = P.has_expiry !== false;
    expSel.hidden = !noExpiry.hidden;
    expQuick.hidden = !noExpiry.hidden;
    combo.setId(P.id, P);
    qtyBox.setUnit(tr(P.unit)); qty.step = P.whole ? 1 : "any";
    if (D.defined.length) {
      shelfSel.replaceChildren(...D.defined.map(a => h("option", { value: a, text: a }))); shelfSel.hidden = false; shelf.hidden = true;
      shelfNote.textContent = t("shelfDefNote");
    } else {
      shelfSel.hidden = true; shelf.hidden = false;
      shelf.replaceChildren(h("option", { value: "", text: D.free.length ? "— " + t("choose") + " —" : t("noFreeShelf"), disabled: true }),
        ...D.free.map(f => h("option", { value: f, text: f })));
      shelf.value = D.free.includes(D.suggest) ? D.suggest : "";
      shelfNote.textContent = D.free.length ? t("shelfNew") : t("noFreeShelfNote");
    }
    showInfo(P.id); sum();
    return true;
  };
  sum();
  const documents = btn(tr("Fatura / Paket listesi yükle…"), "upload", "", () => receiveDocumentDialog(
    documentReview,
    result => { documentReview = result; },
    async (id, quantity) => {
      if (!await look({ id })) throw new Error(tr("Belge satırı forma aktarılamadı."));
      qty.value = quantity;
      sum();
    },
    res => {
      done(res, lotsBox(res.lots));
      if (P) look({ id: P.id }, false);
    },
  ));
  left.append(scanInput(t("scanRecv"), code => look({ code })), h("div", { class: "bar" }, documents), recentBar, numRows([[t("fProduct"), combo],
    [t("qty"), qtyCtrl], [t("fShelf"), h("div", {}, shelfSel, shelf, dl, shelfNote)],
    [t("fExpiry"), h("div", { class: "bar" }, expSel, exp, expQuick, noExpiry)]]),
    summary, out, h("div", { class: "operation-actions" }, save));
  side.remove();                                     // the desktop shows only the product info on the right here
}
async function opPutaway(left, side, out, showInfo, done, preset) {
  let D = null;
  let lookupVersion = 0, scanVersion = 0, sideVersion = 0, saving = false;
  const lotSel = sel([["", "— " + t("choose") + " —"]]), prodI = sel([]), fromI = sel([]), qtyI = inp("text", "", { readonly: true });
  prodI.disabled = true; fromI.disabled = true;
  const to = sel([["", "— " + t("choose") + " —"]]), note = h("div", { class: "muted small" });
  const save = btn(t("saveOp"), "check", "primary big", async () => {
    if (saving || !D || !to.value) return;
    saving = true;
    save.disabled = true;
    try { const r = await act("putaway", { lot: D.lot, to: to.value }); done(r); D = null; to.replaceChildren(h("option", { value: "", text: "— " + t("choose") + " —" }));
      prodI.replaceChildren(); fromI.replaceChildren(); qtyI.value = ""; await loadSide(); }
    catch (e) { out.replaceChildren(msg("err", e.message)); }
    finally { saving = false; sum(); }
  });
  const summary = summaryBox(save);
  const sum = () => {
    if (saving) return;
    if (!D) return summary.set(tf("sNeedLot"), "need");
    if (!to.value) return summary.set(tf("sNeedTo"), "need");
    summary.set(tf("sPut", { frm: D.from, to: to.value, what: `${fmt(D.qty)} ${tr(D.product.unit)} ${D.product.sku} · ${D.product.name}`, lot: D.lot }), "ok",
      { op: "putaway", id: D.product.id, qty: D.qty, src: D.from, dst: to.value, batch: D.lot });
  };
  to.addEventListener("change", sum);
  lotSel.addEventListener("change", () => look(lotSel.value));
  const look = async lot => {
    if (saving) {
      lotSel.value = D?.lot || "";
      return;
    }
    const version = ++lookupVersion;
    D = null;
    to.replaceChildren(h("option", { value: "", text: "— " + t("choose") + " —" }));
    prodI.replaceChildren(); fromI.replaceChildren(); qtyI.value = ""; note.textContent = "";
    showInfo(null); sum();
    out.replaceChildren();
    if (!lot) return;
    let data;
    try { data = await rd("putaway_lookup", { lot }); }
    catch (e) { if (version === lookupVersion) out.replaceChildren(msg("err", e.message)); return; }
    if (version !== lookupVersion) return;
    D = data;
    if (![...lotSel.options].some(o => o.value === D.lot)) lotSel.append(h("option", { value: D.lot, text: D.lot }));
    lotSel.value = D.lot;
    const same = rows.filter(r => r.product_id === D.product.id && r.location === D.from);
    const inRecv = same.reduce((a, r) => a + r.qty, 0) || D.qty, u_ = tr(D.product.unit);
    prodI.replaceChildren(h("option", { text: `${[D.product.sku, modelOf(D.product)].filter(Boolean).join(" · ")} — ${D.product.name}   · ${t("inReceiving")} ${fmt(inRecv)} ${u_}` }));
    fromI.replaceChildren(h("option", { text: `${D.from}   (${fmt(inRecv)} ${u_}` + (same.length > 1 ? ` · ${same.length} ${t("lots")})` : ")") }));
    qtyI.value = `${fmt(D.qty)} ${tr(D.product.unit)}`;
    to.replaceChildren(h("option", { value: "", text: "— " + t("choose") + " —" }), ...D.targets.map(a => h("option", { value: a, text: a })));
    if (D.targets.length === 1) to.value = D.targets[0];
    note.textContent = D.first ? t("firstShelf") : ""; showInfo(D.product.id); sum();
  };
  const lookOrSwitch = async code => {          // scan first: a lot not in receiving opens the step that fits
    if (saving) return;
    const version = ++scanVersion;
    look("");
    const lookup = lookupVersion;
    const w = await api(`lot_step?code=${encodeURIComponent(code)}&op=putaway`).catch(() => null);
    if (version !== scanVersion || lookup !== lookupVersion || saving || !left.isConnected) return;
    if (w && w.op && !w.fits) return go("#/operations/" + w.op + "/lot:" + encodeURIComponent(code));
    return look(code);
  };
  left.append(scanInput(t("scanLot"), lookOrSwitch), numRows([[t("fLot"), lotSel], [t("fProduct"), prodI], [t("fEntry"), fromI], [t("fToShelf"), h("div", {}, to, note)]]),
    summary, out, h("div", { class: "operation-actions" }, save));
  sum();
  const s = srch(t("waitSearch"));
  let rows = [];
  const tb = table([{ t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 }, { t: t("where") }, { t: t("lot") }, { t: t("qty"), n: 1 },
    { t: t("definedShelf") }], [],
    { select: "single", cap: 1, empty: t("noWaiting"), onSelect: ks => { const r = rows[ks[0]]; if (r && r.batch) look(r.batch); else if (r) showInfo(r.product_id); } });
  const give = btn(t("giveLot"), "tag", "", () => selRow(tb, async k => { const r = rows[k]; if (r.batch) return;
    try { const x = await act("assign_lot", { product_id: r.product_id, location: r.location }); await loadSide(); look(x.lot);
      if (can("labels")) labelsPdf({ lots: [{ product_id: r.product_id, batch: x.lot }] }).catch(fail); } catch (e) { fail(e); } }));
  const waitingStatus = h("div", { class: "muted small", role: "status" });
  const c = card(t("waiting"), t("waitingSub"), [], s, waitingStatus, tb.el, h("div", { class: "bar" }, give));
  side.append(c);
  live(() => loadSide());              // side list follows changes made elsewhere
  const drawWaiting = () => {
    const q = searchFold(s.input.value.trim());
    const visible = rows.map((r, i) => ({ i, r })).filter(({ r }) =>
      !q || searchFold(`${r.sku} ${r.name} ${r.batch} ${r.location}`).includes(q));
    c.querySelector(".hd b").textContent = `${t("waiting")} · ${visible.length}`;
    tb.setRows(visible
      .map(({ r, i }) => ({ key: i, cells: [r.sku, r.name, r.location, r.batch || t("noLot"), { t: `${fmt(r.qty)} ${tr(r.unit)}`, v: r.qty },
        r.shelves || t("firstPutaway")] })));
  };
  const loadSide = async () => {
    const version = ++sideVersion;
    let received;
    try { received = await rd("receiving"); }
    catch (e) {
      if (version === sideVersion) waitingStatus.textContent = e.message;
      return false;
    }
    if (version !== sideVersion) return false;
    const cur = lotSel.value;
    rows = received;
    waitingStatus.textContent = "";
    lotSel.replaceChildren(h("option", { value: "", text: "— " + t("choose") + " —" }),
      ...rows.filter(r => r.batch).map(r => h("option", { value: r.batch, text: `${r.batch}   (${fmt(r.qty)} ${tr(r.unit)})` })));
    if (rows.some(r => r.batch && r.batch === cur)) lotSel.value = cur;
    else if (D && !saving) await look("");
    drawWaiting();
    return true;
  };
  s.input.addEventListener("input", debounce(drawWaiting, 120));
  await loadSide();
  if (preset) look(preset);
}
function mountTransferShelves(side, onPick) {
  let wh = "ANA", version = 0, rows = [];
  const titleText = t("transferShelfStock");
  const content = h("div", { class: "transfer-shelf-results" });
  const search = srch(t("transferShelfSearch"), draw);
  search.input.setAttribute("aria-label", t("transferShelfSearch"));
  const cols = [{ t: tr("Adres") }, { t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 },
    { t: t("lot") }, { t: t("qty"), n: 1 }];
  const tb = table(cols, [], { select: "single", cap: 1, empty: t("noStock"),
    onSelect: keys => { if (keys.length) onPick(rows[keys[0]]); } });
  const tabs = seg([["ANA", tr("Ana depo")], ["KUCUK", tr("Küçük depo")]], wh, value => { wh = value; reload(); });
  const panel = card(titleText, t("transferShelfHelp"), [], tabs, search, content);
  panel.classList.add("transfer-shelf-card");
  side.append(panel);
  const title = panel.querySelector(".tt b");

  function draw() {
    const normalize = value => value.toLocaleLowerCase("tr").replace(/ı/g, "i")
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "");
    const words = normalize(search.input.value).trim().split(/\s+/);
    tb.setRows(rows.map((r, key) => ({ key, cells: [r.location, r.sku, r.name, r.batch_label || t("noLot"),
      { t: `${fmt(r.qty)} ${tr(r.unit)}`, v: r.qty }] }))
      .filter(row => {
        const hay = normalize(row.cells.slice(0, 4).join(" "));
        return words.every(word => hay.includes(word));
      }));
  }

  async function reload() {
    const request = ++version;
    title.textContent = titleText;
    content.replaceChildren(h("div", { class: "muted", text: t("loading") }));
    try {
      const result = await rd("transfer_shelves", { wh });
      if (request !== version) return;
      rows = result;
      title.textContent = rows.length ? `${titleText} · ${rows.length}` : titleText;
      draw();
      content.replaceChildren(tb.el);
    } catch (e) {
      if (request !== version) return;
      content.replaceChildren(msg("err", e.message, btn(t("retry"), null, "", reload)));
    }
  }
  return reload;
}

async function opField(op, left, side, out, showInfo, done, preset) {
  let P = null, SRC = [], opts = null;
  const area = op === "area_out";
  const draft = area ? formDraft("area-fields") : null;
  let restoring = false;
  let shownAreaPick = "";
  const picked = h("div", { class: "scan-product", hidden: true, "aria-live": "polite" });
  let areaOptions, areaQuantity;
  const edit = h("div", { class: "col field-edit" });
  const prodBtn = productCombo(op, p => byCode(p.sku));
  const from = sel([]), to = sel(op === "transfer" ? [["", t("choose")]] : []), batch = sel([["", t("autoLot")]]), qty = inp("number", 1, { min: 0, step: "any" });
  const qtyWithUnit = withUnit(qty, tr("adet"));
  const mach = sel([]), why = sel([]), ml = h("span");
  let summary, busy = false, reservationAck = "", scannedKey = "", scannedQty = 0;
  let lookupQueue = Promise.resolve(), pendingLookups = 0, targetVersion = 0;
  const locs = () => [...new Set(SRC.map(s => s.location))];
  const maxHere = () => SRC.filter(s_ => s_.location === from.value && (!batch.value || s_.batch === batch.value))
    .reduce((a, s_) => a + s_.qty, 0);
  let qtyCtrl;
  const fillLots = () => { const l = SRC.filter(s => s.location === from.value);
    batch.replaceChildren(h("option", { value: "", text: t("autoLot") }), ...l.map(s => h("option", { value: s.batch, text: `${s.batch || t("noLot")} · ${fmt(s.qty)}` })));
    if (op === "transfer") qty.value = l.reduce((a, s) => a + s.qty, 0);
    qtyCtrl?.sync(); };
  const fillTo = async () => {
    if (op === "issue" || !P) return;
    const version = ++targetVersion;
    to.replaceChildren();
    const list = await api(`targets?id=${P.id}&op=${op}&src=${encodeURIComponent(from.value)}`).catch(() => []);
    if (version !== targetVersion) return;
    to.replaceChildren(...(op === "transfer" ? [h("option", { value: "", text: "— " + t("choose") + " —" })] : []), ...list.map(x => h("option", { value: x, text: x })));
    if (op === "transfer" && list.length) to.value = list[0];   // the product's shelf in the other store / the suggested free shelf
  };
  from.addEventListener("change", async () => { fillLots(); const ready = fillTo(); sum(); await ready; sum(); });
  [to, batch, qty, mach].forEach(e => e.addEventListener("input", () => { qtyCtrl?.sync(); sum(); }));
  const sum = () => {
    if (busy || pendingLookups) return;
    if (writer?.locked()) { save.disabled = true; return; }
    if (area) displayAreaPick();
    if (P && draft && !restoring) draft.set({ sku: P.sku, src: from.value, dst: to.value, batch: batch.value, qty: qty.value });
    if (!P) return summary.set(tf("sNeedProd"), "need");
    if (!from.value) return summary.set(tf("sNeedFrom"), "need");
    if (op !== "issue" && !to.value) return summary.set(tf("sNeedTo"), "need");
    if (op === "transfer" && to.value === from.value) return summary.set(tf("sSame", { sku: P.sku, to: to.value }), "bad");
    if (op === "issue" && !mach.value.trim()) return summary.set(tf("sNeedMach"), "need");
    if (op === "issue" && opts && !opts.machines.some(m => m.toLocaleLowerCase(loc()) === mach.value.trim().toLocaleLowerCase(loc())))
      return summary.set(tf("sBadMach", { m: mach.value.trim() }), "bad");
    const unit = tr(P.unit), q = Number(qty.value) || 0;
    if (q <= 0) return summary.set(tf("sNeedQty"), "need");
    if (P.whole && !Number.isInteger(q)) return summary.set(tr("Bu ürünün miktarını tam sayı olarak girin."), "bad");
    const here = SRC.filter(s_ => s_.location === from.value && (!batch.value || s_.batch === batch.value));
    const have = here.reduce((a, s_) => a + s_.qty, 0), btxt = batch.value ? " " + tf("sBatch", { lot: batch.value }) : "";
    const fromArea = here.length && here[0].kind === "ALAN";
    if (fromArea) {
      if (q > have) return summary.set(tf("sAreaMax", { have: `${fmt(have)} ${unit}` }), "bad");
      const rest = q < have ? " " + tf("sAreaRest", { rest: `${fmt(have - q)} ${unit}` }) : "";
      const aw = `${fmt(q)} ${unit} ${P.sku}${btxt}`;
      return summary.set((op === "area_close" ? tf("sAreaBack", { frm: from.value, what: aw, wh: tr(to.value === "ANA" ? "Ana depo" : "Küçük depo") })
        : tf("sAreaUse", { frm: from.value, what: aw })) + rest, "ok",
        { op, id: P.id, qty: q, src: from.value, dst: to.value, batch: batch.value });
    }
    if (q > have) return summary.set(tf("sTooMuch", { frm: from.value, have: `${fmt(have)} ${unit}`, b: btxt, q: fmt(q) }), "bad");
    const left_ = " " + tf("sLeft", { rest: `${fmt(have - q)} ${unit}` }), what = `${fmt(q)} ${unit} ${P.sku} · ${P.name}${btxt}`;
    const kind = from.value.split(":")[0] !== to.value.split(":")[0] ? tf("sWhX", { dir: t(from.value.startsWith("ANA") ? "sAnaKucuk" : "sKucukAna") }) : t("sAddr");
    const v = { frm: from.value, to: to.value, what, kind };
    let split = "";
    if (op !== "issue") {                     // FIFO (or only the chosen lot): the lot taken partly is split
      let need = q;
      for (const s_ of here) { const take = Math.min(need, s_.qty); if (take <= 0) break;
        if (s_.batch && take < s_.qty) { split = " " + tf("sSplit", { lot: s_.batch, take: `${fmt(take)} ${unit}`, rest: `${fmt(s_.qty - take)} ${unit}` }); break; }
        need -= take; }
    }
    summary.set(tf({ transfer: "sTransfer", issue: "sIssue", area_out: "sAreaOut" }[op], v) + left_ + split, "ok",
      { op, id: P.id, qty: q, src: from.value, dst: to.value, batch: batch.value });
  };
  function displayAreaPick() {
    picked.hidden = areaQuantity.hidden = !P;
    if (!P) return;
    const unit = tr(P.unit), available = fmt(maxHere());
    const signature = JSON.stringify([P.id, available, batch.value, to.value]);
    if (signature === shownAreaPick) return;
    shownAreaPick = signature;
    put(picked, h("strong", { text: P.name }),
      h("small", { text: [P.ifs && "IFS " + P.ifs, P.sku].filter(Boolean).join(" · ") }),
      h("div", { class: "field-stock-meta" },
        h("span", {}, t("fieldAvailable"), h("b", { text: `${available} ${unit}` })),
        h("span", {}, t("lot"), h("b", { text: batch.value || t("fieldFirstLot") })),
        to.value ? h("span", {}, t("fArea"), h("b", { text: to.value })) : null));
  }
  const applyPick = async r => {
    P = r.product; SRC = r.sources; prodBtn.setId(P.id, P);
    from.replaceChildren(...locs().map(l => h("option", { value: l, text: `${l}   (${fmt(SRC.filter(s => s.location === l).reduce((a, s) => a + s.qty, 0))} ${tr(P.unit)})` })));
    if (r.location) from.value = r.location;
    fillLots();
    if (r.lot) batch.value = r.lot;
    const key = JSON.stringify([P.id, r.lot]);
    if (r.label_qty) {
      scannedQty = (scannedKey === key ? scannedQty : 0) + r.label_qty;
      scannedKey = key; qty.value = Number(scannedQty.toFixed(3));
    } else {
      scannedKey = "";
      if (r.lot) qty.value = SRC.find(s => s.location === from.value && s.batch === r.lot).qty;
    }
    qtyWithUnit.setUnit(tr(P.unit));
    qtyCtrl?.sync();
    await fillTo(); qty.step = P.whole ? 1 : "any"; showInfo(P.id);
  };
  const enqueuePick = load => {
    pendingLookups++; save.disabled = true;
    lookupQueue = lookupQueue.then(async () => {
      out.replaceChildren();
      try { await applyPick(await load()); }
      catch (e) {
        P = null; scannedKey = ""; prodBtn.setId(""); showInfo(null);
        if (op === "transfer") {
          targetVersion++;
          SRC = [];
          from.replaceChildren();
          to.replaceChildren(h("option", { value: "", text: t("choose") }));
          batch.replaceChildren(h("option", { value: "", text: t("autoLot") }));
          qty.value = 1;
          qtyWithUnit.setUnit(tr("adet"));
        }
        out.replaceChildren(msg("err", e.message));
      }
    }).finally(() => { pendingLookups--; sum(); });
    return lookupQueue;
  };
  const byCode = async (code, focusQty = false) => {                 // scan first: a lot the step cannot use opens the step that fits
    if (writer?.locked() || (area && busy)) return;
    const w = area ? null : await api(`lot_step?code=${encodeURIComponent(code)}&op=${op}`).catch(() => null);
    if (w && w.op && !w.fits && w.op !== op)
      return go("#/operations/" + w.op + "/" + (w.op === "putaway" ? encodeURIComponent(w.lot) : "lot:" + encodeURIComponent(code)));
    await enqueuePick(() => api("scan", { code, op }));
    if (area) {
      if (P) {
        if (focusQty) {
          qty.value = "";
          qty.focus({ preventScroll: true });
          qty.scrollIntoView({ block: "nearest" });
          qtyCtrl.sync();
          sum();
        }
      } else if (focusQty) scan.input.value = code;
    }
  };
  const finish = (r, active) => {
    draft.set(null);
    if (!active) return;
    if (P) { rememberRecentProduct(P); recentBar.draw(); }
    P = null; SRC = []; scannedKey = ""; scannedQty = 0;
    picked.hidden = true;
    prodBtn.setId("");
    from.replaceChildren(); to.replaceChildren(); batch.replaceChildren();
    qty.value = "";
    qtyCtrl.sync();
    showInfo(null);
    refreshShell(); loadSide();
    done(r, scanNext(scan), loadSide);
  };
  const writer = area ? pendingStockForm("op", "area-submit", finish, locked => {
    edit.inert = locked;
    areaOptions.inert = locked;
    save.disabled = locked;
    if (!locked) sum();
  }) : null;
  const save = btn(t(area ? "areaOut" : "saveOp"), "check", "primary big", async () => {
    if (!P || busy || pendingLookups || writer?.locked()) return;
    busy = true;
    save.disabled = true;
    try {
      const values = { op, product_id: P.id, qty: Number(qty.value), src: from.value, batch: batch.value, dst: to.value, machine: mach.value, reason: why.value };
      if (["area_out", "issue"].includes(op) && SRC.find(x => x.location === values.src)?.kind !== "ALAN") {
        const { warning } = await rd("issue_warning", { product_id: values.product_id, qty: values.qty });
        const key = JSON.stringify([values, warning]);
        if (warning && reservationAck !== key) {
          reservationAck = key;
          return out.replaceChildren(msg("warn", warning + " " + tr("Yine de vermek için düğmeye tekrar basın.")));
        }
      }
      reservationAck = "";
      if (writer) {
        await writer.send(values, `${P.sku} · ${P.name} · ${fmt(values.qty)} ${tr(P.unit)}`);
        return;
      }
      const r = await stockRequest("op", values);
      rememberRecentProduct(P); recentBar.draw();
      toast(r.text, "ok"); refreshShell(); const code = P.sku; P = null; await prodBtn.reload?.();
      await byCode(code); done(r, lotsBox(r.new_lots), transferShelves); loadSide(); }
    catch (e) { out.replaceChildren(msg("err", e.message)); }
    finally { busy = false; qtyCtrl?.sync(); sum(); }
  });
  summary = summaryBox(save);
  qtyCtrl = qtyStepper(qty, qtyWithUnit, maxHere, sum);
  const recentBar = recentChipsBar(p => byCode(p.sku));
  [to, batch, qty, mach, why].forEach(e_ => e_.addEventListener("change", () => { qtyCtrl?.sync(); sum(); }));
  const qtyLabel = { transfer: "fQtyMove", area_out: "fQtyGive", issue: "fQtyUse", area_close: "fQtyBack" }[op];
  const rows = [[t("fProduct"), prodBtn], [t(op === "area_close" ? "fEqArea" : "fFrom"), from],
    op !== "issue" ? [t({ transfer: "fTo", area_out: "fArea", area_close: "fRetWh" }[op]), to] : null, [t("fBatch"), batch], [t(qtyLabel), qtyCtrl]];
  if (op === "issue") { opts = await api("options"); mach.replaceChildren(h("option", { value: "", text: t("chooseMachine"), disabled: true }), ...opts.machines.map(m => h("option", { value: m, text: m }))); mach.value = "";
    why.replaceChildren(...opts.reasons.map(r => h("option", { value: r.value, text: r.label }))); rows.push([t("fMachine"), h("div", { class: "row" }, h("div", {}, mach, ml), why)]); }
  const scan = scanInput(t(area ? "fieldScanCode" : "scanAny"), code => byCode(code, area), area ? t("cameraScan") : t("camera"), !area);
  if (area) {
    left.classList.add("warehouse-task", "area-task");
    scan.classList.add("warehouse-scan");
    qty.id = "area-give-quantity";
    qty.setAttribute("aria-label", t("fQtyGive"));
    qty.setAttribute("enterkeyhint", "done");
    areaQuantity = h("div", { class: "warehouse-quantity", hidden: true },
      h("label", { for: qty.id, text: t("fQtyGive") }), qtyCtrl);
    areaOptions = responsiveDetails(t("fieldOptions"), "area-options", recentBar, numRows(rows.slice(0, -1)));
    qty.addEventListener("keydown", e => {
      if (e.key === "Enter" && !save.disabled) { e.preventDefault(); save.click(); }
    });
  }
  if (area) {
    edit.append(scan, picked, areaQuantity, h("div", { class: "area-quick-summary" }, summary));
    left.append(edit, out, writer.node, h("div", { class: "operation-actions" }, save), areaOptions);
  } else {
    edit.append(scan, recentBar, numRows(rows), summary);
    left.append(edit, out, h("div", { class: "operation-actions" }, save));
  }
  sum();
  writer?.draw();
  const transferShelves = op === "transfer" ? mountTransferShelves(side, async row => {
    await enqueuePick(() => rd("transfer_pick", { id: row.product_id, location: row.location, batch: row.batch }));
    if (P && !pendingLookups) to.focus();
  }) : null;
  live(() => loadSide());              // side list follows changes made elsewhere
  const suggBox = h("div");                       // transfer step: line-side store suggestions (only if any)
  if (op === "transfer") left.after(suggBox);
  const loadSugg = async () => {
    if (op !== "transfer") return;
    let list;
    try { list = await rd("transfer_suggestions"); }
    catch (error) {
      return suggBox.replaceChildren(retryState(t("suggTitle"), error.message, loadSugg));
    }
    if (!list.length) return suggBox.replaceChildren(card(t("suggTitle"), t("suggSub"), [],
      h("p", { class: "muted", text: tr("Küçük depo stok kurallarına göre şu anda transfer önerisi yok.") })));
    const pull = async g => {                       // fill the form: product, a main-store shelf, the suggested quantity
      await enqueuePick(async () => {
        const r = await api("scan", { code: g.sku, op });
        const ana = r.sources.find(x => x.location.startsWith("ANA:"));
        if (!ana) throw new Error(tr("Ürünün ana depo raflarında aktarılabilir stoğu yok. Girişteki ürünü önce rafa koyun."));
        r.location = ana.location; return r;
      });
      if (P?.id === g.product_id) { qty.value = Math.min(g.qty, maxHere()); qtyCtrl?.sync(); sum(); }
      left.scrollIntoView({ block: "start" });
    };
    suggBox.replaceChildren(card(`${t("suggTitle")} · ${list.length}`, t("suggSub"), [], h("div", { class: "list" },
      list.slice(0, 8).map(g => h("div", { class: "bar nowrap" },
        h("div", { class: "grow" }, h("b", { text: g.name }), h("div", { class: "muted small",
          text: tf("suggLine", { cur: fmt(g.current), max: fmt(g.max), main: fmt(g.main_qty), unit: tr(g.unit) }) })),
        g.status === "KRİTİK" ? h("span", { class: "bub tone-danger", text: tr("Kritik") }) : null,
        g.qty > 0 && can("operate") ? btn(`${fmt(g.qty)} ${tr(g.unit)} ${t("pull")}`, "truck", "", () => pull(g))
          : g.qty <= 0 ? h("span", { class: "tone-danger small", text: tr("Ana depo rafında yok") }) : null)))));
  };
  live(() => loadSugg()); loadSugg();
  const loadSide = async () => {
    if (transferShelves) return transferShelves();
    side.replaceChildren();
    if (op === "area_out") {
      const list = (await api("products?limit=5000").catch(() => [])).filter(p => p.kucuk > 0);
      const tb = table([{ t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 }, { t: t("main"), n: 1 }, { t: t("small"), n: 1 }],
        list.map(p => ({ key: p.sku, cells: [p.sku, p.name, { t: fmt(p.ana), v: p.ana }, { t: fmt(p.kucuk), v: p.kucuk }] })), { select: "single", cap: 1, onSelect: k => byCode(k[0]), empty: t("noSmallStock") });
      side.append(card(`${t("stockList")} · ${list.length}`, null, [], tb.el));
    } else if (op === "issue" || op === "area_close") {
      const list = await rd("area_items").catch(() => []);
      const tb = table([{ t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 }, { t: t("where") }, { t: t("qty"), n: 1 }],
        list.map(r => ({ key: r.sku, cells: [r.sku, r.name, r.location, { t: `${fmt(r.qty)} ${tr(r.unit)}`, v: r.qty }] })), { select: "single", cap: 1, onSelect: k => byCode(k[0]), empty: t("noAreaItems") });
      side.append(card(`${t("inArea")} · ${list.length}`, null, [], tb.el));
    }
  };
  const stored = draft?.get();
  if (stored && !preset && !writer.locked()) {
    restoring = true;
    await byCode(stored.batch || stored.sku);
    restoring = false;
    if (P) {
      if (stored.src && from.value !== stored.src) { from.value = stored.src; fillLots(); await fillTo(); }
      if (stored.batch) batch.value = stored.batch;
      if (stored.dst) to.value = stored.dst;
    }
    qty.value = stored.qty;
    qtyCtrl.sync();
    sum();
  }
  await loadSide();
  if (preset && String(preset).startsWith("lot:")) byCode(decodeURIComponent(String(preset).slice(4)));   // from another step
  else if (preset) { const d = await api("product?id=" + preset).catch(() => null); if (d) byCode(d.product.sku); }
}

// ================================================================ Etiketler
ROUTES.labels = async root => {
  let mode = "product", total = 0, listVersion = 0, previewVersion = 0, loading = false, printing = false;
  let items = new Map();
  const queries = new Map();
  let contentWrite = Promise.resolve(), contentSaving = 0;
  const tpls = await rd("label_templates");
  header(root, "labels");
  const modes = seg([["product", t("lProduct")], ["lots", t("lLots")], ["loc", t("lLoc")], ["equipment", t("lEquip")]], mode, v => {
    if (mode === v) return;
    queries.set(mode, s.input.value);
    mode = v;
    s.input.value = queries.get(mode) || "";
    mobileView("pick"); load(false);
  });
  modes.classList.add("label-modes");
  root.append(modes);
  const workspace = h("div", { class: "row fill label-workspace", "data-label-view": "pick" });
  const steps = seg([["pick", t("labelSelectStep")], ["print", t("labelPrintStep")]], "pick", mobileView);
  steps.classList.add("label-mobile-steps");
  root.append(steps);
  function mobileView(view) {
    workspace.dataset.labelView = view;
    steps.set(view);
  }
  const s = srch(t("labelSearch")), cnt = h("span", { class: "muted" });
  const warehouse = sel([["", t("labelAllStores")], ["ANA", t("ana")], ["KUCUK", t("kucuk")]], "", { "aria-label": t("wh") });
  const limitHint = h("p", { class: "muted small", hidden: true, text: t("labelNarrowSearch") });
  cnt.setAttribute("role", "status");
  const tb = table([{ t: "", wrap: 1 }], [], { select: "multi", toggleSelect: true, cap: 1, batchSize: 40, onSelect: refreshPreview });
  tb.el.classList.add("label-record-list");
  const grid = tb.el.querySelector("table");
  grid.setAttribute("role", "grid");
  grid.setAttribute("aria-multiselectable", "true");
  grid.setAttribute("aria-label", t("labelSelectStep"));
  tb.el.querySelector("thead").hidden = true;
  const tpl = sel(tpls.map(x => [x.name, `${x.name}`]), (tpls.find(x => x.current) || tpls[0] || {}).name);
  const qty = inp("number", "", { min: 0, step: "any" }), copies = inp("number", 1, { min: 1, max: 500, required: true }),
    skip = inp("number", 0, { min: 0, max: 99, required: true });
  const copyPills = h("div", { class: "quick-pills" }, ...[1, 2, 5, 10].map(n =>
    btn("×" + n, null, "", () => { copies.value = String(n); copies.dispatchEvent(new Event("input")); })));
  const copiesBox = h("div", { class: "qty-stepper" }, h("div", { class: "unitbox" }, copies), copyPills);
  const pic = h("div", { class: "lprev" }), payload = h("div", { class: "muted small" }), tinfo = h("b", { class: "small" });
  const rowKey = it => JSON.stringify([it.kind, it.sku, it.batch, it.location, it.full, it.title]);
  const label = it => {
    const heading = it.kind === "location" ? it.full : it.name;
    const details = it.kind === "location" ? [tr(it.location_kind)] : it.kind === "equipment"
      ? [it.title, it.cal ? `${t("labelCalibration")} ${it.cal}` : ""]
      : [it.ifs ? `IFS ${it.ifs}` : "", it.sku, it.kind === "product" ? it.maker : ""];
    if (it.kind === "lot") details.push(it.batch || t("noLot"), it.location.startsWith("KUCUK:") ? t("kucuk") : it.location);
    return h("div", { class: "label-record" },
      h("span", { class: "label-record-check", "aria-hidden": "true" }, ic("check")),
      h("div", { class: "label-record-copy" }, h("strong", { text: heading }),
        h("small", { text: details.filter(Boolean).join(" · ") })),
      it.kind === "lot" ? h("span", { class: "label-record-qty", text: `${fmt(it.qty)} ${tr(it.unit)}` }) : null);
  };
  const chosen = () => {
    const keys = new Set(tb.selected());
    return [...items].filter(([key]) => keys.has(key)).map(([, item]) => item);
  };
  const contentBox = h("div", { class: "col label-content" }), lists = await rd("label_designer");
  const drawContent = () => {                              // per kind, kept with the template (as on the desktop)
    const kind = { lots: "lot", loc: "location" }[mode] || mode, tp = tpls.find(x => x.name === tpl.value);
    if (!tp) return contentBox.replaceChildren();
    const cur = tp.content[kind], checks = Object.entries(lists.content[kind]).map(([k, name]) => [k, chk(cur.fields.includes(k), tr(name))]);
    const text = inp("text", cur.text, { maxlength: lists.max_text, placeholder: t("lcText") });
    const store = async fields => {
      const request = { name: tp.name, kind, fields, text: fields ? text.value : "" };
      contentSaving++;
      refreshPreview();
      const change = contentWrite.then(() => act("label_content", request));
      contentWrite = change.catch(() => {});
      let failed = false;
      try { tp.content[kind] = await change; }
      catch (e) { failed = true; fail(e); }
      contentSaving--;
      if ((!fields || failed) && !contentSaving && tp.name === tpl.value && kind === ({ lots: "lot", loc: "location" }[mode] || mode)) drawContent();
      refreshPreview();
    };
    const changed = () => {
      const fields = checks.filter(([, c]) => c.input.checked).map(([k]) => k);
      if (!checks.some(([key]) => key === "barcode") && cur.fields.includes("barcode")) fields.push("barcode");
      return store(fields);
    };
    checks.forEach(([, c]) => c.input.addEventListener("change", changed));
    text.addEventListener("change", changed);
    const heading = { product: tr("Ürün etiketi · Barkod için stoktaki partiyi seçin"),
      lot: tr("Parti etiketi · Barkod parti kodunu içerir"), location: t("lcLocation"), equipment: t("lcEquipment") }[kind];
    contentBox.replaceChildren(h("div", { class: "muted", text: heading }),
      h("div", { class: "bar" }, checks.map(([, c]) => c)), h("div", { class: "bar nowrap" }, text, btn(t("lcDefault"), "undo", "", () => store(null))));
  };
  async function load(keep = true) {
    const version = ++listVersion;
    loading = true;
    warehouse.hidden = mode !== "lots";
    if (!keep) { items = new Map(); total = 0; tb.setRows([], false, true); }
    drawContent();
    refreshPreview();
    try {
      const data = await rd("label_items", { mode, q: s.input.value, warehouse: warehouse.value, summary: "1" });
      if (version !== listVersion || !root.isConnected) return;
      total = data.total;
      items = new Map(data.items.map(it => [rowKey(it), it]));
      tb.setRows([...items].map(([key, it]) => ({ key, cells: [{ node: () => label(it) }] })), keep, true);
    } catch (e) {
      if (version === listVersion && root.isConnected) {
        items = new Map(); total = 0; tb.setRows([], false, true); fail(e);
      }
    } finally {
      if (version === listVersion && root.isConnected) { loading = false; refreshPreview(); }
    }
  }
  const preview = debounce(async version => {
    if (version !== previewVersion || loading || contentSaving || !root.isConnected) return;
    const it = chosen()[0];
    try {
      const r = await labelResponse("label_preview", { template: tpl.value, item: it || null, mode, qty: mode === "product" ? qty.value : "" });
      const image = await r.blob();
      if (version !== previewVersion || !root.isConnected) return;
      pic.replaceChildren(labelPreviewImage(image));
      payload.replaceChildren(!it ? h("p", { text: t("sample") }) : "",
        labelPreviewCodes(r, mode === "product" || mode === "lots"));
    } catch (e) {
      if (version === previewVersion && root.isConnected) pic.replaceChildren(h("span", { class: "muted small", text: e.message }));
    }
  }, 175);
  function updatePrintControls() {
    const tp = tpls.find(x => x.name === tpl.value) || {};
    qtyRow.hidden = mode !== "product";
    skipRow.hidden = tp.sheet !== "A4";
    const selected = chosen().length;
    const results = total > items.size ? `${fmt(items.size)} / ${fmt(total)}` : fmt(total);
    cnt.textContent = loading ? t("loading") : tf("labelSelectionCount", { selected: fmt(selected), results });
    limitHint.hidden = loading || total <= items.size;
    const n = selected * Number(copies.value);
    const pages = tp.sheet === "A4" && tp.per_page ? Math.ceil((n + Number(skip.value) % tp.per_page) / tp.per_page) : n;
    const size = `${tp.sheet === "A4" ? "A4 · " : ""}${tp.w} × ${tp.h} mm`;
    tinfo.textContent = n > 10000 ? t("labelPrintLimit")
      : n ? `${tf("labelPrintCount", { n: fmt(n), pages: fmt(pages) })} · ${size}` : size;
    const valid = !loading && !contentSaving && selected > 0 && n <= 10000 && copies.validity.valid &&
      (skipRow.hidden || skip.validity.valid) && (qtyRow.hidden || qty.validity.valid);
    [pdf, print].forEach(control => { control.disabled = printing || !valid; });
    tb.el.inert = loading;
    selectResults.disabled = loading || !items.size;
    clearResults.disabled = loading || !selected;
    next.disabled = loading || !selected;
  }
  function refreshPreview() {
    const version = ++previewVersion;
    updatePrintControls();
    pic.replaceChildren(h("span", { class: "muted small", text: t("loading") }));
    payload.replaceChildren();
    preview(version);
  }
  [tpl, qty].forEach(e => e.addEventListener("input", refreshPreview));
  [copies, skip].forEach(e => e.addEventListener("input", updatePrintControls));
  tpl.addEventListener("input", drawContent);
  const search = debounce(searchMode => { if (searchMode === mode) load(); });
  s.input.addEventListener("input", () => {
    loading = true; listVersion++;
    refreshPreview();
    search(mode);
  });
  warehouse.addEventListener("change", () => load());
  const output = async (handler, button) => {
    if (button.disabled || printing) return;
    printing = true; updatePrintControls();
    const tp = tpls.find(x => x.name === tpl.value);
    const preferred = tp?.sheet === "roll" && tp.design.method === "zpl" ? tp.design.printer : "";
    try {
      await handler({ template: tpl.value, items: chosen(), copies: copies.value, qty: qtyRow.hidden ? "" : qty.value,
        skip: skipRow.hidden ? 0 : skip.value }, preferred);
    } catch (error) { fail(error); }
    finally { printing = false; updatePrintControls(); }
  };
  const hist = async () => {
    const rows = await rd("label_jobs").catch(() => []);
    const jobs = table([{ t: t("date") }, { t: t("userH") }, { t: t("template") }, { t: t("output") }, { t: t("pieces"), n: 1 }, { t: t("content"), wrap: 1 }],
      rows.map(j => ({ key: j.id, cells: [{ t: dt(j.ts), v: j.ts }, j.user, j.template, tr(j.output_text), { t: j.count, v: j.count }, j.summary] })), { cap: 1, select: "single" });
    const run = handler => async () => {
      const [id] = jobs.selected();
      if (id) await handler({ job_id: id });
      return false;
    };
    dialog(t("history"), jobs.el, [{ text: t("savePdf"), cls: "", onclick: run(labelsPdf) },
      { text: tr("Tekrar bas"), icon: "printer", onclick: run(printLabels) }], true);
  };
  const pdf = btn(t("savePdf"), "download", "", () => output(labelsPdf, pdf));
  const print = btn(t("print"), "printer", "primary", () => output(printLabels, print));
  const next = btn(t("labelPrintStep"), "chevrons-right", "primary label-next", () => mobileView("print"));
  const selectResults = btn(t("labelSelectResults"), null, "", () => tb.selectAll(true));
  const clearResults = btn(t("clear"), null, "", () => tb.selectAll(false));
  const qtyRow = form([[t("labelQty"), qty]]), skipRow = form([[t("skip"), skip]]);
  const listActions = h("div", { class: "bar label-list-actions" }, selectResults, clearResults,
    h("span", { class: "grow" }), cnt, next);
  workspace.append(h("div", { class: "w3 label-pick-panel" }, card(t("what"), t("labelToggleHelp"), [],
    h("div", { class: "bar label-list-filters" }, s, warehouse), listActions, limitHint, tb.el)),
    h("div", { class: "w2 label-print-panel" }, card(t("tpl"), null, [], form([[t("template"), tpl], [t("copies"), copiesBox]]), qtyRow, skipRow,
      tinfo, pic, payload, h("details", { class: "label-fields" }, h("summary", { text: t("labelFields") }), contentBox),
      h("div", { class: "bar label-print-actions" },
        btn(tr("Tasarla…"), "edit", "", () => labelDesign(tpls.find(x => x.name === tpl.value), render).catch(fail)),
        btn(t("history"), "clock", "", hist), pdf, print))));
  root.append(workspace);
  load();
};

// ================================================================ Adres transferi
ROUTES.addr_transfer = root => addrTransfer(root, true);
async function addrTransfer(root, own) {               // own page, or the Address transfer tab of Operations
  let SRC = null, rows = [];
  if (own) header(root, "addr_transfer");
  const srcs = await rd("addr_sources").catch(() => []);
  const srcSel = sel([["", t("srcPick")], ...srcs]);
  const rowFilter = srch(tr("Raftaki ürün, stok kodu veya parti ara…"), () => applyRowFilter());
  const body = h("div", { class: "tbl" }), to = sel([["", t("dstPick")]]), note = sel([["", t("reasonOpt")]]);   // fixed reasons, not typed
  api("options").then(o => note.append(...(o.move_reasons || []).map(r => h("option", { value: r.value, text: r.label })))).catch(() => {});
  const status = msg("info", t("srcFirst")), out = h("div");
  const moveB = btn(t("move"), "truck", "primary big", async () => {
    const items = rows.filter(r => r.c.checked && Number(r.q.value) > 0).map(r => ({ product_id: r.product_id, batch: r.batch, qty: r.q.value }));
    if (!SRC) return fail(t("pickSrcFirst")); if (!to.value) return fail(t("dstPick"));
    moveB.disabled = true;
    try { const r = await act("addr_move", { from: SRC, to: to.value, items, note: note.value }); out.replaceChildren(msg("ok", "✓ " + r.text), lotsBox(r.lots) || ""); await loadSrc(SRC); }
    catch (e) { out.replaceChildren(msg("err", e.message)); }
    moveB.disabled = false;
  });
  const refreshTo = async () => {
    const pids = [...new Set(rows.filter(r => r.c.checked).map(r => r.product_id))];
    const list = SRC && pids.length ? await rd("addr_targets", { from: SRC, pids: pids.join(",") }).catch(() => []) : [];
    to.replaceChildren(h("option", { value: "", text: t("dstPick") }), ...list.map(a => h("option", { value: a, text: a })));
    const n = rows.filter(r => r.c.checked).length; const bad = [...new Set(rows.filter(r => r.c.checked && r.ifs_warning).map(r => `${r.sku} · ${r.ifs_warning}`))];
    status.replaceChildren(SRC ? `${SRC}: ${n} / ${rows.length}` : t("srcFirst"), ...bad.slice(0, 4).map(x => h("div", { class: "tone-danger", text: "⚠ " + x })), bad.length > 4 ? `… (+${bad.length - 4})` : "");
  };
  const applyRowFilter = () => {
    const q = searchFold(rowFilter.input.value.trim());
    rows.forEach(r => {
      if (!r.tr) return;
      const hay = searchFold(`${r.sku} ${r.name} ${r.batch_label || ""}`);
      r.tr.hidden = !!q && !hay.includes(q);
    });
  };
  async function loadSrc(addr) {
    SRC = addr.replace(/^L\|/, "").trim().toUpperCase(); srcSel.value = SRC;
    const d = await rd("addr_contents", { addr: SRC }).catch(e => { fail(e); return null; }); if (!d) return;
    rows = d.rows.map(r => ({ ...r, c: chk(false), q: inp("number", r.qty, { min: 0, max: r.qty, step: "any" }) }));
    rows.forEach(r => {
      r.c.addEventListener("change", refreshTo);
      r.tr = h("tr", {}, h("td", { class: "c" }, r.c), h("td", { class: "b", text: r.sku }), h("td", { class: "wrap", text: r.name }),
        h("td", { text: r.batch_label || t("noLot") }), h("td", { class: "n", text: `${fmt(r.qty)} ${tr(r.unit)}` }), h("td", {}, r.q));
    });
    body.replaceChildren(h("table", {}, h("thead", {}, h("tr", {}, ["", t("stockCode"), t("product"), t("lot"), t("have"), t("toMove")].map(x => h("th", { text: x })))),
      h("tbody", {}, rows.length ? rows.map(r => r.tr)
        : h("tr", {}, h("td", { colspan: 6, class: "empty", text: t("noStock") })))));
    applyRowFilter();
    refreshTo();
  }
  srcSel.addEventListener("change", () => srcSel.value && loadSrc(srcSel.value));
  body.append(h("div", { class: "empty", text: t("srcFirst") }));
  root.append(h("div", { class: "row fill" }, h("div", { class: "w3" }, card(t("srcCard"), t("srcSub"), [], h("div", { class: "row" }, srcSel, scanInput(t("srcScan"), loadSrc)), rowFilter, body,
    h("div", { class: "bar" }, btn(t("selectAll"), null, "", () => { rows.forEach(r => { if (!r.tr?.hidden) r.c.checked = true; }); refreshTo(); }), btn(t("none"), null, "", () => { rows.forEach(r => (r.c.checked = false)); refreshTo(); })))),
    h("div", { class: "w2" }, card(t("dstCard"), null, [], to, note, status, moveB, out))));
}

// ================================================================ Rezervasyonlar
ROUTES.reservations = async root => {
  let open = "1", PID = null, data = null;
  header(root, "reservations");
  const kOpen = kpi(tr("Açık rezervasyon"), "archive", "primary");
  const kLate = kpi(tr("Geciken"), "clock", "danger");
  const kShort = kpi(tr("Stok yetersiz"), "alert", "warning");
  root.append(h("div", { class: "kpis" }, kOpen, kLate, kShort));
  const wo = inp("text", "", { placeholder: t("wo") }), mach = sel([]), ml = h("span");
  const needOn = chk(false, t("needDate")), need = inp("date", iso(new Date(Date.now() + 3 * 864e5)));
  const prodB = btn(t("chooseProduct"), "search", "", () => pickProduct(p => { PID = p.id; prodB.replaceChildren(ic("box"), `${p.sku} · ${p.name}`); }));
  const qty = inp("number", 1, { min: 0, step: "any" }), note = inp("text", "", { placeholder: t("noteL") });
  const datePills = h("div", { class: "quick-pills" }, ...[[0, "Bugün"], [3, "+3 gün"], [7, "+7 gün"]].map(([days, lbl]) =>
    btn(tr(lbl), null, "", () => { needOn.input.checked = true; need.value = iso(new Date(Date.now() + days * 864e5)); })));
  const qtyPills = h("div", { class: "quick-pills" }, ...[1, 5].map(d =>
    btn("+" + d, null, "", () => { qty.value = Number(((Number(qty.value) || 0) + d).toFixed(3)); })));
  const resSearch = srch(tr("İş emri, ürün, stok kodu veya makine ara…"), () => drawRows());
  const tb = table([{ t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 }, { t: t("qty"), n: 1 }, { t: t("workOrder") }, { t: t("machine") }, { t: t("needed") },
    { t: t("status") }, { t: t("inStoreRes"), n: 1 }, { t: t("by") }], [], {
    select: "single",
    onOpen: k => { const r = data?.rows?.find(x => x.id === k); if (r) productInfo(r.product_id); },
  });
  const drawRows = () => {
    if (!data) return;
    const q = searchFold(resSearch.input.value.trim());
    const rows = data.rows.filter(r => !q || searchFold(`${r.sku} ${r.name} ${r.work_order} ${r.machine || ""} ${r.user || ""}`).includes(q));
    tb.setRows(rows.map(r => ({ key: r.id, cells: [r.sku, r.name, { t: `${fmt(r.qty)} ${tr(r.unit)}`, v: r.qty }, r.work_order, r.machine || "—", day(r.needed),
      { node: h("span", {}, pill(r.status_text, r.status === "ACIK" ? (r.short ? "danger" : r.late ? "warning" : "primary") : "")), v: r.status }, `${fmt(r.on_hand)} / ${fmt(r.reserved)}`, r.user] })), true);
  };
  live(() => load());                  // data saved elsewhere: reload
  const load = async () => {
    data = await rd("reservations", { open }); const mc = mach.value;
    mach.replaceChildren(h("option", { value: "", text: t("machineOpt") }), ...data.machines.map(m => h("option", { value: m, text: m }))); mach.value = data.machines.includes(mc) ? mc : "";
    const openRows = data.rows.filter(r => r.status === "ACIK");
    const late = openRows.filter(r => r.late).length, short = openRows.filter(r => r.short).length;
    kOpen.set(fmt(openRows.length), tr(openRows.length ? "bekleyen iş emri parçası" : "açık rezervasyon yok"));
    kLate.set(fmt(late), tr(late ? "tarihi geçen" : "geciken yok"), late ? "danger" : "muted");
    kShort.set(fmt(short), tr(short ? "depoda eksik" : "stok yeterli"), short ? "warning" : "muted");
    drawRows();
  };
  const setSt = s => selRow(tb, async id => { try { await act("reservation_status", { id, status: s }); load(); } catch (e) { fail(e); } });
  if (can("plan")) root.append(card(t("resForm"), t("resFormSub"), [], h("div", { class: "bar" }, wo, h("div", { class: "grow", style: "min-width:160px" }, mach, ml), needOn, need, datePills),
    h("div", { class: "bar" }, prodB, qty, qtyPills, h("div", { class: "grow" }, note), btn(t("reserve"), "check", "primary", async () => {
      try { await act("reservation_create", { product_id: PID, qty: qty.value, work_order: wo.value, machine: mach.value,
        needed: needOn.input.checked ? need.value + "T00:00" : "", note: note.value }); wo.value = ""; note.value = ""; load(); } catch (e) { fail(e); } }))));
  const c = card(t("resList"), null, [seg([["1", t("open")], ["0", t("all")]], open, v => { open = v; load(); })], resSearch, tb.el,
    can("plan") ? h("div", { class: "bar" }, h("span", { class: "grow" }), btn(t("used"), "check", "", () => setSt("KULLANILDI")), btn(t("unreserve"), "x", "danger", () => setSt("IPTAL"))) : null);
  c.classList.add("fill"); root.append(c);
  load();
};

// ================================================================ Sayım (Sayım aç · Say · Onay · Geçmiş)
ROUTES.stock_adjust = async (root, tab) => {
  const lastCount = formDraft("count-selected");
  const countDraft = id => formDraft("count-rows:" + id);
  const countReceipt = formDraft("count-receipt");
  let countControls = [];
  const writer = pendingStockForm("count", "count-submit", (r, active) => {
    countDraft(r.count_id).set(null);
    countReceipt.set(r);
    if (!active) return;
    refreshShell(); render();
  }, locked => { countControls.forEach(el => { el.inert = locked; }); });
  let d;
  try { d = await rd("count_overview"); }
  catch (error) {
    if (!writer.locked()) throw error;
    header(root, "stock_adjust");
    root.append(writer.node);
    writer.draw();
    return;
  }
  const tabs = [["open", t("tOpen"), can("adjust")], ["count", `${t("tCount")} (${d.open.length})`, true],
    ["review", `${t("tReview")} (${(d.review || []).length})`, can("approve")], ["hist", t("tHist"), can("approve")]].filter(x => x[2]);
  if (!tabs.some(x => x[0] === tab)) tab = can("adjust") && !matchMedia("(max-width: 640px)").matches ? "open" : "count";
  header(root, "stock_adjust");
  if (tabs.length > 1) root.append(h("div", { class: "bar" }, seg(tabs.map(x => [x[0], x[1]]), tab, v => go("#/stock_adjust/" + v))));
  root.append(writer.node);
  if (tab === "open") {
    const s = srch(t("shelfSearch")), note = inp("text", "", { placeholder: t("notePh") });
    const tb = table([{ t: t("shelf"), b: 0 }, { t: t("itemsN"), n: 1 }, { t: t("lastCount"), c: 1 }, { t: t("status") }], [], { select: "multi", sort: 2 });
    const fill = () => { const q = s.input.value.toUpperCase();
      tb.setRows(d.shelves.filter(r => !q || r.location.includes(q)).map(r => ({ key: r.location, cls: r.state ? "dim" : "", cells: [r.location, { t: r.items, v: r.items },
        r.last ? { t: day(r.last), v: r.last } : { node: h("b", { class: "tone-warning", text: tr("Hiç sayılmadı") }), v: "" }, r.state ? tr(r.state === "OPEN" ? "Sayılıyor" : "Onay bekliyor") : ""] }))); };
    s.input.addEventListener("input", debounce(fill)); fill();
    const c = card(t("openCard"), t("openSub"), [s], tb.el, h("div", { class: "bar" }, h("div", { class: "grow" }, note),
      btn(t("openSel"), "edit", "primary", async () => { const addrs = tb.selected().filter(a => !d.shelves.find(x => x.location === a).state);
        if (!addrs.length) return fail(t("openCard")); try { await act("count_open", { addrs, note: note.value }); go("#/stock_adjust/count"); } catch (e) { fail(e); } }),
      btn(t("closeCounts"), "x", "", async () => { const ids = tb.selected().map(a => d.shelves.find(x => x.location === a)).filter(x => x && x.count_id).map(x => x.count_id);
        if (!ids.length) return fail(t("closeNeed")); if (!(await ask(t("closeAsk")))) return;
        try { for (const id of ids) await act("count_cancel", { id }); render(); } catch (e) { fail(e); render(); } })));
    c.classList.add("fill"); root.append(c);
  } else if (tab === "count") {
    const receipt = countReceipt.get();
    const right = h("div", { class: "card warehouse-task count-task" });
    const tb = table([{ t: t("no") }, { t: t("shelf"), b: 1 }, { t: t("itemsN"), n: 1 }, { t: t("opener") }],
      d.open.map(c => ({ key: c.id, cells: [`#${c.id}`, c.location, { t: c.items, v: c.items }, c.opened_by] })), { select: "single", onSelect: k => openCount(k[0]) });
    const left = card(t("toCount"), t("toCountSub"), [], scanInput(t("srcScan"), code => { const c = d.open.find(x => x.location === code.replace(/^L\|/, "").toUpperCase()); if (c) tb.select(c.id, true); else fail(code); }), tb.el);
    const shelfCaption = h("summary", { text: t("toCount") });
    const shelfPicker = narrow() ? h("details", { class: "count-shelf-picker", open: true }, shelfCaption, left) : left;
    const workspace = h("div", { class: "row fill count-workspace" }, h("div", { class: "w2 count-shelves" }, shelfPicker), h("div", { class: "w3 count-work" }, right));
    root.append(workspace);
    countControls = [shelfPicker];
    const chooseShelf = btn(t("chooseAnotherShelf"), "pin", "", () => {
      if (shelfPicker !== left) shelfPicker.open = true;
      shelfPicker.scrollIntoView({ block: "nearest" });
      (shelfPicker.querySelector("summary") || shelfPicker.querySelector("input"))?.focus({ preventScroll: true });
    });
    const rowCount = receipt ? receipt.ok + receipt.diff : 0;
    put(right, receipt ? msg("ok", t("countReceived"),
      h("div", { text: `#${receipt.count_id} · ${tf("countProgress", { done: rowCount, total: rowCount })} · ${receipt.diff} ${t("diff")}` }),
      d.open.length ? chooseShelf : null)
      : h("div", { class: "muted", text: d.open.length ? t("countFirst") : t("noOpen") }));
    let loadId = 0;
    async function openCount(id) {
      const load = ++loadId, c = d.open.find(x => x.id === id);
      if (!c) return;
      if (writer.node.parentElement === right) right.before(writer.node);
      countReceipt.set(null);
      if (shelfPicker !== left) { shelfCaption.textContent = `#${id} · ${c.location}`; shelfPicker.open = false; }
      lastCount.set(id);
      const draft = countDraft(id);
      right.replaceChildren();
      let rows, products;
      try { [rows, products] = await Promise.all([api("count?id=" + id), rd("count_products", { id })]); }
      catch (error) { if (load === loadId) right.replaceChildren(retryState(t("countCard"), error.message, () => openCount(id))); return; }
      if (load !== loadId || !right.isConnected) return;
      const progressText = h("span"), progress = h("progress", { "aria-label": t("countLines") });
      const progressBox = h("div", { class: "count-progress", role: "status" }, progressText, progress);
      const inputs = [], body = h("tbody");
      const scanResult = h("div", { class: "count-scan-result", "aria-live": "polite", hidden: true });
      const found = sel([["", t("chooseProduct")], ...products.map(p => [p.pid, [p.ifs, p.sku, p.name].filter(Boolean).join(" · ")])]);
      let activeInput, scanQty, nextScan;
      const key = row => JSON.stringify([row.pid, row.batch]);
      const entries = new Map(draft.get() || []);
      const persist = () => draft.set(rows.flatMap((row, i) =>
        inputs[i].value !== "" || row.batch === null ? [[key(row), inputs[i].value]] : []));
      const upd = () => {
        const left = inputs.filter(input => input.value === "" || !input.validity.valid).length;
        send.disabled = writer.locked() || left > 0 || !inputs.length;
        if (nextScan) nextScan.disabled = activeInput.value === "" || !activeInput.validity.valid;
        progress.max = Math.max(1, rows.length);
        progress.value = rows.length - left;
        progress.hidden = !rows.length;
        progressText.textContent = rows.length ? tf("countProgress", { done: progress.value, total: rows.length })
          : t("countSub");
      };
      const addInput = row => {
        const input = inp("number", entries.get(key(row)) ?? "", { min: 0, step: row.whole ? 1 : "any", placeholder: t("notCounted"),
          inputmode: row.whole ? "numeric" : "decimal", enterkeyhint: "done", "aria-label": `${t("counted")} · ${row.name}` });
        input.addEventListener("input", () => {
          if (activeInput === input) scanQty.value = input.value;
          persist(); upd();
        });
        input.addEventListener("keydown", e => {
          if (e.key === "Enter" && input.value !== "" && input.validity.valid) {
            e.preventDefault(); if (send.disabled) scan.input.focus(); else send.focus();
          }
        });
        inputs.push(input);
        body.append(h("tr", {}, h("td", { class: "b", "data-label": t("stockCode"), text: row.sku }),
          h("td", { "data-label": t("ifsL"), text: row.ifs || "—" }), h("td", { class: "wrap", "data-label": t("product"), text: row.name }),
          h("td", { "data-label": t("lot"), text: row.batch === null ? tr("yeni (bulunan)") : row.batch || "—" }),
          h("td", { "data-label": t("counted") }, input)));
        return input;
      };
      const selectLine = (row, index) => {
        for (const line of body.rows) line.classList.toggle("count-active-line", line === body.rows[index]);
        scanResult.hidden = false;
        activeInput = inputs[index];
        scanQty = inp("number", activeInput.value, { min: 0, step: row.whole ? 1 : "any",
          inputmode: row.whole ? "numeric" : "decimal", enterkeyhint: "done", "aria-label": t("counted"), id: "quick-count-qty" });
        nextScan = scanNext(scan);
        scanQty.addEventListener("input", () => { activeInput.value = scanQty.value; persist(); upd(); });
        scanQty.addEventListener("keydown", e => {
          if (e.key === "Enter" && scanQty.value !== "" && scanQty.validity.valid) {
            e.preventDefault(); if (send.disabled) scan.input.focus(); else send.focus();
          }
        });
        scanResult.replaceChildren(h("strong", { text: row.name }),
          h("small", { text: [row.ifs && `IFS ${row.ifs}`, row.sku, row.batch, tr(row.unit)].filter(Boolean).join(" · ") }),
          h("div", { class: "warehouse-quantity" }, h("label", { for: scanQty.id, text: t("counted") }),
            h("div", { class: "bar count-quick-qty" }, withUnit(scanQty, tr(row.unit)), nextScan)));
        upd();
        scanQty.focus({ preventScroll: true });
        scanQty.scrollIntoView({ block: "nearest" });
      };
      const appendFound = p => {
        const old = rows.findIndex(row => row.pid === p.pid && row.batch === null);
        if (old >= 0) return selectLine(rows[old], old);
        const row = { ...p, batch: null };
        rows.push(row); addInput(row);
        found.querySelector(`option[value="${p.pid}"]`)?.remove(); found.value = ""; persist(); upd();
        selectLine(row, rows.length - 1);
      };
      const add = btn(tr("Bulunan ürünü ekle"), "plus", "", () => {
        const p = products.find(x => String(x.pid) === found.value);
        if (!p) return fail(t("chooseProduct"));
        appendFound(p);
      });
      let scanVersion = 0;
      const scan = scanInput(t("fieldScanCode"), async code => {
        const version = ++scanVersion;
        try {
          const label = await rd("count_scan", { code });
          if (version !== scanVersion || load !== loadId || !right.isConnected) return;
          if (label.location) {
            const next = d.open.find(x => x.location === label.location);
            if (!next) return fail(t("noOpen"));
            if (next.id !== id) tb.select(next.id, true);
            return;
          }
          const hits = rows.map((r, i) => ({ r, i })).filter(({ r }) =>
            (!label.sku || r.sku === label.sku) && (!label.batch || r.batch === label.batch));
          if (hits.length === 1) return selectLine(hits[0].r, hits[0].i);
          scanResult.hidden = false;
          if (hits.length > 1) {
            scanResult.replaceChildren(h("strong", { text: tr("Birden çok parti var; parti etiketini okutun") }),
              h("div", { class: "bar" }, hits.map(({ r, i }) => btn(r.batch || tr("partisiz"), null, "", () => selectLine(r, i)))));
            return;
          }
          const candidate = !label.batch && products.find(p => p.sku === label.sku);
          if (candidate) return appendFound(candidate);
          scanResult.replaceChildren(msg("warn", tr("Bu ürün veya parti rafta kayıtlı değil")));
        } catch (error) {
          if (version !== scanVersion || load !== loadId || !right.isConnected) return;
          scan.input.value = code;
          scanResult.hidden = false;
          scanResult.replaceChildren(msg("err", error.message));
        }
      }, t("cameraScan"), false);
      scan.classList.add("warehouse-scan");
      const send = btn(t("submitCount"), "check", "primary big", async () => {
        if (send.disabled || writer.locked()) return;
        const lines = rows.map((x, i) => ({ pid: x.pid, batch: x.batch, counted: Number(inputs[i].value) }));
        await writer.send({ id, lines }, `#${id} · ${c.location} · ${lines.length} ${t("rows")}`,
          rows.map((row, i) => [row.sku, row.name, row.batch, `${fmt(lines[i].counted)} ${tr(row.unit)}`].filter(Boolean).join(" · ")));
        upd();
      });
      for (const p of products) {
        if (entries.has(key({ pid: p.pid, batch: null }))) {
          rows.push({ ...p, batch: null });
          found.querySelector(`option[value="${p.pid}"]`)?.remove();
        }
      }
      rows.forEach(addInput); upd();
      const details = responsiveDetails(t("countLines"), "count-line-details",
        h("div", { class: "tbl count-lines" }, h("table", {}, h("thead", {}, h("tr", {}, [t("stockCode"), t("ifsL"), t("product"), t("lot"), t("counted")].map(x => h("th", { text: x })))), body)),
        h("div", { class: "bar" }, found, add));
      const editor = h("div", { class: "col count-editor" }, h("div", { class: "count-scope" },
        h("b", { text: c.location }), h("small", { class: "muted", text: `#${c.id}` })),
        h("div", { class: "count-scan-tools" }, scan), scanResult);
      const actions = h("div", { class: "operation-actions count-actions" }, send);
      right.replaceChildren(editor, writer.node, progressBox, actions, details);
      countControls = [shelfPicker, editor, actions, details];
      writer.draw();
    }
    const selected = d.open.find(c => c.id === lastCount.get());
    if (!receipt && (selected || (d.open.length && (!narrow() || d.open.length === 1)))) tb.select((selected || d.open[0]).id, true);
  } else if (tab === "review") {
    const diffs = table([{ t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 }, { t: t("lot") }, { t: t("system"), n: 1 }, { t: t("counted"), n: 1 }, { t: t("diff"), n: 1, b: 1 }], [], { empty: t("countFirst") });
    const note = inp("text", "", { placeholder: t("notePh") });
    const rev = table([{ t: t("no") }, { t: t("shelf"), b: 1 }, { t: t("counter") }, { t: t("diff"), n: 1 }],
      d.review.map(c => ({ key: c.id, cells: [`#${c.id}`, c.location, c.user || "—", { t: c.lines.length, v: c.lines.length }] })),
      { select: "single", onSelect: k => { const c = d.review.find(x => x.id === k[0]);
        diffs.setRows(c.lines.map(l => ({ key: l.id, cells: [l.sku, l.name, l.batch || "—", { t: fmt(l.system), v: l.system }, { t: fmt(l.counted), v: l.counted },
          { t: (l.diff > 0 ? "+" : "") + fmt(l.diff), v: l.diff, cls: l.diff < 0 ? "tone-danger" : "tone-success" }] }))); } });
    const wait = table([{ t: t("no") }, { t: t("shelf"), b: 1 }, { t: t("opener") }, { t: t("date") }],
      d.open.map(c => ({ key: c.id, cells: [`#${c.id}`, c.location, c.opened_by, { t: day(c.ts), v: c.ts }] })), { select: "single", cap: 1 });
    root.append(h("div", { class: "row fill" }, h("div", { class: "w2" }, card(t("revCard"), t("revSub"), [], rev.el)),
      h("div", { class: "w3 col" }, card(t("diffs"), t("diffsSub"), [], diffs.el, h("div", { class: "bar" }, h("div", { class: "grow" }, note),
        btn(t("closeNoDiff"), "x", "", () => selRow(rev, async id => { if (!(await ask(t("closeNoDiffAsk")))) return; try { await act("count_cancel", { id, note: note.value }); render(); } catch (e) { fail(e); } })),
        btn(t("recount"), "refresh", "", () => selRow(rev, async id => { try { await act("count_recount", { id, note: note.value }); render(); } catch (e) { fail(e); } })),
        btn(t("approve"), "check", "primary", () => selRow(rev, async id => { if (!(await ask(t("approve")))) return; try { await act("count_approve", { id, note: note.value }); render(); } catch (e) { fail(e); } })))),
        card(t("waitCard"), t("waitSub"), [], wait.el, h("div", { class: "bar" }, h("span", { class: "grow" }),
          btn(t("cancelSel"), "x", "", () => selRow(wait, async id => { try { await act("count_cancel", { id }); render(); } catch (e) { fail(e); } })))))));
  } else {
    const a = d.accuracy || {};
    const k = kpi(t("accuracy"), "check", "success"); k.set(a.pct == null ? "—" : `%${fmt(a.pct)}`, `${a.ok || 0} / ${a.lines || 0}`);
    const tb = table([{ t: t("no") }, { t: t("date") }, { t: t("shelf"), b: 1 }, { t: t("opener") }, { t: t("counter") }, { t: t("histRows"), n: 1 }, { t: t("noDiff"), n: 1 },
      { t: t("applied"), n: 1 }, { t: t("status") }], (d.history || []).map(r => ({ key: r.id, cells: [`#${r.id}`, { t: dt(r.ts), v: r.ts }, r.location, r.opened_by, r.user || "—",
      { t: r.lines, v: r.lines }, { t: r.ok, v: r.ok }, { t: r.applied, v: r.applied }, r.status] })), { sort: 0, desc: 1 });
    root.append(h("div", { class: "kpis" }, k, h("div"), h("div"), h("div")), card(null, null, null, tb.el));
    root.lastChild.classList.add("fill");
  }
  writer.draw();
};
ROUTES.count = (root, id) => go("#/stock_adjust/count");

// ================================================================ Saha terminali (masaüstündeki gibi tek ekran)
ROUTES.terminal = async root => {
  let mode = "area_out", item = null, scanVersion = 0, saving = false;
  header(root, "terminal");
  const modes = h("div", { class: "mode" }), steps = h("div", { class: "steps" }), hint = h("div", { class: "muted small" }), box = h("div", { class: "card tcard" });
  const target = sel([]), qty = inp("number", 1, { min: 0, step: "any" }), mach = sel([]), why = sel([]), ml = h("span");
  const extra = h("div"), out = h("div"), areaBox = h("div");
  const opts = await api("options").catch(() => ({ machines: [], reasons: [] }));
  mach.replaceChildren(h("option", { value: "", text: t("chooseMachine"), disabled: true }), ...opts.machines.map(m => h("option", { value: m, text: m }))); mach.value = "";
  why.replaceChildren(...opts.reasons.map(r => h("option", { value: r.value, text: r.label })));
  const scan = scanInput(t("scanPart"), code => look(code));
  const save = btn(t("saveBig"), "check", "primary big", async () => {
    if (!item) return fail(t("scanFirst"));
    if (save.disabled || saving || !qty.reportValidity()) return;
    saving = true; save.disabled = true;
    try { const r = await stockRequest("op", { op: mode, product_id: item.product.id, qty: Number(qty.value), src: item.sources[0].location, batch: item.sources[0].batch,
      dst: target.value, machine: mach.value, reason: why.value });
      refreshShell(); out.replaceChildren(msg("ok", "✓ " + r.text, btn(t("undo"), "undo", "", async e => { e.currentTarget.disabled = true; try { const x = await api("undo", { movement_id: r.movement_id }); out.replaceChildren(msg("info", x.text)); } catch (er) { fail(er); } })));
      item = null; draw(); loadArea(); } catch (e) { out.replaceChildren(msg("err", e.message)); }
    finally { saving = false; draw(); }
  });
  const bumpTermQty = delta => {
    const cap = Number(qty.max) || Infinity;
    const min = Number(qty.min) || 0;
    const next = Math.min(cap, Math.max(min, Number(qty.value || 0) + delta));
    qty.value = String(Number(next.toFixed(3)));
  };
  const maxBtn = btn(t("all"), null, "", () => { if (item && qty.max) qty.value = String(qty.max); });
  maxBtn.disabled = true;
  const setMode = m => { if (saving) return; scanVersion++; mode = m; item = null; out.replaceChildren(); draw(); loadArea(); };
  const draw = () => {
    save.disabled = !item || saving;
    const cap = item ? Number(qty.max || 0) : 0;
    maxBtn.disabled = !cap;
    maxBtn.textContent = cap ? `${t("all")} (${fmt(cap)})` : t("all");
    modes.replaceChildren(...[["area_out", "upload", "tAreaOut"], ["issue", "check", "tIssue"], ["area_close", "undo", "tBack"]].map(([k, i, l]) =>
      h("button", { type: "button", class: k === mode ? "on" : "", onclick: () => setMode(k) }, ic(i), h("span", { text: t(l) }))));
    const st2 = { area_out: "st2a", issue: "st2i", area_close: "st2r" }[mode];
    const cur = item ? 3 : 1;
    steps.replaceChildren(...[["1", "st1"], ["2", st2], ["3", "st3"], ["4", "st4"]].map(([n, k], i) => h("div", { class: i + 1 <= cur ? "on" : "", text: `${n}  ${t(k)}` })));
    hint.textContent = t({ area_out: "hintOut", issue: "hintIssue", area_close: "hintBack" }[mode]);
    box.replaceChildren(item ? h("div", { class: "prod" }, item.product.photo ? h("img", { src: `/api/photo?id=${item.product.id}`, alt: "" }) : h("span", { class: "bub muted big" }, ic("box")),
      h("div", {}, h("h3", { text: item.product.sku }), h("b", { text: item.product.name }), item.product.ifs_warning ? h("div", { class: "tone-danger", text: "⚠ " + item.product.ifs_warning }) : null, h("div", { class: "muted", text: `${item.sources[0].location} · ${t("lot")} ${item.sources[0].batch || "—"} · ${fmt(item.sources[0].qty)} ${tr(item.product.unit)}` })))
      : h("div", { class: "prod" }, h("span", { class: "bub muted big" }, ic("box")), h("div", { class: "muted", text: t("scanFirst") })));
    extra.replaceChildren(mode === "issue" ? h("div", { class: "row" }, h("div", {}, mach, ml), why) : target);
  };
  const look = async code => {
    if (saving) return;
    const version = ++scanVersion;
    out.replaceChildren(); item = null; draw();
    try {
      const result = await api("scan", { code, op: mode });
      if (version !== scanVersion) return;
      const src = result.sources[0];
      if (mode !== "issue") {
        const list = await api(`targets?id=${result.product.id}&op=${mode}&src=${encodeURIComponent(src.location)}`);
        if (version !== scanVersion) return;
        target.replaceChildren(...list.map(x => h("option", { value: x, text: x })));
      }
      item = result;
      qty.max = src.batch ? src.qty : result.sources.filter(x => x.location === src.location).reduce((q, x) => q + x.qty, 0);
      qty.min = result.product.whole ? 1 : 0.001;
      qty.step = result.product.whole ? 1 : 0.001;
      qty.value = Math.min(Number(qty.max), result.label_qty || (result.lot ? src.qty : 1));
      draw();
    } catch (e) { if (version === scanVersion) out.replaceChildren(msg("err", e.message)); }
  };
  const loadArea = async () => {
    if (mode === "area_out") return areaBox.replaceChildren();
    const rows = await rd("area_items").catch(() => []);
    areaBox.replaceChildren(card(`${t("inArea")} · ${rows.length}`, null, [], h("div", { class: "grid3" }, rows.map(r =>
      h("button", { class: "todo primary", type: "button", onclick: () => look(r.sku), text: `${r.sku} · ${r.name} — ${fmt(r.qty)} ${tr(r.unit)}` })))));
  };
  root.append(h("div", { class: "term" }, modes, steps, hint, scan, box, extra,
    h("div", { class: "qtyrow" }, btn("−", null, "", () => bumpTermQty(-1)), qty, btn("+", null, "", () => bumpTermQty(1)),
      btn("+5", null, "", () => bumpTermQty(5)), btn("+10", null, "", () => bumpTermQty(10)), maxBtn),
    save, out, areaBox));
  draw(); loadArea(); setTimeout(() => scan.input.focus(), 50);
};

// ================================================================ Hareketler
ROUTES.movements = async (root, reportFilter) => {
  let data = null;
  let sequence = 0;
  const end = new Date(), start = new Date(Date.now() - 29 * 864e5);
  const s = srch(t("movSearch")), type = sel([["", t("allOps")]]), user = sel([["", t("allUsers")]]), d1 = inp("date", iso(start)), d2 = inp("date", iso(end)), cnt = h("span", { class: "muted" });
  if (reportFilter) {
    const filter = new URLSearchParams(reportFilter);
    s.input.value = filter.get("q") || "";
    if (filter.has("start")) d1.value = filter.get("start");
    if (filter.has("end")) d2.value = filter.get("end");
  }
  const infoB = btn(t("productInfo"), "info", "", () => selRow(tb, id => {
    const m = data?.rows?.find(r => r.id === id);
    if (m) productInfo(m.product_id);
  }));
  infoB.disabled = true;
  const tb = table([{ t: t("time") }, { t: t("op") }, { t: t("stockCode"), b: 1 }, { t: t("lot") }, { t: t("product"), wrap: 1 }, { t: t("qty"), n: 1, b: 1 },
    { t: t("unit") }, { t: t("from") }, { t: t("to") }, { t: t("ref") }, { t: t("userH") }, { t: t("noteL") }], [], { select: "single",
      empty: t("emptyMovementFilter"), onOpen: k => productInfo(data.rows.find(r => r.id === k).product_id),
      onSelect: k => { const m = data.rows.find(r => r.id === k[0]); infoB.disabled = !m; undoB.disabled = !m || m.reversed || m.type === "REVERSE" || !can("operate"); } });
  tb.el.classList.add("movement-table");
  const details = btn(t("reportRow"), "list", "", () => {
    const expanded = tb.el.classList.toggle("show-details");
    details.setAttribute("aria-expanded", String(expanded));
  });
  details.classList.add("movement-mobile-details");
  details.setAttribute("aria-expanded", "false");
  const xl = linkBtn(t("excelOut"), "download", "/api/x/movements");
  const undoB = btn(t("cancelSelOp"), "undo", "", () => selRow(tb, async id => {
    const m = data.rows.find(r => r.id === id), reasons = await rd("cancel_reasons");
    const why = sel(reasons.map(r => [r, tr(r)])), note = inp("text", "");
    dialog(`${t("cancelSelOp")}`, h("div", {}, h("p", { text: `${tr(m.type_label)} · ${m.sku} · ${fmt(m.qty)} ${tr(m.unit)} · ${m.from} → ${m.to}` }), form([[t("undoReason"), why], [t("noteL"), note]])),
      [{ text: t("undo"), icon: "undo", onclick: async () => { try { await act("cancel", { movement_id: id, reason: why.value, note: note.value }); load(); } catch (e) { fail(e); return false; } } }]);
  }));
  undoB.disabled = true;
  header(root, "movements", [infoB, xl, undoB]);
  live(() => load());                  // data saved elsewhere: reload
  const rangeSeg = seg([["1", tr("Bugün")], ["7", tr("7 gün")], ["30", tr("30 gün")], ["90", tr("90 gün")], ["all", t("all")]], reportFilter ? "" : "30", v => {
    if (v === "all") { d1.value = ""; d2.value = ""; }
    else {
      const days = Number(v) - 1;
      d1.value = iso(new Date(Date.now() - days * 864e5));
      d2.value = iso(new Date());
    }
    load();
  });
  const load = async () => {
    const revision = ++sequence;
    const filters = { q: s.input.value, types: type.value, user: user.value, start: d1.value, end: d2.value };
    if (rangeSeg.value === "all" && !d1.value) filters.days = 0;
    xl.removeAttribute("href");
    const result = await rd("movements", filters).catch(e => { fail(e); return null; });
    if (!result || revision !== sequence) return;
    data = result;
    if (type.options.length === 1) { Object.entries(data.types).forEach(([k, v]) => type.append(h("option", { value: k, text: tr(v) }))); data.users.forEach(x => user.append(h("option", { value: x, text: x }))); }
    xl.href = "/api/x/movements?" + new URLSearchParams(filters);
    cnt.textContent = `${fmt(data.rows.length)} ${t("records")}` + (data.truncated ? " · " + t("exportIncludesAll") : "");
    tb.setRows(data.rows.map(m => ({ key: m.id, cls: m.reversed ? "undone" : "", cells: [{ t: dts(m.ts), v: m.ts, cls: "movement-time" },
      { node: h("b", { class: "tone-" + (META.moveTone[m.type] || "muted"), text: tr(m.type_label) }), v: m.type_label },
      m.sku, { t: m.batch, cls: "movement-detail" }, { t: m.name, cls: "movement-name" },
      { t: fmt(m.qty), v: m.qty }, tr(m.unit), m.from, m.to, { t: m.ref, cls: "movement-detail" },
      { t: m.user, cls: "movement-detail" }, { t: m.note, cls: "movement-detail movement-note" }] })), true);
    tb.sync();
  };
  s.input.addEventListener("input", debounce(load)); [type, user, d1, d2].forEach(e => e.addEventListener("change", load));
  const reset = btn(t("resetFilters"), "x", "", () => {
    s.input.value = ""; type.value = ""; user.value = ""; d1.value = iso(start); d2.value = iso(end); rangeSeg.set("30"); load();
  });
  root.append(h("div", { class: "bar" }, s, type, user, rangeSeg, d1, "–", d2, reset, details, cnt), card(null, null, null, tb.el));
  root.lastChild.classList.add("fill");
  load();
};

// ================================================================ Raporlar
Object.assign(L, {
  reportStart: "Başlangıç tarihi", reportEnd: "Bitiş tarihi", reportAge: "Parti yaşı en az (gün)",
  reportUnits: "Birim bazında toplamlar", reportMethod: "Rapor nasıl hesaplandı?",
  reportExportScope: "Excel ve PDF, rapor filtrelerine uyan tüm satırları içerir.",
  reportChart: "Grafik", reportAgeInvalid: "Parti yaşı için 7 ile 3650 arasında gün girin.",
  reportRow: "Satır ayrıntıları", reportRows: "Rapor satırları", reportFilters: "Rapor filtreleri", reportMovements: "Hareketleri aç"
});
ROUTES.reports = async (root, key) => {
  const [list, o] = await Promise.all([api("reports"), rd("report_options")]);
  key = list.some(r => r.key === key) ? key : list[0].key;
  const meta = () => list.find(r => r.key === key);
  const today = new Date(), first = new Date(today.getFullYear(), today.getMonth(), 1);
  const ago = days => new Date(today.getFullYear(), today.getMonth(), today.getDate() - days);
  const d1 = inp("date", iso(ago(29))), d2 = inp("date", iso(today));
  const ranges = { month: [first, today], last: [new Date(today.getFullYear(), today.getMonth() - 1, 1), new Date(today.getFullYear(), today.getMonth(), 0)],
    d30: [ago(29), today], d90: [ago(89), today], year: [new Date(today.getFullYear(), 0, 1), today] };
  const rseg = seg([["month", t("thisMonth")], ["last", t("lastMonth")], ["d30", t("last30")], ["d90", t("last90")], ["year", t("thisYear")]], "d30",
    v => { d1.value = iso(ranges[v][0]); d2.value = iso(ranges[v][1]); load(); });
  const cat = sel([["", t("allCats")], ...o.categories.map(c => [c.id, c.name])]), wh = sel([["", t("allWh")], ["ANA", t("ana")], ["KUCUK", t("kucuk")]]);
  const line = sel([["", t("allLines")], ...o.lines]), mach = sel([["", t("allMachines")], ...o.machines]);
  const idle = inp("number", 60, { min: 7, max: 3650, required: true, inputmode: "numeric" });
  let part = ""; const partB = btn(t("allParts"), "box", "", () => pickProduct(p => { part = p.id; partB.replaceChildren(ic("box"), p.sku); load(); }));
  const field = (title, control) => h("label", { class: "report-field" }, h("span", { text: title }), control);
  const usageBar = h("div", { class: "report-fields" }, field(t("line"), line), field(t("machine"), mach),
    h("div", { class: "report-field" }, h("span", { text: t("part") }), partB));
  const d1Field = field(t("reportStart"), d1), d2Field = field(t("reportEnd"), d2);
  const whField = field(t("wh"), wh), idleField = field(t("reportAge"), idle);
  const clear = btn(t("resetFilters"), "x", "ghost", () => {
    cat.value = wh.value = line.value = mach.value = part = ""; idle.value = 60;
    resetMachine(); partB.replaceChildren(ic("box"), t("allParts")); search.input.value = "";
    d1.value = iso(ago(29)); d2.value = iso(today); rseg.set("d30"); load();
  });
  function resetMachine() {
    const prior = mach.value;
    const names = line.value && o.machine_lines ? o.machine_lines.filter(([, l]) => l === line.value).map(([name]) => name) : o.machines;
    mach.replaceChildren(h("option", { value: "", text: t("allMachines") }), ...names.map(name => h("option", { value: name, text: name })));
    mach.value = names.includes(prior) ? prior : "";
  }
  const title = h("h2"), sub = h("p", { class: "muted" }), period = h("span", { class: "report-period" });
  const movementLink = linkBtn(t("reportMovements"), "activity", "#");
  movementLink.hidden = true;
  const movementUrl = (params, sku = "") => "#/movements/" + encodeURIComponent(new URLSearchParams(
    { start: params.get("start") || "", end: params.get("end") || "", q: sku }));
  const kp = h("div", { class: "kpis report-kpis" }), quantities = h("dl", { class: "report-quantities", hidden: true });
  const quantityBlock = h("section", { class: "report-unit-block", hidden: true },
    h("h3", { text: t("reportUnits") }), quantities);
  const body = h("div", { class: "col" });
  const notes = h("details", { class: "report-notes", hidden: true }, h("summary", { text: t("reportMethod") }), h("ul"));
  const qs = m => new URLSearchParams({ key, category: cat.value,
    ...(m.dates ? { start: d1.value, end: d2.value } : {}), ...(m.wh ? { wh: wh.value } : {}),
    ...(m.idle ? { idle: String(Number(idle.value)) } : {}),
    ...(o.usage.includes(key) ? { line: line.value, machine: mach.value, product: part } : {}) }).toString();
  const xl = linkBtn(t("exportX"), "download", "#", "primary");
  const pdf = linkBtn("PDF", "download", "#");
  const preview = linkBtn(tr("Önizleme"), "search", "#");
  preview.target = "_blank"; preview.rel = "noopener";
  header(root, "reports");
  const chart = h("details", { class: "report-chart", hidden: true },
    h("summary", { text: t("reportChart") }), h("div"));
  const search = srch(tr("Tabloda ara (yazdıkça süzer)…"), filter);
  const count = h("span", { class: "muted small", role: "status" });
  const exportNote = h("small", { class: "muted", hidden: true, text: t("reportExportScope") });
  let revision = 0, visibleTable, rows = [], searchable = null;
  const fold = text => text.toLocaleLowerCase("tr").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i");
  function filter() {
    if (!visibleTable) return;
    const terms = fold(search.input.value).trim().split(/\s+/).filter(Boolean);
    if (terms.length && !searchable) searchable = rows.map(row => fold(row.cells.map(c => c.t).join(" ")));
    const matches = terms.length ? rows.filter((_, i) => terms.every(term => searchable[i].includes(term))) : rows;
    visibleTable.setRows(matches, false, true);
    const footer = visibleTable.el.querySelector("tfoot");
    if (footer) footer.hidden = !!terms.length || !matches.length;
    exportNote.hidden = !terms.length;
    count.textContent = `${fmt(matches.length)} / ${fmt(rows.length)} ${t("rows")}`;
  }
  const groups = [...new Set(list.map(r => r.group))];
  const repSel = h("select", { "aria-label": t("pickReport") }, groups.map(group =>
    h("optgroup", { label: group }, list.filter(r => r.group === group).map(r => h("option", { value: r.key, text: r.title })))));
  const choices = new Map();
  const reportNav = h("nav", { class: "report-list", "aria-label": t("pickReport") }, groups.map(group =>
    h("section", {}, h("h3", { text: group }), list.filter(r => r.group === group).map(r => {
      const link = h("button", { type: "button", text: r.title, title: r.desc, onclick: () => selectReport(r.key) });
      choices.set(r.key, link);
      return link;
    }))));
  function selectReport(value) {
    key = value; repSel.value = key; history.replaceState(history.state, "", "#/reports/" + key);
    for (const [id, link] of choices) link.setAttribute("aria-current", id === key ? "page" : "false");
    search.input.value = "";
    load();
  }
  repSel.addEventListener("change", () => selectReport(repSel.value));
  // Primary field followed by the columns that answer this report's main question on a phone.
  const mobileFields = { movement_summary: [1, 3, 5, 7, 9, 2], usage_summary: [1, 3, 2, 7, 8],
    usage_by_machine: [2, 0, 4, 3, 5], usage_history: [2, 0, 3, 4, 5, 6], machine_analysis: [0, 1, 2, 5, 6],
    usage_trend: [0, 1, 2, 4], shortage: [2, 0, 3, 5, 4, 8], count_diffs: [1, 3, 4, 2],
    replacement_interval: [2, 0, 8, 9], lot_aging: [1, 3, 7, 4, 5], expiry: [1, 3, 7, 9], cancel_reasons: [0, 1, 3] };
  async function load() {
    const id = ++revision;
    const m = meta();
    usageBar.hidden = !o.usage.includes(key);
    [d1Field, d2Field, rseg].forEach(e => { e.hidden = !m.dates; });
    whField.hidden = !m.wh;
    idleField.hidden = !m.idle;
    const query = qs(m);
    for (const link of [xl, pdf, preview]) link.removeAttribute("href");
    visibleTable = null;
    title.textContent = m.title; sub.textContent = m.desc; period.textContent = "";
    count.textContent = ""; kp.replaceChildren(); notes.hidden = chart.hidden = quantityBlock.hidden = exportNote.hidden = movementLink.hidden = true;
    body.replaceChildren(loadingState());
    if (m.idle && !idle.reportValidity()) {
      body.replaceChildren(msg("warn", t("reportAgeInvalid")));
      return;
    }
    let r; try { r = await api("report?" + query); }
    catch (e) { if (id === revision && root.isConnected) body.replaceChildren(retryState(m.title, e.message, load)); return; }
    if (id !== revision || !root.isConnected) return;
    xl.href = "/api/report_xlsx?" + query;
    preview.href = "/api/report_pdf?" + query;
    pdf.href = preview.href + "&download=1";
    const traceable = ["movement_summary", "count_diffs"].includes(key) && ME.nav.some(n => n.key === "movements");
    const periodParams = new URLSearchParams(query);
    movementLink.hidden = !traceable || !!periodParams.get("category") || !!periodParams.get("wh");
    if (!movementLink.hidden) movementLink.href = movementUrl(periodParams);
    title.textContent = r.title; period.textContent = r.subtitle;
    kp.replaceChildren(...r.kpis.map(k => { const x = kpi(k.title, "trend", k.tone); x.set(String(k.value)); return x; }));
    const primary = mobileFields[key] || [0, 1, 2, 3];
    const showRow = i => dialog(r.rows[i][primary[0]]?.t || r.title,
      h("div", { class: "col" }, h("dl", { class: "report-row-detail" }, r.columns.flatMap((col, j) => [
        h("dt", { text: col.title }), h("dd", { text: r.rows[i][j].t })])),
        traceable ? linkBtn(t("reportMovements"), "activity", movementUrl(periodParams, r.rows[i][0].t)) : null), []);
    rows = r.rows.map((row, i) => ({ key: i, cells: [...row.map((c, j) => ({ t: c.t, v: c.v ?? c.t,
      cls: [j === primary[0] ? "report-primary" : "", !primary.includes(j) ? "report-secondary" : "",
        c.tone ? "tone-" + c.tone : ""].join(" ") })),
      { cls: "report-open-row", node: () => btn(t("reportRow"), "info", "ghost", () => showRow(i)) }] }));
    searchable = null;
    visibleTable = table([...r.columns.map(c => ({ t: c.title, wrap: c.kind === "text", n: ["qty", "int", "pct", "days"].includes(c.kind) })), { t: "" }], [],
      { foot: r.totals ? [...r.totals, ""] : null, batchSize: 40, onOpen: showRow });
    visibleTable.el.classList.add("report-results");
    body.replaceChildren(visibleTable.el); filter();
    chart.hidden = !r.chart?.[1].length;
    if (!chart.hidden) {
      chart.querySelector("summary").textContent = r.chart[0];
      chart.lastElementChild.replaceChildren(hbars(r.chart[1].slice(0, 10)));
    }
    notes.hidden = !r.notes.length;
    notes.querySelector("ul").replaceChildren(...r.notes.map(n => h("li", { text: n })));
    quantityBlock.hidden = !(r.quantities || []).length;
    quantities.hidden = quantityBlock.hidden;
    quantities.replaceChildren(...(r.quantities || []).map(([name, value]) => h("div", {}, h("dt", { text: name }), h("dd", { text: value }))));
  }
  const filters = h("details", { class: "report-filters", open: !matchMedia("(max-width: 900px)").matches },
    h("summary", { text: t("reportFilters") }), rseg, h("div", { class: "report-fields" },
      d1Field, d2Field, field(t("category"), cat), whField, idleField), usageBar, clear);
  root.append(h("div", { class: "report-layout" }, h("aside", { class: "card report-picker" },
    h("b", { text: t("pickReport") }), repSel, reportNav),
    h("div", { class: "report-main" }, h("section", { class: "card report-overview" },
      title, period, sub, kp, quantityBlock, h("div", { class: "report-overview-links" }, movementLink)), filters, chart, notes,
      card(t("reportRows"), null, [], h("div", { class: "bar report-table-tools" }, search, count),
        h("div", { class: "bar report-exports" }, preview, pdf, xl), exportNote, body))));
  [cat, wh, mach, idle].forEach(e => e.addEventListener("change", load));
  [d1, d2].forEach(e => e.addEventListener("change", () => { rseg.set(""); load(); }));
  line.addEventListener("change", () => { resetMachine(); load(); });
  selectReport(key);
};
ROUTES.report = (root, key) => go("#/reports/" + key);

// ================================================================ Denetim kaydı
ROUTES.audit_log = root => auditLog(root, true);
function auditLog(root, own) {                         // own page, or the Audit log tab of Users
  let days = "30";
  const s = srch(t("auditSearch"));
  const tb = table([{ t: t("time") }, { t: t("userH") }, { t: t("op") }, { t: t("detail"), wrap: 1 }], [], { sort: 0, desc: 1 });
  live(() => load());
  const load = async () => { const rows = await rd("audit", { days, q: s.input.value }).catch(e => { fail(e); return []; });
    tb.setRows(rows.map((r, i) => ({ key: i, cells: [{ t: dt(r.ts), v: r.ts }, { node: h("span", { class: "tone-warning", text: r.username || "sistem" }), v: r.username }, tr(r.action_label), r.detail] }))); };
  s.input.addEventListener("input", debounce(load));
  if (own) header(root, "audit_log");
  root.append(h("div", { class: "bar" }, seg([["7", t("d7")], ["30", t("d30")], ["365", t("year")], ["0", t("all")]], days, v => { days = v; load(); })), s, card(null, null, null, tb.el));
  root.lastChild.classList.add("fill");
  load();
}

// ================================================================ Adresler
ROUTES.locations = root => {
  let wh = "", request = 0;
  const tb = table([{ t: t("place"), b: 1 }, { t: t("wh") }, { t: t("typeCol") }, { t: t("kinds"), n: 1 }, { t: t("pieces"), n: 1 }], [],
    can("catalog") ? { onOpen: k => editable.has(k) && locationEdit(k, () => load()) } : {});
  let editable = new Set();
  live(() => load());
  const load = async () => { const token = ++request;
    const rows = await rd("locations", { wh }).catch(e => { if (token === request) fail(e); return []; });
    if (token !== request) return;
    editable = new Set(rows.filter(r => r.editable).map(r => r.full));
    tb.setRows(rows.map(r => ({ key: r.full, cells: [r.wh === "KUCUK" ? t("kucuk") : r.full, r.wh, { node: h("span", { class: "tone-primary", text: tr(r.kind_name) }), v: r.kind_name }, { t: fmt(r.items), v: r.items }, { t: fmt(r.qty), v: r.qty }] }))); };
  header(root, "locations");
  const right = [card(t("howCard"), null, [], h("div", { class: "muted", text: t("howText") }))];
  if (can("catalog")) {
    const gwh = sel([["ANA", t("ana")]]), rows_ = inp("text", "A B C"), bays = inp("number", 4, { min: 1, max: 99 }), lv = inp("number", 3, { min: 1, max: 20 });
    const prev = h("div", { class: "muted small" });
    const upd = () => { const r = rows_.value.toUpperCase().split(/[\s,]+/).filter(Boolean), n = r.length * bays.value * lv.value;
      prev.textContent = n ? `${n} ${t("willCreate")} ${r[0]}1-1 … ${r[r.length - 1]}${bays.value}-${lv.value}` : ""; };
    [rows_, bays, lv].forEach(e => e.addEventListener("input", upd)); upd();
    const one = inp("text", "", { placeholder: "A1-1" }), owh = sel([["ANA", t("ana")]]);
    right.push(card(t("bulkCard"), t("bulkSub"), [], form([[t("wh"), gwh], [t("rowsL"), rows_], [t("baysL"), bays], [t("levelsL"), lv]]), prev,
      btn(t("genBtn"), "pin", "primary", async () => { try { await act("location_generate", { wh: gwh.value, rows: rows_.value, bays: bays.value, levels: lv.value }); load(); } catch (e) { fail(e); } })),
      card(t("oneCard"), t("oneSub"), [], form([[t("wh"), owh], [t("shelfCode"), one]]),
        btn(t("add"), "plus", "primary", async () => { try { await act("location_add", { full: `${owh.value}:${one.value.trim().toUpperCase()}` }); one.value = ""; load(); } catch (e) { fail(e); } })));
  }
  root.append(h("div", { class: "row fill" }, h("div", { class: "w3" }, card(null, null, [seg([["", t("all")], ["ANA", t("ana")], ["KUCUK", t("kucuk")], ["EKIPMAN", t("ekipman")]], "", v => { wh = v; right.slice(1).forEach(el => { el.hidden = !!wh && wh !== "ANA"; }); load(); })], can("catalog") ? h("div", { class: "muted small", text: t("locOpen") }) : null, tb.el)),
    h("div", { class: "w2 col" }, right)));
  load();
};

async function locationEdit(full, onDone) {               // one shelf: its code, its products, delete
  const code = inp("text", full.split(":")[1], { maxlength: 30 }), out = h("div"), title = h("b");
  let use = { products: [] };
  const run = async fn => { out.replaceChildren(); try { await fn(); await reload(); } catch (e) { out.replaceChildren(msg("err", e.message)); } onDone(); };
  const drop = btn(t("locDrop"), "x", "", () => run(() => act("location_product", { full, id: tb.selected()[0], on: false })));
  const tb = table([{ t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 }, { t: t("locQty"), n: 1 }], [], { select: "single", cap: 1, empty: t("locNone"),
    onSelect: k => { const p = use.products.find(x => x.id === k[0]); drop.disabled = !p || !!p.qty; } });
  const reload = async () => { use = await rd("location_usage", { full }); title.textContent = full; drop.disabled = true;
    tb.setRows(use.products.map(p => ({ key: p.id, cells: [p.sku, p.name, p.qty ? { t: `${fmt(p.qty)} ${tr(p.unit)}`, v: p.qty } : "—"] }))); };
  try { await reload(); } catch (e) { return fail(e); }
  const close = dialog(t("editLoc"), h("div", { class: "col" }, title, form([[t("locCode"), h("div", { class: "bar nowrap" }, code,
    btn(t("locRename"), "check", "", () => run(async () => { full = (await act("location_rename", { full, code: code.value })).full; code.value = full.split(":")[1]; })))]]),
    h("b", { text: t("locProducts") }), tb.el, h("div", { class: "bar" }, btn(t("locAdd"), "plus", "", () => chooseProduct(id => run(() => act("location_product", { full, id, on: true })))), drop), out),
  [{ text: t("locDelete"), icon: "trash", cls: "danger", onclick: async () => {
    if (!await ask(`${full} ${t("locAsk")}`)) return false;
    await act("location_delete", { full }); onDone();
  } }], true);
  return close;
}

async function chooseProduct(onPick) {                     // searchable list → the chosen product's id
  const s = srch(t("prodSearch")), tb = table([{ t: t("stockCode"), b: 1 }, { t: t("brand") }, { t: t("modelL") }, { t: t("product"), wrap: 1 }], [], { select: "single", cap: 1 });
  const load = async () => { const rows = await api("products?limit=300&q=" + encodeURIComponent(s.input.value)).catch(e => { fail(e); return []; });
    tb.setRows(rows.slice(0, 300).map(p => ({ key: p.id, cells: [p.sku, p.brand, p.model, p.name] }))); };
  s.input.addEventListener("input", debounce(load));
  dialog(t("product"), h("div", { class: "col" }, s, tb.el), [{ text: t("choose"), icon: "check", onclick: () => {
    const [id] = tb.selected(); if (!id) return false; onPick(id); } }], true);
  await load();
}

const ifsCell = p => ({ t: p.ifs_state === "pending" ? `${p.ifs_code} · ${t("ifsWait")}` : p.ifs_code || t("ifsYok"),
  v: p.ifs_code, cls: p.ifs_state === "approved" ? "" : "tone-danger" });
async function ifsApproval(onDone) {                       // administrator: codes waiting for approval
  let rows = [];
  const out = h("div"), tb = table([{ t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 }, { t: t("ifsNow") }, { t: t("ifsNew"), b: 1 }, { t: t("ifsBy") }], [],
    { select: "multi", cap: 1, empty: t("ifsEmpty") });
  const load = async () => { rows = await rd("ifs_pending"); tb.setRows(rows.map(r => ({ key: r.id, cells: [r.sku, r.name, r.current || "—", r.request, r.by || "—"] }))); };
  const decide = approve => async () => {
    const keys = new Set(tb.selected()), items = rows.filter(x => keys.has(x.id)).map(x => ({ id: x.id, code: x.request }));
    if (!items.length) return false;
    if (items.length > 1 && !confirm(`${items.length} · ${t(approve ? "ifsOk" : "ifsNo")}?`)) return false;
    out.replaceChildren();
    try { const r = await act("ifs_decide", { items, approve }); if (r.problems.length) out.replaceChildren(msg("err", r.problems.slice(0, 5).join(" · "))); } catch (e) { out.replaceChildren(msg("err", e.message)); }
    await load(); onDone();
    return false;
  };
  try { await load(); } catch (e) { return fail(e); }
  dialog(t("ifsApproval"), h("div", { class: "col" }, h("p", { class: "muted", text: t("ifsSub") }), h("div", { class: "bar" }, btn(t("selectAll"), null, "", () => tb.selectAll(true))), tb.el, out),
    [{ text: t("ifsNo"), icon: "x", cls: "", onclick: decide(false) }, { text: t("ifsOk"), icon: "check", onclick: decide(true) }], true);
}

// ================================================================ Ürünler (+ ürün kartı, kategoriler)
ROUTES.products = async (root, openId) => {
  let q = "", catId = "", inactive = false, statusFilter = "", rows = [];
  let sequence = 0;
  const xl = linkBtn(t("excelOut"), "download", "/api/x/products");
  const cat = sel([["", t("allCats")]]), ina = chk(false, t("showInactive")), cnt = h("span", { class: "muted" });
  const kTotal = kpi(tr("Toplam ürün"), "box", "primary", () => { statusFilter = ""; statusSeg.set(""); drawRows(); });
  const kCrit = kpi(tr("Kritik stok"), "alert", "danger", () => { statusFilter = "KRİTİK"; statusSeg.set("KRİTİK"); drawRows(); });
  const kIfs = kpi(tr("IFS eksik"), "tag", "warning", () => { statusFilter = "NO_IFS"; statusSeg.set("NO_IFS"); drawRows(); });
  const kSarf = kpi(tr("Sarf"), "layers", "muted", () => { statusFilter = "SARF"; statusSeg.set("SARF"); drawRows(); });
  const statusSeg = seg([["", t("all")], ["KRİTİK", tr("Kritik")], ["UYARI", tr("Uyarı")], ["NO_IFS", tr("IFS eksik")], ["SARF", tr("Sarf")]], "", v => {
    statusFilter = v;
    drawRows();
  });
  const tb = table([{ t: t("stockCode"), b: 1 }, { t: t("ifsL") }, { t: t("brand") }, { t: t("maker") }, { t: t("product"), wrap: 1 }, { t: t("category") }, { t: t("specs") },
    { t: t("main"), n: 1 }, { t: t("small"), n: 1 }, { t: t("inArea2"), n: 1 }, { t: t("status") }, { t: t("expiry") }, { t: t("sarf") }], [],
    { select: "single", empty: t("emptyProductFilter"), onOpen: k => productInfo(k),
      onSelect: k => { const p = rows.find(r => r.id === k[0]); infoB.disabled = !p; if (editB) editB.disabled = !p; if (actB) { actB.disabled = !p; actB.replaceChildren(ic("archive"), p && !p.active ? t("activate") : t("deactivate")); } } });
  const infoB = btn(t("productInfo"), "info", "", () => selRow(tb, productInfo)); infoB.disabled = true;
  const editB = can("catalog") ? btn(t("edit"), "edit", "", () => selRow(tb, id => productEdit(id))) : null;
  if (editB) editB.disabled = true;
  const actB = can("catalog") ? btn(t("deactivate"), "archive", "", () => selRow(tb, async id => { const p = rows.find(r => r.id === id);
    if (!p.active) { try { await act("product_active", { id, active: true }); load(); } catch (e) { fail(e); } return; }
    const why = sel([["", "— " + t("choose") + " —"], ...DEACT.map(r => [r, tr(r)])]), note = inp("text", "", { placeholder: t("deactNote") });
    dialog(t("deactivate") + " · " + p.sku, h("div", {}, h("p", { text: t("deactQ") }), why, note), [{ text: t("deactivate"), icon: "archive",
      onclick: async () => { const r = why.value === "Diğer" ? (note.value.trim() ? "Diğer: " + note.value.trim() : "") : why.value;
        if (!r) { fail(t("deactNeed")); return false; } try { await act("product_active", { id, active: false, reason: r }); load(); } catch (e) { fail(e); return false; } } }]);
  })) : null;
  if (actB) actB.disabled = true;
  header(root, "products", can("catalog") ? [can("ifs") ? btn(t("ifsApproval"), "check", "", () => ifsApproval(() => load())) : null, excelImportButton("products", t("importX"), () => load()), btn(t("categories"), "tag", "", () => go("#/picklists/categories")),
    btn(tr("Ürünleri araştır"), "search", "", () => batchEnrichDialog(() => load())),
    xl, editB, actB, btn(t("newProduct"), "plus", "primary", () => productEdit(null))] : [xl]);
  live(() => load());                  // data saved elsewhere: reload
  const drawRows = () => {
    const shown = rows.filter(p => !statusFilter
      || (statusFilter === "NO_IFS" ? p.ifs_state !== "approved"
        : statusFilter === "SARF" ? Boolean(p.consumable)
        : p.status === statusFilter));
    cnt.textContent = statusFilter ? `${fmt(shown.length)} / ${fmt(rows.length)} ${t("products2")}` : `${fmt(rows.length)} ${t("products2")}`;
    tb.setRows(shown.map(p => ({ key: p.id, cls: p.active ? "" : "dim", cells: [p.sku, ifsCell(p), clip(p.brand), clip(modelOf(p)), p.name, tr(p.category) || "—", { t: p.specs, tip: p.specs, cls: "ell" },
      { t: fmt(p.ana), v: p.ana }, { t: fmt(p.kucuk), v: p.kucuk }, { t: fmt(p.area), v: p.area }, { node: p.status ? pill(p.status, tone(p.status)) : "", v: p.status },
      p.has_expiry || p.shelf_life_months ? t("expiryTracked") : p.has_expiry === false ? t("expiryFree") : "—", p.consumable || "—"] })), true);
    tb.sync();
  };
  const load = async () => {
    const revision = ++sequence, filters = { q, cat: catId, inactive: inactive ? "1" : "0" };
    xl.removeAttribute("href");
    const d = await rd("catalog", filters).catch(e => { fail(e); return null; });
    if (!d || revision !== sequence) return;
    xl.href = "/api/x/products?" + new URLSearchParams(filters);
    if (cat.options.length === 1) d.categories.forEach(c => cat.append(h("option", { value: c.id, text: c.name })));
    rows = d.rows;
    const nCrit = rows.filter(p => p.status === "KRİTİK").length;
    const nWarn = rows.filter(p => p.status === "UYARI").length;
    const nNoIfs = rows.filter(p => p.ifs_state !== "approved").length;
    const nSarf = rows.filter(p => p.consumable).length;
    kTotal.set(fmt(rows.length), inactive ? tr("Pasife alınanlar") : t("activeItems"));
    kCrit.set(fmt(nCrit), nWarn ? `${fmt(nWarn)} ${t("inWarning")}` : tr(nCrit ? "sipariş / transfer" : "kritik yok"), nCrit ? "danger" : nWarn ? "warning" : "success");
    kIfs.set(fmt(nNoIfs), tr(nNoIfs ? "onaylı IFS yok" : "tümü onaylı"), nNoIfs ? "warning" : "success");
    kSarf.set(fmt(nSarf), tr("Yalnız sarf"));
    drawRows();
  };
  cat.addEventListener("change", () => { catId = cat.value; load(); }); ina.input.addEventListener("change", () => { inactive = ina.input.checked; load(); });
  root.append(h("div", { class: "kpis" }, kTotal, kCrit, kIfs, kSarf),
    h("div", { class: "bar" }, srch(t("prodSearch"), v => { q = v; load(); }), cat, statusSeg, ina, cnt, infoB), card(null, null, null, tb.el));
  root.lastChild.classList.add("fill");
  await load();
  if (root.isConnected && openId === "new" && can("catalog")) productEdit(null);
  else if (root.isConnected && openId === "ifs") { if (can("ifs")) ifsApproval(() => load()); }
  else if (root.isConnected && openId && openId !== "new") productInfo(openId);
};
ROUTES.product = (root, id) => ROUTES.products(root, id);
async function productEdit(id, keep = {}, onSaved) {
  const d = await rd("product_form", id ? { id } : {}).catch(e => { fail(e); return null; }); if (!d) return;
  const p = d.product || { brand: "", model: "", name: "", unit: "adet", specs: {}, barcodes: [], addresses: [], alternatives: [], rules: {}, ...keep };
  const chooseValue = (values, current) => sel(["", ...new Set([...values, current].filter(Boolean))], current || "");
  const name = inp("text", p.raw_name ?? p.name), brand = chooseValue(d.brands, p.brand), code = inp("text", p.model);
  const browse = productSearchLink("");
  const syncBrowse = () => {
    const url = productSearchUrl({ brand: brand.value, model: code.value });
    if (url) browse.href = url;
    else browse.removeAttribute("href");
    browse.setAttribute("aria-disabled", String(!url));
  };
  code.addEventListener("input", syncBrowse);
  brand.addEventListener("change", syncBrowse);
  syncBrowse();
  const cat = sel([["", "— " + t("choose") + " —"], ...d.categories.map(c => [c.id, c.name])], p.category_id ?? ""), unit = sel(d.units.map(x => [x, tr(x)]), p.unit);
  const catSearch = inp("search", "", { placeholder: tr("Kategori adı veya kodu ara (ör. 02.2, rulman)…") });
  catSearch.addEventListener("input", () => {
    const q = searchFold(catSearch.value.trim());
    for (const o of cat.options) {
      o.hidden = !!q && o.value !== "" && o.value !== cat.value && !searchFold(o.text).includes(q);
    }
  });
  const catPicker = h("div", { class: "cat-picker" }, d.categories.length >= 12 ? catSearch : null, cat);
  const ifsStart = d.can_ifs ? d.ifs.code : d.ifs.request || d.ifs.code;
  const ifs = inp("text", id ? ifsStart : keep.ifs || "", { placeholder: t("ifsOptional"), maxlength: 40 });
  const ifsNote = d.can_ifs ? (d.ifs.request ? `${t("ifsApproval")}: ${d.ifs.request}` : "")
    : t({ pending: "ifsPending", approved: "ifsHave", none: "ifsNone" }[d.ifs.state]);
  const sup = chooseValue(d.suppliers, p.supplier), desc = h("textarea", { rows: 2 }); desc.value = p.description || "";
  const life = inp("number", p.shelf_life_months || 0, { min: 0 }), bars = h("textarea", { rows: 3 }); bars.value = (p.barcodes || []).join("\n");
  const expiryTracking = sel([["no", t("expiryFree")], ["yes", t("expiryTracked")]], p.has_expiry ? "yes" : "no");
  const updateExpiry = () => { life.disabled = expiryTracking.value !== "yes"; };
  expiryTracking.addEventListener("change", updateExpiry);
  updateExpiry();
  const alts = inp("text", (p.alternatives || []).join(", "));
  const photoFields = [1, 2, 3].map(slot => {
    const field = slot === 1 ? "photo" : "photo" + slot;
    const file = h("input", { type: "file", accept: "image/*" });
    const remove = chk(false, t("removePhoto"));
    return { slot, file, remove: remove.input, row: [t(["firstPhoto", "secondPhoto", "thirdPhoto"][slot - 1]),
      h("div", { class: "col" }, file, p[field] ? remove : null)] };
  });
  const specs = specEditor(d, () => cat.value);
  specs.load(p.specs);
  let chosenCategory = cat.value;
  cat.addEventListener("change", () => {
    try {
      const oldFields = d.categories.find(c => String(c.id) === chosenCategory)?.fields || [];
      const newFields = d.categories.find(c => String(c.id) === cat.value)?.fields || [];
      const values = specs.value();
      const conflicts = newFields.filter(f => {
        const old = oldFields.find(other => other.key === f.key);
        return old && values[f.key] !== undefined && (old.type !== f.type || (old.unit || "") !== (f.unit || ""));
      });
      if (conflicts.length) throw new Error(tr("Kategori değişince şu alanların türü veya birimi değişiyor: {}. Değerleri not edip bu alanları boşaltın.")
        .replace("{}", conflicts.map(f => f.label).join(", ")));
      specs.draw();
      chosenCategory = cat.value;
    } catch (e) {
      cat.value = chosenCategory;
      out.replaceChildren(msg("err", e.message));
    }
  });
  const addr = h("select", { multiple: true, size: 6 }, d.shelves.ANA.map(a => {
    const option = h("option", { value: a, text: a });
    option.selected = (p.addresses || []).includes(a);
    return option;
  }));
  const addrSearch = inp("search", "", { placeholder: t("shelfSearch") });   // a4, z12: case, dashes and spaces ignored
  addrSearch.addEventListener("input", () => { const q = addrSearch.value.toLowerCase().replace(/[^0-9a-zçğıöşü]/g, "");
    for (const o of addr.options)
      o.hidden = !!q && !o.selected && !o.value.split(":")[1].toLowerCase().replace(/[^0-9a-zçğıöşü]/g, "").includes(q); });
  const R = {}; for (const wh of ["ANA", "KUCUK"]) { const r = (p.rules || {})[wh] || {}; R[wh] = [inp("number", r.min ?? "", { min: 0, step: "any" }), inp("number", r.max ?? "", { min: 0, step: "any" })]; }
  const out = h("div");
  const more = h("details", { class: "more", open: !!id }, h("summary", { text: t("moreInfo") }),
    h("div", { class: "row" }, h("div", { class: "col" }, card(t("basic"), null, [], form([[t("supplier"), picklistControl("supplier", sup)], [t("description"), desc],
      [t("expiryTracking"), expiryTracking], [t("shelfLife"), life]])),
      d.can_rules ? card(t("rulesH"), null, [], form([[t("minAna"), R.ANA[0]], [t("maxAna"), R.ANA[1]], [t("minK"), R.KUCUK[0]], [t("maxK"), R.KUCUK[1]]])) : null,
      card(t("barcodes"), null, [], bars, form([[t("alts"), alts]]))),
    h("div", { class: "col" }, card(t("addresses"), null, [], addrSearch, form([[t("ana"), addr]])),
      card(t("photo"), null, [], form(photoFields.map(field => field.row))))));
  const like = id ? null : btn(t("likeBtn"), "copy", "", () => chooseProduct(async pid => {
    try {
      const q = (await rd("product_form", { id: pid })).product;       // never its name, model or codes
      cat.value = q.category_id ?? ""; chosenCategory = cat.value;
      brand.value = q.brand || ""; unit.value = q.unit; sup.value = q.supplier || "";
      for (const control of [brand, sup]) control.dispatchEvent(new Event("change"));
      expiryTracking.value = q.has_expiry ? "yes" : "no"; life.value = q.shelf_life_months || 0; updateExpiry();
      specs.load(q.specs); name.focus();
    } catch (e) { fail(e); }
  }));
  const pendingAiFields = new Map();
  const body = h("div", { class: "col" }, h("div", { class: "bar" }, h("span", { class: "muted", text: p.sku ? `${t("stockCode")}: ${p.sku}` : t("skuAuto") }), h("span", { class: "grow" }), like),
    h("div", { class: "row" }, h("div", { class: "col" }, card(t("basic"), null, [], form([[t("name") + " *", name], [t("category") + " *", catPicker],
      [t("brand"), picklistControl("brand", brand)],
      [t("modelL"), h("div", { class: "bar product-model-search" }, code, browse,
        btn(tr("Ürün araştır"), "search", "", () => openProductAiModal({
          name: name.value, brand: brand.value, code: code.value, description: desc.value,
          category_id: cat.value || null, unit: unit.value, specs: (() => { try { return specs.value(); } catch (_) { return {}; } })(),
        }, res => {
          if (res.name) name.value = res.name;
          if (res.brand) {
            if (![...brand.options].some(o => o.value === res.brand)) brand.append(h("option", { value: res.brand, text: res.brand }));
            brand.value = res.brand;
          }
          if (res.code) code.value = res.code;
          if (res.description) desc.value = res.description;
          if (res.category_id && !cat.value) { cat.value = String(res.category_id); cat.dispatchEvent(new Event("change")); }
          if (Object.keys(res.specs).length || res.new_category_fields.length) {
            let cur = {};
            try { cur = specs.value(); } catch (_) { cur = {}; }
            const target = d.categories.find(c => String(c.id) === cat.value);
            if (target) for (const field of res.new_category_fields) {
              if (target.fields.some(f => f.key === field.key) || Object.hasOwn(cur, field.key)) continue;
              target.fields.push(field);
              pendingAiFields.set(field.key, { ...field, category_id: target.id });
              cur[field.key] = field.value;
            }
            specs.load({ ...cur, ...res.specs });
            specs.draw();
          }
          toast(tr("Önerilen bilgiler forma uygulandı — kontrol edip Kaydet'e basın"), "ok");
        })))], [t("unit"), unit], [t("ifsL"), ifs]]),
      ifsNote ? h("div", { class: "muted small", text: ifsNote }) : null)),
      h("div", { class: "col" }, card(t("tech"), null, [], specs.el))), more, out);
  const submit = again => async () => {
    const bad = (text, el) => { out.replaceChildren(msg("err", text)); el?.focus(); return false; };
    if (name.value.trim().length < 3) return bad(t("nameRequired"), name);
    if (!cat.value) return bad(t("catRequired"), cat);
    let sp;
    try { sp = specs.value(); validateListChoice(brand); validateListChoice(sup); } catch (e) { return bad(e.message); }
    const b = { id: p.id, brand: brand.value, code: code.value, name: name.value, category_id: cat.value, unit: unit.value, supplier: sup.value, description: desc.value,
      has_expiry: expiryTracking.value === "yes", shelf_life_months: life.disabled ? 0 : life.value,
      specs: sp, barcodes: bars.value.split(/\n|,/).map(x => x.trim()).filter(Boolean), alternatives: alts.value.split(",").map(x => x.trim()).filter(Boolean),
      addresses: [...addr.selectedOptions].map(o => o.value) };
    if (ifs.value.trim() !== ifsStart) b.ifs = ifs.value.trim();      // untouched: neither the code nor a request changes
    if (pendingAiFields.size) b.ai_category_fields = [...pendingAiFields.values()]
      .filter(f => String(f.category_id) === cat.value && Object.hasOwn(sp, f.key));
    if (d.can_rules) b.rules = { ANA: { min: R.ANA[0].value, max: R.ANA[1].value }, KUCUK: { min: R.KUCUK[0].value, max: R.KUCUK[1].value } };
    try {
      const matches = await rd("product_matches", { id: p.id || 0, name: b.name, code: b.code, brand: b.brand, category_id: b.category_id });
      if (matches[0]?.duplicate) {
        const p = matches[0];
        return bad(tr("Bu marka ve model kayıtlı. Mevcut ürün kartını açın.") + ` ${p.sku} · ${p.title}`, code);
      }
      if (matches.length && !await askProductMatch(matches)) return false;
      const r = await act("product_save", b); p.id = r.id;
      for (const { slot, file, remove } of photoFields) {
        if (file.files[0] || remove.checked) {
          await act("product_photo", { id: r.id, slot, data: file.files[0] ? await fileB64(file.files[0]) : "" });
          file.value = ""; remove.checked = false;
        }
      }
      if (onSaved) onSaved({ id: r.id, sku: r.sku, name: b.name, unit: b.unit });
      if (CUR === "products") render();
    } catch (e) { return bad(e.message); }
    if (again) setTimeout(() => productEdit(null, { brand: b.brand, category_id: b.category_id, unit: b.unit }), 0);
  };
  dialog(id ? t("editProduct") : t("newProduct"), body, [...(id || onSaved ? [] : [{ text: t("saveNew"), icon: "plus", cls: "", onclick: submit(true) }]),
    { text: t("save"), icon: "check", onclick: submit(false) }], true);
}

function openProductAiModal(product, onApply) {
  let entries = [], latest = null, busy = false, apply;
  const status = h("p", { class: "muted small", role: "status" });
  const prompt = h("textarea", { rows: 4, readonly: true, "aria-label": tr("Hazır araştırma sorgusu") });
  const paste = h("textarea", { rows: 4, placeholder: tr("Araştırma yanıtını buraya yapıştırın.") });
  const preview = h("div", { class: "col" });
  const search = h("a", { class: "btn", target: "_blank", rel: "noopener noreferrer", text: tr("Google AI Arama’yı aç") });
  const chatgpt = h("a", { class: "btn", target: "_blank", rel: "noopener noreferrer", text: tr("ChatGPT’yi aç") });
  const copy = btn(tr("Sorguyu kopyala"), "copy", "", async () => {
    if (!prompt.value) return;
    prompt.focus();
    prompt.select();
    try {
      await navigator.clipboard.writeText(prompt.value);
      status.textContent = tr("Hazır soru panoya kopyalandı.");
    } catch (_) { status.textContent = tr("Seçili sorguyu Ctrl+C ile kopyalayın."); }
  });
  const sync = () => { apply.disabled = busy || !entries.some(row => row.control.checked); };
  const parse = btn(tr("Yanıtı ayrıştır"), "check", "", async () => {
    if (busy) return;
    busy = true;
    entries = [];
    latest = null;
    preview.replaceChildren();
    sync();
    try {
      const result = await api("w/ai_parse", { ...product, raw: paste.value });
      latest = result;
      const add = (kind, key, title, old, value, display = value) => {
        const control = h("input", { type: "checkbox", "aria-label": title, onchange: sync });
        entries.push({ kind, key, value, control, row: h("tr", {},
          h("td", {}, control), h("th", { scope: "row", text: title }), h("td", { text: old ?? "—" }),
          h("td", { text: display })) });
      };
      for (const [key, title] of [["name", "Ürün adı"], ["brand", "Marka"], ["code", "Model / üretici kodu"], ["description", "Açıklama"]]) {
        if (result[key] && result[key] !== product[key]) add("meta", key, tr(title), product[key] || "—", result[key]);
      }
      if (result.category_id && String(result.category_id) !== String(product.category_id))
        add("meta", "category_id", tr("Kategori"), "—", result.category_id, result.category_name);
      for (const [key, value] of Object.entries(result.specs || {})) {
        const old = product.specs?.[key];
        if (String(old ?? "") !== String(value)) add("spec", key, result.field_labels?.[key] || key, old, value);
      }
      for (const f of result.new_category_fields || [])
        add("field", f.key, "+ " + f.label, null, f, [f.value, f.unit].filter(Boolean).join(" "));
      const links = (result.sources || []).map(s => h("a", { href: s.url, target: "_blank", rel: "noopener", text: s.title }));
      preview.replaceChildren(entries.length ? h("div", { class: "tbl cap product-ai-preview" }, h("table", {},
        h("thead", {}, h("tr", {}, ["", tr("Alan"), tr("Mevcut"), tr("Önerilen")].map(x => h("th", { scope: "col", text: x })))),
        h("tbody", {}, entries.map(row => row.row)))) :
        h("p", { class: "muted", text: tr("Yanıtta aktarılabilecek yeni bilgi bulunamadı.") }));
      if (links.length) preview.append(h("div", { class: "bar" }, tr("Yanıttaki kaynaklar"), links));
      status.textContent = result.notes;
    } catch (error) { status.textContent = error.message; }
    finally { busy = false; sync(); }
  });
  const modal = dialog(tr("Ürün araştır"), h("div", { class: "col" },
    h("p", { class: "muted", text: tr("Hazır sorguyu Google AI Arama veya ChatGPT’de çalıştırın. Yanıtı yapıştırıp aktarılacak alanları seçin.") }),
    prompt, h("div", { class: "bar" }, copy, search, chatgpt,
      btn(tr("Malzemeyi ve özellikleri sor"), "search", "", () => openProductQuestion(product))),
    paste, h("div", { class: "bar" }, parse), status, preview), [{
    text: tr("Seçilenleri forma uygula"), icon: "check", onclick: () => {
      const approved = { specs: {}, new_category_fields: [] };
      for (const row of entries.filter(e => e.control.checked)) {
        if (row.kind === "meta") approved[row.key] = row.value;
        else if (row.kind === "spec") approved.specs[row.key] = row.value;
        else approved.new_category_fields.push(row.value);
      }
      if ((Object.keys(approved.specs).length || approved.new_category_fields.length) && !approved.category_id &&
          (!product.category_id || String(latest.category_id) !== String(product.category_id))) {
        status.textContent = tr("Teknik özellikleri aktarmak için bir kategori seçin.");
        return false;
      }
      approved.expected_fields = Object.fromEntries(Object.keys(approved.specs)
        .filter(key => Object.hasOwn(latest.field_schema || {}, key)).map(key => [key, latest.field_schema[key]]));
      onApply(approved);
    }
  }], true);
  apply = modal.box.querySelector(".dlg-actions button:last-child");
  sync();
  api("w/ai_prompt", product).then(result => {
    prompt.value = result.prompt;
    search.href = result.search_url;
    chatgpt.href = result.chatgpt_url;
  }).catch(error => { status.textContent = error.message; });
}

function openProductQuestion(product) {
  const topic = sel([["", tr("Parçayı tanı")]], "");
  topic.setAttribute("aria-label", tr("Özellik veya konu"));
  const guide = h("div", { class: "product-question-guide" });
  const status = h("p", { class: "muted small", role: "status" });
  const question = h("textarea", { rows: 3, maxlength: 1000, "aria-label": tr("Sorunuz"),
    placeholder: tr("Örn. Gövde malzemesini nasıl doğrularım? Bu değer çalışma sıcaklığına göre değişir mi?") });
  const prompt = h("textarea", { rows: 4, readonly: true, hidden: true, "aria-label": tr("Hazır sorgu") });
  const browser = h("a", { class: "btn", target: "_blank", rel: "noopener noreferrer", text: tr("Google AI Arama’yı aç") });
  const chatgpt = h("a", { class: "btn", target: "_blank", rel: "noopener noreferrer", text: tr("ChatGPT’yi aç") });
  const request = () => api("w/ai_product_question", { ...product, field: topic.value, question: question.value });
  let revision = 0;
  const refresh = async () => {
    const current = ++revision;
    prompt.hidden = true;
    try {
      const result = await request();
      if (current !== revision) return;
      if (topic.options.length === 1) {
        topic.replaceChildren(...result.topics.map(f => h("option", {
          value: f.key, text: [tr(f.label), f.unit && "(" + f.unit + ")"].filter(Boolean).join(" ")
        })));
      }
      browser.href = result.search_url;
      chatgpt.href = result.chatgpt_url;
      const attrs = [["Ne anlama gelir?", tr(result.meaning)], ["Neye göre değişir?", tr(result.depends)],
        ["Nereden doğrulanır?", tr(result.verify)], ["Uygun değer nasıl seçilir?", tr(result.selection)]];
      if (result.saved != null && result.saved !== "") attrs.unshift(["Karttaki değer", String(result.saved)]);
      guide.replaceChildren(h("dl", {}, attrs.flatMap(([key, value]) => [h("dt", { text: tr(key) }), h("dd", { text: value })])));
    } catch (error) { if (current === revision) status.textContent = error.message; }
  };
  topic.addEventListener("change", refresh);
  const copy = btn(tr("Soruyu kopyala"), "copy", "", async () => {
    try {
      prompt.value = (await request()).prompt;
      prompt.hidden = false;
      prompt.focus();
      prompt.select();
      await navigator.clipboard.writeText(prompt.value);
      status.textContent = tr("Hazır soru panoya kopyalandı.");
    } catch (error) { status.textContent = prompt.hidden ? error.message : tr("Seçili sorguyu Ctrl+C ile kopyalayın."); }
  });
  dialog(tr("Malzemeyi ve özellikleri sor"), h("div", { class: "col" },
    h("label", { class: "col" }, tr("Özellik veya konu"), topic), guide, question,
    h("div", { class: "bar" }, copy, browser, chatgpt), prompt, status), [], true);
  refresh();
}

function batchEnrichDialog(onDone) {
  const reviewed = new Map();
  const scope = sel([["missing_specs", tr("Teknik özelliği eksik ürünler")], ["any_missing", tr("Herhangi bir eksiği olanlar")],
    ["missing_brand", tr("Markası eksik ürünler")], ["all", tr("Tüm aktif ürünler")]], "missing_specs");
  const status = h("p", { class: "muted", role: "status" });
  const list = h("div", { class: "col" });
  const load = btn(tr("Ürünleri listele"), "search", "", async () => {
    load.disabled = true;
    try {
      const products = await rd("ai_batch_candidates", { scope: scope.value });
      list.replaceChildren(...products.map(product => {
        const undo = btn(tr("Ürün onayını kaldır"), "x", "ghost", () => {
          reviewed.delete(product.id);
          undo.hidden = true;
          status.textContent = tr("Onaylanan ürünler") + " · " + reviewed.size;
        });
        undo.hidden = !reviewed.has(product.id);
        const search = btn(tr("Seçili ürünü araştır"), "search", "", () => openProductAiModal(
          { ...product, code: product.model }, approved => {
            const changes = { ...approved, expected_category_id: product.category_id };
            reviewed.set(product.id, { id: product.id, changes, add_category_fields: !!approved.new_category_fields.length });
            status.textContent = tr("Onaylanan ürünler") + " · " + reviewed.size;
            undo.hidden = false;
          }));
        return h("div", { class: "bar" }, h("span", { class: "grow", text: product.sku + " · " + product.name }), search, undo);
      }));
    } catch (error) { status.textContent = error.message; }
    finally { load.disabled = false; }
  });
  dialog(tr("Ürünleri araştır"), h("div", { class: "col" }, h("div", { class: "bar" }, scope, load),
    status, list), [{ text: tr("Onaylananları kaydet"), icon: "check", onclick: async () => {
    if (!reviewed.size) return false;
    await act("ai_batch_apply", { items: [...reviewed.values()] });
    onDone?.();
  } }], true);
}

function specEditor(data, category) {                      // all technical properties in one list (as on the desktop)
  const plain = x => String(x).toLocaleLowerCase("tr").replace(/[^0-9a-zçğıöşü]/g, "");
  const known = () => {                                    // property → units ([] = from a list, [""] = number)
    const all = new Map();
    const put = (name, units) => {
      const first = [...all.keys()].find(k => plain(k) === plain(name));
      if (!first) all.set(name, units);
      else if (all.get(first).length && units.length) all.set(first, [...new Set([...all.get(first), ...units])]);
    };
    for (const group of Object.values(data.spec_presets)) for (const [name, units] of Object.entries(group)) put(name, units);
    for (const c of data.categories) for (const f of c.fields) put(f.label, f.type === "number" ? [f.unit || ""] : []);
    return all;
  };
  let values = {}, extra = new Map(), rows = [];
  const el = h("div", { class: "col" });
  const fields = () => data.categories.find(c => String(c.id) === String(category()))?.fields || [];
  const remember = () => {
    for (const r of rows) if (!r.number) validateListChoice(r.input);
    for (const r of rows) {
    const raw = r.input.value.trim();
    delete values[r.key];
    if (!raw) continue;
    const num = raw.replace(",", ".");
    values[r.key] = r.unit?.value ? `${raw} ${r.unit.value}` : r.number && /^[+-]?\d+(\.\d+)?$/.test(num) ? Number(num) : raw;
  } };
  const draw = () => {
    remember(); rows = [];
    const own = fields(), keys = new Set(own.map(f => f.key)), all = known();
    for (const k of Object.keys(values)) if (!keys.has(k) && !extra.has(k)) {
      const f = data.categories.flatMap(c => c.fields).find(x => x.key === k);
      extra.set(k, f ? (f.type === "number" ? [""] : []) : all.get(k) || []);
    }
    const line = (key, title, number, units, removable) => {
      let text = String(values[key] ?? ""), unit = null;
      const parts = /^([+-]?\d+(?:[.,]\d+)?)\s*(\S*)$/.exec(text);
      if (units.length && text && !parts) { number = false; units = []; }
      if (units.length) { unit = sel([...new Set([...units, parts?.[2]].filter(Boolean))], parts?.[2] || units[0]); if (parts) text = parts[1]; }
      const choices = [...new Set(["", ...(data.spec_values[key] || data.spec_choices[key] || []), text])];
      const input = number ? inp("text", text, { inputmode: "decimal" }) : sel(choices, text);
      rows.push({ key, title, input, unit, number });
      return [title, h("div", { class: "bar nowrap" }, number ? input : picklistControl("spec:" + key, input), unit,
        removable ? btn("", "trash", "", () => { remember(); rows = rows.filter(r => r.key !== key); delete values[key]; extra.delete(key); draw(); }) : null)];
    };
    const lines = own.map(f => line(f.key, f.label + (f.unit ? ` (${f.unit})` : ""), f.type === "number", [], false));
    for (const [k, units] of extra) if (!keys.has(k)) {
      const f = data.categories.flatMap(c => c.fields).find(x => x.key === k);
      lines.push(line(k, f ? f.label + (f.unit ? ` (${f.unit})` : "") : k, units.length > 0, units.filter(Boolean), true));
    }
    const taken = new Set([...own.map(f => plain(f.label)), ...[...extra.keys()].map(plain)]);
    const pick = sel([["", t("specPick")], ...[...all.keys()].filter(k => !taken.has(plain(k))).sort((a, b) => a.localeCompare(b, "tr")).map(k => [k, k])]);
    el.replaceChildren(h("div", { class: "muted small", text: t(category() || lines.length ? "specHint" : "specNoCat") }), form(lines),
      h("div", { class: "bar" }, pick, btn(t("add"), "plus", "", () => { if (!pick.value) return; remember(); extra.set(pick.value, all.get(pick.value)); draw(); }),
        category() ? btn(t("specNew"), "tag", "", newField) : null));
  };
  const newField = () => {
    const name = inp("text", "", { maxlength: 40 }), number = chk(false, t("specNumber")), unit = inp("text", "", { maxlength: 12, placeholder: "mm", disabled: true });
    number.input.addEventListener("change", () => { unit.disabled = !number.input.checked; });
    dialog(t("specNew"), form([[t("specName"), name], ["", number], [t("specUnit"), unit]]), [{ text: t("add"), icon: "check", onclick: async () => {
      const id = Number(category());
      const r = await act("category_field_add", { id, name: name.value, number: number.input.checked, unit: unit.value });
      remember(); data.categories.find(c => c.id === id).fields = r.fields; draw();
    } }]);
  };
  return { el, draw,
    load: specs => { rows = []; extra = new Map(); values = Object.fromEntries(Object.entries(specs || {}).filter(([, v]) => v !== null && v !== "")); draw(); },
    value: () => {
      remember();
      for (const r of rows) if (r.number && r.input.value.trim() && !/^[+-]?\d+([.,]\d+)?$/.test(r.input.value.trim())) {
        r.input.focus();
        throw new Error(`'${r.title}' ${t("numberField")}`);
      }
      return { ...values };
    } };
}
async function categoryEditor(root) {           // Lists → Kategoriler: properties row by row (name, type, unit)
  const list = await rd("categories");
  const names = [...new Set(list.flatMap(c => c.fields.map(f => f.label)))].sort((a, b) => a.localeCompare(b, LANG));
  const UNITS = ["mm", "cm", "m", "µm", "nm", "mm²", "inç", "kg", "g", "L", "mL", "L/dk", "m³/h", "sccm", "V", "A", "W", "kW", "Hz", "bar", "kPa", "°C", "Nm", "rpm", "ms", "dk", "saat", "ay", "GB", "Shore A", "adet"];
  const n = inp("text", "", { placeholder: tr("ör. Rulman, Pnömatik, Sensör") }), pre = inp("text", "", { maxlength: 16, placeholder: tr("ör. RLM veya 01.1.01 (boşsa addan üretilir)") });
  const rowsBox = h("div", { class: "col" }), preview = h("div", { class: "muted" }), out = h("div");
  let cur = null, rows = [], clean = "";
  const dl = h("datalist", { id: "cat-props" }, names.map(x => h("option", { value: x }))), du = h("datalist", { id: "cat-units" }, UNITS.map(x => h("option", { value: x })));
  const value = r => ({ label: r.name.value.trim(), type: r.type.value, unit: r.type.value === "number" ? r.unit.value.trim() : "" });
  const show = () => { const parts = rows.map(value).filter(v => v.label).map(v => v.type === "number" ? `${v.label} (${v.unit || tr("sayı")})` : `${v.label} ▾`);
    preview.textContent = tf("catPreview", { x: parts.length ? parts.join(" · ") : tr("teknik özellik sorulmaz") }); };
  const addRow = f => {
    const r = { name: inp("text", f ? f.label : "", { list: "cat-props", placeholder: tr("Özellik adı (ör. İç çap, Malzeme)") }),
      type: sel([["text", tr("Metin (listeden)")], ["number", tr("Sayı (birimli)")]], f && f.type === "number" ? "number" : "text"),
      unit: inp("text", f ? f.unit || "" : "", { list: "cat-units", placeholder: tr("birim"), style: "max-width:110px" }) };
    const sync = () => { r.unit.disabled = r.type.value !== "number"; show(); };
    r.el = h("div", { class: "bar nowrap" }, r.name, r.type, r.unit, btn("", "trash", "", () => { rows = rows.filter(x => x !== r); r.el.remove(); show(); }));
    [r.name, r.unit].forEach(x => x.addEventListener("input", show)); r.type.addEventListener("change", sync);
    rows.push(r); rowsBox.append(r.el); sync();
  };
  const load = c => { cur = c; n.value = c ? c.name : ""; pre.value = c ? c.prefix || "" : ""; rows = []; rowsBox.replaceChildren();
    (c ? c.fields : [null]).forEach(addRow); if (c && !c.fields.length) show(); out.replaceChildren(); clean = state(); };
  const state = () => JSON.stringify([n.value, pre.value, rows.map(value)]);
  const listRows = () => list.map(c => ({ key: c.id, cells: [c.prefix || "—", c.name, { t: c.products ?? 0, v: c.products ?? 0 }] }));
  const tb = table([{ t: t("prefix") }, { t: t("catName"), b: 1 }, { t: t("products"), n: 1 }], listRows(),
    { select: "single", onSelect: k => load(list.find(c => c.id === k[0])), detail: () => editor });
  live(async () => {                      // a save elsewhere: the list follows, edits in progress are never lost
    const now = await rd("categories");
    if (!root.isConnected) return;
    list.splice(0, list.length, ...now);
    tb.setRows(listRows(), true);
    const same = cur && list.find(c => c.id === cur.id);
    if (same && state() === clean) load(same);
  });
  const fieldsText = () => rows.map(value).filter(v => v.label).map(v => `${v.label}|${v.type === "number" ? "sayı" : "metin"}|${v.unit}`).join("\n");
  const save = btn(t("save"), "check", "primary", async () => { try { const r = await act("category_save", { id: cur && cur.id, name: n.value, prefix: pre.value, fields: fieldsText() });
      render(); } catch (e) { out.replaceChildren(msg("err", e.message)); } });
  const del = btn(tr("Kategoriyi sil"), "trash", "", async () => { if (!cur || !(await ask(tf("catDelQ", { x: cur.name })))) return;
    try { await act("category_delete", { id: cur.id }); render(); } catch (e) { out.replaceChildren(msg("err", e.message)); } });
  const editable = can("catalog"); [n, pre, save, del].forEach(x => x.disabled = !editable);
  const editor = card(null, null, [], form([[tr("Kategori adı"), n], [tr("Kod öneki"), pre]]),
      h("div", { class: "muted small", text: tr("Kod öneki: yeni ürünlerin stok kodu bu önekle başlar (ör. RLM-0001). Önek değişirse yalnız yeni ürünler etkilenir.") }),
      h("b", { text: tr("Teknik özellikler") }),
      h("div", { class: "muted small", text: tr("Bu kategorideki ürünlerin formunda sorulacak bilgiler. Metin: değer listeden seçilir (listeyi Teknik değerler bölümünde düzenlersiniz). Sayı: yalnız sayı girilir, birim sabittir (ör. İç çap · Sayı · mm).") }),
      rowsBox, dl, du, h("div", { class: "bar" }, btn(tr("Özellik ekle"), "plus", "", () => addRow(null))), preview, out,
      h("div", { class: "bar" }, del, h("span", { class: "grow" }), save));
  root.append(h("div", { class: "row fill" },
    h("div", { class: "w2" }, card(tr("Kategoriler"), tr("Bir kategori seçin ya da yeni ekleyin"), [], tb.el,
      btn(tr("Yeni kategori"), "plus", "", () => { tb.selectAll(false); load(null); reveal(editor, tb.el); }))),
    h("div", { class: "w3" }, editor)));
  if (list.length) { tb.select(list[0].id); load(list[0]); } else load(null);
}
async function categories() {
  const list = await rd("categories");
  const n = inp("text", ""), pre = inp("text", "", { maxlength: 16 }), f = h("textarea", { rows: 6 });
  let cur = null;
  const tb = table([{ t: t("catName"), b: 1 }, { t: t("prefix") }, { t: t("fields"), wrap: 1 }], list.map(c => ({ key: c.id, cells: [c.name, c.prefix || "—", c.fields.map(x => x.label).join(", ")] })),
    { select: "single", cap: 1, onSelect: k => { cur = list.find(c => c.id === k[0]); n.value = cur.name; pre.value = cur.prefix || ""; f.value = cur.fields_text || ""; } });
  dialog(t("categories"), h("div", { class: "row" }, h("div", { class: "w3" }, tb.el), h("div", { class: "w2 col" }, form([[t("catName"), n], [t("prefix"), pre]]), h("label", { class: "muted small", text: t("fields") }), f,
    h("div", { class: "bar" }, btn(t("newCat"), "plus", "", () => { cur = null; n.value = pre.value = f.value = ""; tb.selectAll(false); }),
      btn(t("delete"), "trash", "", async () => { if (!cur || !(await ask(t("delete") + " · " + cur.name))) return; try { await act("category_delete", { id: cur.id }); categories(); } catch (e) { fail(e); } })))),
    [{ text: t("save"), icon: "check", onclick: async () => { try { await act("category_save", { id: cur && cur.id, name: n.value, prefix: pre.value, fields: f.value }); categories(); } catch (e) { fail(e); return false; } } }], true);
}

// ================================================================ Kritik stok kuralları (tabloda doğrudan düzenleme)
function picklistNameDialog(kind, after, previous, initial) {
  const name = inp("text", previous || initial || "", { maxlength: 120, required: true });
  const warning = h("div", { role: "alert" });
  let acknowledged = "";
  const mayConfirm = kind !== "brand" || ME.role === "ADMIN";
  dialog(t(previous ? "listRename" : "listAdd"), h("div", {}, form([[t("name"), name]]), warning),
    [{ text: t("save"), icon: "check", onclick: async () => {
      if (!name.value.trim()) { name.reportValidity(); return false; }
      const r = await act("picklist_edit", { kind, action: previous ? "rename" : "add", old: previous,
        name: name.value, confirm_similar: mayConfirm && acknowledged === name.value, reuse_existing: initial !== undefined && !previous });
      if (r.similar) {
        acknowledged = name.value;
        warning.replaceChildren(msg("warn", mayConfirm ? t("listSimilarWarning") : tr("Benzer marka var. Listeden mevcut markayı seçin.")),
          h("div", { class: "bar" }, r.similar.map(match => btn(match, "check", "", async () => {
            if (previous) { name.value = match; return; }
            await after(match);
            warning.closest(".dlg")?.dispatchEvent(new Event("dismiss"));
          }))));
        return false;
      }
      await after(r.name);
    } }]);
}

const listSearch = new WeakMap();
const listKey = text => text.toLocaleLowerCase("tr").replaceAll("ı", "i").normalize("NFD")
  .replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]/g, "");

function validateListChoice(select) {
  const search = listSearch.get(select);
  if (!search?.value.trim()) return;
  const key = listKey(search.value);
  const matches = [...select.options].filter(option => option.value && key && listKey(option.text) === key);
  if (matches.length !== 1) {
    search.focus();
    throw new Error(tr("Listeden bir değer seçin veya aramayı temizleyin."));
  }
  select.value = matches[0].value;
  select.dispatchEvent(new Event("change"));
}

function askProductMatch(matches) {
  return new Promise(resolve => {
    const list = h("ul", {}, matches.map(p => h("li", { text: `${p.sku} · ${p.title}${p.active ? "" : ` (${tr("Pasif")})`}` })));
    const instruction = tr("Kayıtlı ürünleri kontrol edin. Farklı bir ürün olduğundan eminseniz devam edin.");
    const d = dialog(tr("Benzer ürün bulundu"), h("div", {}, h("p", { text: instruction }), list),
      [{ text: tr("Farklı ürünü kaydet"), onclick: () => resolve(true) }]);
    d.box.addEventListener("close", () => resolve(false), { once: true });
  });
}

function picklistControl(kind, select) {
  const search = inp("search", "", { placeholder: tr("Listede ara…"), "aria-label": tr("Listede ara…") });
  listSearch.set(select, search);
  const filter = () => {
    const term = listKey(search.value);
    for (const option of select.options)
      option.hidden = !!option.value && !option.selected && !listKey(option.text).includes(term);
  };
  search.addEventListener("input", filter);
  search.addEventListener("keydown", e => {
    if (e.key !== "Enter") return;
    e.preventDefault();
    try { validateListChoice(select); } catch { select.focus(); }
  });
  select.addEventListener("change", () => { search.value = ""; filter(); });
  const add = btn(t("add"), "plus", "", () => picklistNameDialog(kind, name => {
    if (![...select.options].some(option => option.value === name)) select.append(h("option", { value: name, text: name }));
    select.value = name;
    select.dispatchEvent(new Event("change"));
  }, undefined, search.value.trim()));
  return h("div", { class: "col" }, search, h("div", { class: "bar nowrap" }, select, add));
}

const LIST_SECTIONS = [["categories", "Kategoriler ve teknik özellikler", "Ürün türleri ve her türün teknik özellikleri (ör. Rulman: İç çap mm, Dış çap mm, Sızdırmazlık). Ürün formundaki Kategori listesi ve teknik bilgi alanları buradan gelir."],
  ["brand", "Markalar", "Ürün formundaki Marka listesi. Yeni marka eklerken benzer yazımlar (büyük / küçük harf, Türkçe harf, boşluk, nokta farkı) kontrol edilir."],
  ["supplier", "Tedarikçiler", "Ürün formundaki Tedarikçi listesi; eksik / sipariş listesinde tedarikçiye göre gruplanır."],
  ["consumable", "Sarf malzeme türleri", "Sürekli tüketilen malzeme türleri (kayış, bağlama plastiği, kimyasal…). Ürün formunda Sarf malzeme türü bu listeden seçilir; Ürünler'de Yalnız sarf süzgeci buna göredir."],
  ["spec", "Teknik değer seçenekleri", "Metin türündeki teknik özelliklerin seçilebilir değerleri (ör. Malzeme: NBR, Viton). Önce özelliği seçin. Sayı türündeki özellikler (çap, gerilim…) listeye girmez."],
  ["plate", "Makine etiketi (plaka) özellikleri", "Makine etiket bilgilerindeki özellik adları ve her özelliğin değer listesi (ör. Frekans: 50 Hz, 50/60 Hz). Makineler → makine penceresinde bu listeden seçilir."],
  ["equipment", "Ekipman türü, kişi ve yer", "Ekipman sayfasındaki Tür, Kimde ve Nerede listeleri. Kişilerde uygulamanın kullanıcıları hazır gelir; uygulamaya girmeyen kişiler buradan ya da ekipman penceresindeki + ile eklenir."],
  ["quality", "Eksik ürün bilgileri", "Eksik veya hatalı ürün bilgileri. Bir kontrolü seçin, sağdaki ürüne çift tıklayıp formda tamamlayın."],
  ["similar", "Benzer yazımları birleştir", "Aynı şeyin farklı yazımları (ör. 'Festo' / 'FESTO A.Ş.'). Bir grubu seçip Birleştir deyin: kalacak yazımı seçersiniz, kullanan ürünler de güncellenir."]];
ROUTES.picklists = async (root, tab = "categories", selectedKind = "") => {
  const tabs = LIST_SECTIONS.map(([key, title]) => [key, tr(title)]);
  if (!tabs.some(([key]) => key === tab)) tab = "categories";
  header(root, "picklists");
  const secInfo = LIST_SECTIONS.find(([key]) => key === tab);
  const openSection = key => go("#/picklists/" + key);
  const sectionTabs = seg(tabs, tab, openSection);
  sectionTabs.classList.add("picklist-section-tabs");
  const sectionSelect = sel(tabs, tab, { "aria-label": tr("Liste bölümü"), onchange: e => openSection(e.target.value) });
  sectionSelect.classList.add("picklist-section-select");
  const intro = h("div", {}, h("h3", { text: tr(secInfo[1]) }), h("div", { class: "muted", text: tr(secInfo[2]) }));
  if (tab === "categories") {
    root.append(sectionTabs, sectionSelect, intro);
    return categoryEditor(root);
  }
  const d = await rd("picklists", { tab, kind: selectedKind });
  if (!root.isConnected) return;
  const before = JSON.stringify(d);
  live(async () => {                      // redrawn only when these lists changed: a stock movement must not clear the selection
    const now = await rd("picklists", { tab, kind: selectedKind });
    if (root.isConnected && JSON.stringify(now) !== before) return render();
  });
  const path = kind => "#/picklists/" + tab + (kind ? "/" + encodeURIComponent(kind) : "");
  const actions = h("div", { class: "bar" }), rowActions = narrow() ? h("div", { class: "bar" }) : actions;
  const search = srch(t("searchPh"));
  const tableBox = h("div", { class: "col" });
  const eqTab = tab === "equipment", EQ_KINDS = ["eqtype", "person", "eqplace"];
  const productTable = table(eqTab ? [{ t: t("eqCode") }, { t: t("brand") }, { t: t("model") }, { t: t("eqName"), wrap: 1 }]
    : [{ t: t("stockCode") }, { t: t("brand") }, { t: t("maker") }, { t: t("product"), wrap: 1 }], [],
    { select: "single", onOpen: id => eqTab ? go("#/equipment") : productEdit(id) });
  const right = card(t("products"), "", [], rowActions === actions ? null : rowActions, productTable.el);
  let version = 0;
  const fillProducts = rows => productTable.setRows(rows.map(row => ({ key: row.id, cells: [row.sku, row.brand, modelOf(row), row.name] })));
  const quality = tab === "quality", similar = tab === "similar";
  const currentRows = quality ? d.rows : similar ? d.groups.map(group => ({
    name: group.map(x => x.name).join(" · "), uses: group.reduce((sum, x) => sum + x.uses, 0), group })) : d.rows;
  const refresh = () => render();
  async function selectRow(indices) {
    const token = ++version;
    const selected = currentRows[indices[0]];
    fillProducts([]);
    actions.replaceChildren();
    rowActions.replaceChildren();
    if (!quality && !similar) actions.append(btn(t("listAdd"), "plus", "primary", () => picklistNameDialog(d.kind, refresh)));
    if (!selected) return;
    if (quality) { fillProducts(selected.products); return; }
    if (similar) {
      const group = selected.group;
      const keep = sel(group.map(x => x.name), group[0].name);
      rowActions.append(btn(t("listMerge"), "check", "primary", () => dialog(t("listMerge"),
        form([[t("listKeep"), keep]]), [{ text: t("listMerge"), onclick: async () => {
          await act("picklist_edit", { action: "merge", kind: d.kind, keep: keep.value,
            others: group.map(x => x.name).filter(name => name !== keep.value) }); refresh();
        } }])));
      return;
    }
    if (!selected.builtin) {
      const row = selected;
      rowActions.append(btn(t("listRename"), "edit", "", () => picklistNameDialog(d.kind, refresh, row.name)),
        btn(t(row.active ? "deactivate" : "activate"), "archive", "", async () => {
          try { await act("picklist_edit", { action: "toggle", kind: d.kind, name: row.name, active: !row.active }); refresh(); }
          catch (error) { fail(error); }
        }));
    }
    const result = await rd("picklists", { tab, kind: d.kind, name: selected.name }).catch(() => null);
    if (result && token === version) fillProducts(result.products);
  }
  const listing = table([{ t: t("name"), wrap: 1 }, { t: t("listUsed"), n: 1 }, { t: t("status") }], [],
    { select: "single", onSelect: selectRow, detail: () => right });
  function filterRows() {
    const query = search.input.value.trim().toLocaleLowerCase(loc());
    listing.setRows(currentRows.map((row, i) => ({ row, i })).filter(({ row }) => row.name.toLocaleLowerCase(loc()).includes(query))
      .map(({ row, i }) => ({ key: i, cells: [{ t: tr(row.name), tip: row.hint ? tr(row.hint) : null },
        row.uses ?? row.products?.length ?? 0,
        quality ? { node: pill(tr(row.tone === "danger" ? "düzeltilmeli" : row.tone === "warning" ? "tamamlanmalı" : "önerilir"), row.tone) }
          : similar ? "—" : row.builtin ? t("listBuiltin") : tr(row.active ? "Aktif" : "Pasif")] })));
    selectRow([]);
  }
  const kind = (tab === "spec" || tab === "plate" || eqTab || similar) ? sel(d.options.filter(([key]) => similar ? !key.startsWith("plate") && !EQ_KINDS.includes(key)
    : tab === "plate" ? key.startsWith("plate") : eqTab ? EQ_KINDS.includes(key) : key.startsWith("spec:")).map(([key, text]) => [key, tr(text)]), d.kind) : null;
  if (kind) kind.addEventListener("change", () => go(path(kind.value)));
  search.input.addEventListener("input", debounce(filterRows));
  tableBox.append(listing.el);
  root.append(sectionTabs, sectionSelect, intro, h("div", { class: "bar" }, kind, search, actions),
    h("div", { class: "row fill" }, h("div", { class: "w2" }, card(null, null, [], tableBox)), h("div", { class: "w3" }, right)));
  filterRows();
  const wanted = quality ? currentRows.findIndex(row => row.key === selectedKind) : -1;     // #/picklists/quality/ifs
  if (wanted >= 0) listing.select(wanted, true);
};
ROUTES.rules = root => {
  let rows = [];
  const changed = new Map(), info = h("span", { class: "muted" });
  const saveB = btn(t("saveChanges"), "check", "primary", async () => {
    try { for (const [k, v] of changed) { const [pid, wh] = k.split("|"); await api("w/rule_set", { product_id: pid, wh, min: v[0].value, max: v[1].value }); }
      toast(`${changed.size} ✓`, "ok"); changed.clear(); load(); refreshShell(); } catch (e) { fail(e); }
  });
  const suggest = async () => {
    const rs = await rd("rule_suggest").catch(e => { fail(e); return null; }); if (!rs) return;
    const tb = table([{ t: t("product"), wrap: 1 }, { t: t("used2"), n: 1 }, { t: t("daily"), n: 1 }, { t: t("curMinMax") }, { t: t("sugMinMax"), b: 1 }],
      rs.map((r, i) => ({ key: i, cells: [`${r.sku} · ${r.name}`, { t: fmt(r.used), v: r.used }, { t: fmt(r.avg), v: r.avg }, r.cur_min == null ? "—" : `${fmt(r.cur_min)} / ${fmt(r.cur_max)}`, `${fmt(r.min)} / ${fmt(r.max)}`] })),
      { select: "multi", cap: 1 });
    tb.selectAll(true);
    dialog(t("sugTitle"), tb.el, [{ text: t("apply"), icon: "check", onclick: async () => { try { await act("rule_apply", { rows: tb.selected().map(i => rs[i]) }); load(); } catch (e) { fail(e); return false; } } }], true);
  };
  header(root, "rules", can("rules") ? [btn(t("suggest"), "trend", "", suggest), saveB] : []);
  const s = srch(t("ruleSearch"));
  const body = h("div", { class: "tbl" });
  const load = async () => {
    rows = await rd("rules", { q: s.input.value, all: "1" }).catch(e => { fail(e); return []; });
    const ed = (r, wh, i) => { const v = r[wh][i ? "max" : "min"], edited = changed.get(`${r.id}|${wh}`);
      const x = inp("number", edited ? edited[i].value : v ?? "", { min: 0, step: "any", disabled: !can("rules") });
      if (edited) edited[i] = x;                         // not saved yet: shown again after a search, Save reads this field
      x.addEventListener("input", () => { const k = `${r.id}|${wh}`; const pair = changed.get(k) || [null, null]; pair[i] = x; const o = pair[1 - i] || inp("number", r[wh][i ? "min" : "max"] ?? ""); pair[1 - i] = pair[1 - i] || o; changed.set(k, pair);
        info.textContent = `${changed.size} ${t("unsaved")}`; }); return x; };
    body.replaceChildren(h("table", {}, h("thead", {}, h("tr", {}, [t("product"), t("minAna"), t("maxAna"), t("minK"), t("maxK")].map(x => h("th", { text: x })))),
      h("tbody", {}, rows.slice(0, 600).map(r => h("tr", {}, h("td", { class: "wrap" }, h("b", { text: r.sku + "  " }), r.name), h("td", { "data-label": t("minAna") }, ed(r, "ANA", 0)), h("td", { "data-label": t("maxAna") }, ed(r, "ANA", 1)),
        h("td", { "data-label": t("minK") }, ed(r, "KUCUK", 0)), h("td", { "data-label": t("maxK") }, ed(r, "KUCUK", 1)))))));
  };
  s.input.addEventListener("input", debounce(load));
  root.append(h("div", { class: "bar" }, s, info), card(null, null, null, body));
  root.lastChild.classList.add("fill");
  load();
};

// ================================================================ Makineler
ROUTES.machines = async (root, openId) => {
  let d = await rd("machines"), cur = null;
  const s = srch(t("machSearch")), line = sel([["", t("allLines")], ...d.lines]);
  const tb = table([{ t: t("machine"), b: 1, wrap: 1 }, { t: t("line") + " · " + t("station"), wrap: 1 }, { t: t("parts"), n: 1 }], [], { select: "single", onSelect: k => show(k[0]), detail: () => right });
  const right = h("div", { class: "card" }, h("div", { class: "muted", text: t("pickMachine") }));
  const fill = () => { const q = s.input.value.toLocaleLowerCase(loc());
    tb.setRows(d.rows.filter(m => (!line.value || m.line === line.value) && (!q || `${m.name} ${m.line} ${m.station}`.toLocaleLowerCase(loc()).includes(q)))
      .map(m => ({ key: m.id, cls: m.active ? "" : "dim", cells: [m.name, [m.line, m.station, m.active ? "" : tr("Pasif")].filter(Boolean).join(" · ") || "—", { t: m.parts, v: m.parts }] })), true); };
  s.input.addEventListener("input", debounce(fill)); line.addEventListener("change", fill);
  const edit = m => {
    m = m || { name: "", line: "", station: "", maker: "", model: "", serial: "", note: "", active: true };
    const f = { name: inp("text", m.name), line: inp("text", m.line, { list: "m-lines" }), station: inp("text", m.station), maker: inp("text", m.maker), model: inp("text", m.model), serial: inp("text", m.serial), note: inp("text", m.note) };
    const pl = plateEditor(d.plate_props || [], m.id ? m.plate : Object.fromEntries((d.plate_default || []).map(k => [k, ""])));
    const pf = h("input", { type: "file", accept: "image/*" }), prm = chk(false, t("removePhoto"));
    const a = chk(m.active, t("active"));
    dialog(m.id ? m.name : t("newMachine"), h("div", {}, form([[t("machine"), f.name], [t("line"), h("div", {}, f.line, h("datalist", { id: "m-lines" }, d.lines.map(x => h("option", { value: x }))))],
      [t("station"), f.station], [t("makerM"), f.maker], [t("model"), f.model], [t("serial"), f.serial], [null, h("div", { class: "muted", text: t("plate") })],
      [null, pl.el], [t("platePhoto"), h("div", { class: "col" }, pf, m.photo ? prm : null)],
      [t("noteL"), f.note], [null, a]])),
      [{ text: t("save"), icon: "check", onclick: async () => { try { const r = await act("machine_save", { id: m.id, ...Object.fromEntries(Object.entries(f).map(([k, i]) => [k, i.value])), active: a.input.checked, plate: pl.value() });
        if (pf.files[0] || prm.input.checked) await act("machine_photo", { id: r.id, data: pf.files[0] ? await fileB64(pf.files[0]) : "" });
        d = await rd("machines"); fill(); tb.select(r.id, true); } catch (e) { fail(e); return false; } } }]);
  };
  async function show(id) {
    cur = d.rows.find(m => m.id === id); if (!cur) return;
    const parts = await rd("machine_parts", { id });
    const gap = r => r.interval == null ? "—" : r.interval === 0 ? t("notPeriodic") : tf("everyDays", { n: r.interval });
    const nextCell = r => !r.next ? "—" : { node: h("span", { class: r.status === "GECİKTİ" ? "tone-danger" : r.status === "YAKLAŞIYOR" ? "tone-warning" : "",
      text: `${day(r.next)} · ` + (r.days_left < 0 ? tf("daysLate", { n: -r.days_left }) : r.days_left === 0 ? t("todayW") : tf("daysLeft", { n: r.days_left })) }), v: r.days_left };
    const pt = table([{ t: t("stockCode"), b: 1 }, { t: t("product"), wrap: 1 }, { t: t("inStore"), n: 1 }, { t: t("used2"), n: 1 }, { t: t("lastChange") }, { t: t("avgGap"), n: 1 },
      { t: t("replaceGap") }, { t: t("nextReplace") }, { t: t("source") }],
      parts.map(r => ({ key: r.product_id, cells: [r.sku, r.name, { t: `${fmt(r.available)} ${tr(r.unit)}`, v: r.available }, { t: r.uses, v: r.uses }, day(r.last), { t: r.avg_days == null ? "—" : tf("eqDays", { n: r.avg_days }), v: r.avg_days ?? -1 },
        gap(r), nextCell(r), tr(r.source)] })),
      { select: "single", onOpen: productInfo });
    const setParts = async ids => { try { await act("machine_parts_set", { id: cur.id, product_ids: ids }); d = await rd("machines"); fill(); show(cur.id); } catch (e) { fail(e); } };
    put(right, h("div", { class: "hd" }, h("div", { class: "tt" }, h("b", { text: t("fitParts") }), h("div", { class: "sub", text: t("fitSub") }))),
      h("h3", { text: cur.name }), h("div", { class: "muted", text: [cur.line, cur.station, cur.maker, cur.model, cur.serial].filter(Boolean).join(" · ") }),
      h("div", { class: "muted", text: Object.entries(cur.plate || {}).map(([k, v]) => k + ": " + v).join(" · ") }),
      cur.photo ? h("a", { href: `/api/photo?kind=machine&id=${cur.id}&v=${encodeURIComponent(cur.photo)}`, target: "_blank", title: t("platePhoto") },
        h("img", { src: `/api/photo?kind=machine&id=${cur.id}&v=${encodeURIComponent(cur.photo)}`, alt: t("platePhoto"), style: "max-height:120px;max-width:220px;border-radius:8px;margin:6px 0" })) : null, pt.el,
      d.can_edit ? h("div", { class: "bar" }, btn(t("addFit"), "plus", "", () => pickProduct(p => setParts([...parts.map(x => x.product_id), p.id]))),
        btn(t("remove"), "trash", "", () => selRow(pt, k => setParts(parts.filter(x => x.product_id !== k).map(x => x.product_id)))),
        btn(t("replaceGap") + "…", "clock", "", () => selRow(pt, k => {
          const r = parts.find(x => x.product_id === k);
          const opts = [["", t("notSet")], ["0", t("notPeriodic")], ...[30, 60, 90, 180, 365].map(n => [String(n), tf("everyDays", { n })])];
          if (r.interval > 0 && ![30, 60, 90, 180, 365].includes(r.interval)) opts.push([String(r.interval), tf("everyDays", { n: r.interval })]);
          const pick = sel(opts, r.interval == null ? "" : String(r.interval)), other = inp("number", "", { min: 1, max: 3650, placeholder: t("otherDays") });
          dialog(t("replaceGap"), h("div", {}, h("p", { text: `${cur.name} · ${r.sku} ${r.name}` }), h("p", { class: "muted", text: t("replaceQ") }), pick, other),
            [{ text: t("save"), icon: "check", primary: true, onclick: async () => {
              const days = other.value ? other.value : pick.value;
              try { await act("machine_part_interval", { id: cur.id, product_id: k, days }); show(cur.id); } catch (e) { fail(e); return false; } } }]);
        })), h("span", { class: "grow" }),
        can("operate") ? btn(t("toUse"), "upload", "primary", () => go("#/operations/issue")) : null) : null, h("div", { class: "muted small", text: t("fitNote") }));
  }
  header(root, "machines");
  root.append(h("div", { class: "row fill" }, h("div", { class: "w2" }, card(t("machList"), t("machListSub"), [], h("div", { class: "bar" }, s, line), tb.el,
    d.can_edit ? h("div", { class: "bar" }, btn(t("newMachine"), "plus", "primary", () => edit(null)), btn(t("edit"), "edit", "", () => cur && edit(cur))) : null)), h("div", { class: "w3" }, right)));
  fill();
  if (openId) tb.select(Number(openId), true);
  else if (d.rows.length && matchMedia("(min-width: 901px)").matches) tb.select(d.rows[0].id, true);   // never an empty right side
};
ROUTES.machine = (root, id) => ROUTES.machines(root, id);

// ================================================================ Ekipman (yalnız bilgi; masaüstünde düzenlenir)
ROUTES.equipment = async (root, view = "all") => {
  if (!["all", "person", "place", "cal"].includes(view)) view = "all";
  const d = await rd("equipment");
  if (!root.isConnected) return;
  let cur = null;
  const S = d.summary;
  const s = srch(t("eqSearch")), who = sel([]), type = sel([]), scrap = chk(false, t("eqScrap"));
  const types = [...new Set(d.rows.map(r => r.type).filter(Boolean))].sort((a, b) => a.localeCompare(b, LANG));
  type.replaceChildren(...[["", t("eqAllTypes")], ...types.map(x => [x, x])].map(([v, l]) => h("option", { value: v, text: l })));
  const fillWho = () => {
    const counts = {};
    if (view === "person" || view === "place") d.rows.forEach(r => { if (r.status !== "HURDA" && r[view]) counts[r[view]] = (counts[r[view]] || 0) + 1; });
    who.replaceChildren(...[["", t(view === "person" ? "eqAllPeople" : "eqAllPlaces")],
      ...Object.keys(counts).sort((a, b) => a.localeCompare(b, LANG)).map(n => [n, `${n} (${counts[n]})`])].map(([v, l]) => h("option", { value: v, text: l })));
    who.hidden = !(view === "person" || view === "place");
  };
  const calLeft = r => r.cal_days_left == null ? "" : r.cal_days_left < 0 ? tf("eqDaysPast", { n: -r.cal_days_left }) : tf("eqDays", { n: r.cal_days_left });
  const calCell = r => !r.cal_next ? "—" : { node: h("span", { class: r.cal_status === "GECİKTİ" ? "tone-danger b" : r.cal_status === "YAKLAŞIYOR" ? "tone-warning b" : "",
    text: day(r.cal_next), title: calLeft(r) }), v: r.cal_days_left ?? 99999 };
  const tone = { KULLANIMDA: "success", ARIZALI: "danger", BAKIMDA: "warning", HURDA: "" };
  const tb = table([{ t: t("eqCode"), b: 1 }, { t: t("eqName"), wrap: 1 }, { t: t("eqWho") },
    { t: t("eqWhere") }, { t: t("eqCalCol") }, { t: t("eqStatus") }], [], { select: "single", onSelect: k => show(k[0]), detail: () => right, empty: d.rows.length ? t("eqNoMatch") : t("eqNone") });
  const right = h("div", { class: "card" }, h("div", { class: "muted", text: t("eqPick") }));
  const fill = () => {
    const q = s.input.value.trim().toLocaleLowerCase(loc());
    let rows = d.rows.filter(r => (scrap.input.checked || r.status !== "HURDA") && (!type.value || r.type === type.value)
      && (view !== "cal" || r.cal_next) && (view === "all" || view === "cal" || (r[view] && (!who.value || r[view] === who.value)))
      && (!q || [r.code, r.name, r.serial, r.model, r.brand, r.person, r.place, r.type].join(" ").toLocaleLowerCase(loc()).includes(q)));
    if (view === "person" || view === "place") rows = [...rows].sort((a, b) => a[view].localeCompare(b[view], LANG) || a.code.localeCompare(b.code));
    if (view === "cal") rows = [...rows].sort((a, b) => a.cal_next.localeCompare(b.cal_next));
    tb.setRows(rows.map(r => ({ key: r.id, cls: r.status === "HURDA" ? "dim" : "", cells: [r.code, r.name + (r.qty > 1 ? `  ×${r.qty}` : ""), r.person || "—",
      r.place || "—", calCell(r), { node: pill(r.status_text, tone[r.status]) }] })), true);
    const exact = rows.find(r => q && r.code.toLocaleLowerCase(loc()) === q);         // a scanned label: open it
    if (exact) tb.select(exact.id, true);
    else if (rows.length && !rows.some(r => r.id === cur?.id) && matchMedia("(min-width: 901px)").matches) tb.select(rows[0].id, true);
  };
  async function show(id) {
    cur = d.rows.find(r => r.id === id); if (!cur) return;
    const hist = await rd("equipment_history", { id }).catch(() => []);
    const ph = n => `/api/photo?kind=equipment&id=${cur.id}&name=${encodeURIComponent(n)}`;
    const info = [[t("eqWho"), cur.person], [t("eqWhere"), cur.place], [t("eqQty"), String(cur.qty)], [t("eqStatus"), tr(cur.status_text)],
      [t("eqAcquired"), day(cur.acquired)], ...(cur.cal_next || cur.cal_last ? [[t("eqCalLast"), day(cur.cal_last)], [t("eqCalNext"), day(cur.cal_next) + (cur.cal_status ? " · " + calLeft(cur) : "")]] : []),
      ...(cur.cal_cert ? [[t("eqCert"), cur.cal_cert]] : []), ...(cur.note ? [[t("eqNote"), cur.note]] : [])];
    put(right, h("div", { class: "hd" }, h("div", { class: "tt" }, h("b", { text: t("eqDetail") }), h("div", { class: "sub", text: t("eqDetailSub") }))),
      h("h3", { text: `${cur.code} · ${cur.name}` }),
      h("div", { class: "muted", text: [cur.type, [cur.brand, cur.model].filter(Boolean).join(" "), cur.serial ? "SN " + cur.serial : ""].filter(Boolean).join(" · ") }),
      cur.photos.length ? h("div", { class: "bar" }, cur.photos.map(n => h("a", { href: ph(n), target: "_blank" },
        h("img", { src: ph(n), alt: cur.name, style: "max-height:110px;max-width:150px;border-radius:8px;margin:6px 0" })))) : null,
      form(info.map(([a, b]) => [a, h("div", { text: b || "—" })])),
      h("div", { class: "muted", text: t("eqHistory") }),
      table([{ t: t("eqWhen") }, { t: t("eqChange"), wrap: 1 }, { t: t("eqUser") }], hist.map(x => ({ cells: [day(x.ts), tr(x.text), x.user || "—"] }))).el);
  }
  header(root, "equipment");
  const kEqTotal = kpi(tr("Toplam ekipman"), "tool", "primary", () => go("#/equipment/all"));
  const kEqPerson = kpi(tr("Kişilerde"), "users", "success", () => go("#/equipment/person"));
  const kEqBroken = kpi(tr("Arızalı / bakımda"), "alert", "warning");
  const kEqCal = kpi(tr("Kalibrasyon"), "clock", "danger", () => go("#/equipment/cal"));
  kEqTotal.set(fmt(S.total), `${fmt(S.pieces)} ${tr("adet")}`);
  kEqPerson.set(fmt(S.person), tr(S.person ? "zimmetli / kişilerde" : "kimsede değil"));
  kEqBroken.set(fmt(S.broken), tr(S.broken ? "ilgilenilmeli" : "tümü kullanımda"), S.broken ? "danger" : "success");
  const calAlerts = S.cal_late + S.cal_soon;
  kEqCal.set(fmt(calAlerts), S.cal_late ? tf("eqCalLate", { n: S.cal_late }) : S.cal_soon ? tf("eqCalSoon", { n: S.cal_soon }) : tr("geciken yok"),
    S.cal_late ? "danger" : S.cal_soon ? "warning" : "success");
  const views = [["all", t("eqAll")], ["person", t("eqPerson")], ["place", t("eqPlace")], ["cal", t("eqCal")]];
  const sum = [tf("eqSum", { n: S.total, p: S.pieces, w: S.person }), S.broken ? tf("eqBroken", { n: S.broken }) : "",
    S.cal_late ? tf("eqCalLate", { n: S.cal_late }) : "", S.cal_soon ? tf("eqCalSoon", { n: S.cal_soon }) : ""].filter(Boolean).join(" · ");
  root.append(h("div", { class: "kpis" }, kEqTotal, kEqPerson, kEqBroken, kEqCal), seg(views, view, v => go("#/equipment/" + v)),
    h("div", { class: "row fill" }, h("div", { class: "w3" }, card(t("eqList"), t("eqListSub"), [], h("div", { class: "bar" }, s, who, type, scrap),
      h("div", { class: "muted small", text: sum }), tb.el, h("div", { class: "muted small", text: t("eqEditDesk") }))), h("div", { class: "w2" }, right)));
  fillWho();
  s.input.addEventListener("input", debounce(fill)); [who, type].forEach(x => x.addEventListener("change", fill)); scrap.input.addEventListener("change", fill);
  fill();
};

// ================================================================ Kullanıcılar
ROUTES.users = async (root, tab = "list") => {
  const d = await rd("users");
  const K = [kpi(t("kUsers"), "users", "primary"), kpi(t("kActive"), "user-check", "success"), kpi(t("kLocked"), "lock", "danger"), kpi(t("kPw"), "alert", "warning")];
  const act_ = d.rows.filter(x => x.active).length, lock = d.rows.filter(x => x.locked).length, pw = d.rows.filter(x => x.must_change).length;
  K[0].set(fmt(d.rows.length), t("accounts")); K[1].set(fmt(act_), `${d.rows.length - act_} ${t("passives")}`); K[2].set(fmt(lock), lock ? "" : t("noLocked")); K[3].set(fmt(pw), "");
  const pwShow = r => r && r.password && info(t("tempPw"), h("h2", { text: r.password }));
  const edit = x => {
    const isNew = !x; x = x || { username: "", full_name: "", role: "OPERATOR", active: true, must_change: true, web_access: false };
    const un = inp("text", x.username, { disabled: !isNew }), fn = inp("text", x.full_name), role = sel(d.roles.map(r => [r.key, tr(r.label)]), x.role);
    const ac = chk(x.active, t("accActive")), mc = chk(x.must_change, t("mustChange")), wa = chk(x.web_access, t("webAccess"));
    dialog(isNew ? t("newUser") : x.username, form([[t("kUsers"), un], [t("fullName"), fn], [t("role"), role], isNew ? null : [null, ac], isNew ? null : [null, mc], [null, wa]]),
      [{ text: t("save"), icon: "check", onclick: async () => { try {
        if (isNew) pwShow(await act("user_create", { username: un.value, full_name: fn.value, role: role.value, web_access: wa.input.checked }));
        else await act("user_update", { id: x.id, full_name: fn.value, role: role.value, active: ac.input.checked, must_change: mc.input.checked, web_access: wa.input.checked });
        render(); } catch (e) { fail(e); return false; } } }]);
  };
  header(root, "users", [btn(t("newUser"), "plus", "primary", () => edit(null))]);
  root.append(h("div", { class: "kpis" }, K), h("div", { class: "bar" }, seg([["list", t("tUsers")], ["roles", t("tRoles")], ["audit", t("tAudit")]], tab, v => go("#/users/" + v))));
  if (tab === "roles") {
    root.append(card(null, null, null, table([{ t: t("perm"), wrap: 1 }, ...d.roles.map(r => ({ t: tr(r.label), c: 1 }))],
      d.matrix.map((m, i) => ({ key: i, cells: [tr(m.perm), ...d.roles.map(r => ({ node: m.roles[r.key] ? h("b", { class: "tone-success", text: "✓" }) : h("span", { class: "faint", text: "—" }) }))] }))).el,
      ...d.roles.map(r => h("div", { class: "small" }, h("b", { text: tr(r.label) + ": " }), tr(r.info)))));
    return;
  }
  if (tab === "audit") return auditLog(root, false);     // the Audit log page itself (date range, search)
  const s = srch(t("userSearch")), role = sel([["", t("allRoles")], ...d.roles.map(r => [r.key, tr(r.label)])]);
  const detail = h("div", { class: "card" }, h("b", { text: t("detailCard") }), h("div", { class: "muted", text: t("pickUser") }));
  const tb = table([{ t: t("kUsers"), b: 1 }, { t: t("fullName") }, { t: t("role") }, { t: t("status") }, { t: t("lastLogin") }, { t: t("d30b"), n: 1 }], [], { select: "single", onSelect: k => show(k[0]), detail: () => detail });
  const fill = () => { const q = s.input.value.toLocaleLowerCase(loc());
    tb.setRows(d.rows.filter(x => (!role.value || x.role === role.value) && (!q || `${x.username} ${x.full_name}`.toLocaleLowerCase(loc()).includes(q)))
      .map(x => ({ key: x.id, cells: [x.username, x.full_name, tr(x.role_label), { node: h("b", { class: x.status === "Aktif" ? "tone-success" : x.status === "Kilitli" ? "tone-danger" : "tone-warning", text: tr(x.status) }), v: x.status },
        dt(x.last_login), { t: x.moves_30d, v: x.moves_30d }] })), true); };
  s.input.addEventListener("input", debounce(fill)); role.addEventListener("change", fill);
  async function show(id) {
    const x = d.rows.find(r => r.id === id), acts = await rd("user_activity", { username: x.username }).catch(() => []);
    const ri = d.roles.find(r => r.key === x.role) || {};
    detail.replaceChildren(h("b", { text: t("detailCard") }), h("h3", { text: x.full_name }), h("div", { class: "muted small", text: `${x.username} · ${t("created")} ${day(x.created_at)} · ${t("lastLogin").toLowerCase()} ${dt(x.last_login)}` }),
      h("div", { class: "bar" }, pill(x.role_label, "primary"), pill(x.status, x.status === "Aktif" ? "success" : "warning"), x.web_access ? pill("Web", "primary") : null),
      h("div", { class: "small", text: tr(ri.info || "") }), h("b", { text: t("recentAct") }),
      acts.length ? h("div", { class: "list small scrollbox" }, acts.map(a => h("div", {}, h("span", { class: "muted", text: dts(a.ts) + "  " }), tr(a.text)))) : h("div", { class: "muted", text: t("noAct") }));
  }
  const withSel = fn => () => selRow(tb, async id => { try { await fn(d.rows.find(r => r.id === id)); } catch (e) { fail(e); } });
  root.append(h("div", { class: "row fill" }, h("div", { class: "w3" }, card(null, null, null, h("div", { class: "bar" }, s, role), tb.el,
    h("div", { class: "bar" }, btn(t("edit"), "edit", "", withSel(edit)), btn(t("resetPw"), "lock", "", withSel(async x => pwShow(await act("user_reset", { id: x.id })))),
      btn(t("unlock"), "unlock", "", withSel(async x => { await act("user_unlock", { id: x.id }); render(); })),
      btn(t("deactivate"), "archive", "", withSel(async x => { await act("user_update", { id: x.id, full_name: x.full_name, role: x.role, active: !x.active, must_change: x.must_change, web_access: x.web_access }); render(); })),
      h("span", { class: "grow" }), btn(t("delete"), "trash", "danger", withSel(async x => { if (await ask(t("delete") + " · " + x.username)) { await act("user_delete", { id: x.id }); render(); } }))))),
    h("div", { class: "w2" }, detail)));
  fill();
};
