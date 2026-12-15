// Copyright (c) 2026 Selim Birincioğlu. MIT License.
// Depo Yönetimi web arayüzü — masaüstü programın aynısı (sol menü, üst çubuk, uyarı bantları, sayfalar).
// Core: the desktop widgets as web components (button, segmented, card, KPI card, table, dialog), shell and router.
// Data is always written with textContent (never innerHTML): no script can come in through product names etc.
"use strict";

// ---------------------------------------------------------------- texts (Turkish source; English from the app)
const L = {
  connecting: "Sunucuya bağlanılıyor…", retry: "Tekrar dene", pageUnavailable: "Sayfa yüklenemedi",
  loginWorking: "Giriş yapılıyor…", showPassword: "Parolayı göster", hidePassword: "Parolayı gizle", showShort: "Göster", hideShort: "Gizle",
  skipNavigation: "İçeriğe geç", closeMenu: "Menüyü kapat",
  expiryTracked: "SKT var", expiryFree: "SKT'siz", expiryTracking: "SKT takibi",
  firstPhoto: "Ana fotoğraf", secondPhoto: "Ürün etiketi", thirdPhoto: "Tedarikçi etiketi",
  shortcuts: "Klavye kısayolları", refresh: "Yenile",
  tableSort: "Tabloyu sırala", defaultOrder: "Varsayılan sıra", sortAscending: "Artan", sortDescending: "Azalan",
  app: "Depo Yönetimi", user: "Kullanıcı adı", pass: "Parola", signIn: "Giriş yap", signOut: "Çıkış",
  changePass: "Parolamı değiştir", oldPass: "Mevcut parola", newPass: "Yeni parola", confirmPass: "Yeni parola (tekrar)",
  passMismatch: "Yeni parolalar eşleşmiyor", passChanged: "Parola değiştirildi",
  signInHint: "Masaüstü uygulamadaki kullanıcı adı ve parolanız. Web izni Kullanıcılar ekranından verilir.",
  certHelp: "Tarayıcı 'bağlantı gizli değil' mi diyor? Bu cihaza sertifikayı kurun",
  takeoverQ: "Diğer oturum kapatılıp buradan girilsin mi? (Oradaki kaydedilmemiş işlem kaybolur.)",
  takeoverOk: "Kapat ve gir",
  searchPh: "Ara: menü, işlem, rapor, ürün, adres…",
  themeDark: "Koyu tema", themeLight: "Açık tema", notes: "Bildirimler", noNotes: "Bekleyen iş yok",
  smallLow: "Küçük depo:", smallLowT: "ürün düşük — transfer edin", ifsTop: "IFS kodu:", ifsTopNone: "üründe yok", ifsTopWait: "kod onay bekliyor", ifsTopShow: "Eksikleri göster", mainCrit: "Ana depo:", mainCritT: "ürün kritik — satın alma gerekli",
  transferBtn: "Transfer et", shortage: "Eksik listesi", hideToday: "Bugün gizle", help: "Bu sayfa nasıl kullanılır?",
  close: "Kapat", ok: "Tamam", cancel: "Vazgeç", sure: "Emin misiniz?", save: "Kaydet", loading: "Yükleniyor…",
  noResults: "Sonuç yok", conn: "Bağlantı hatası — sunucuya ulaşılamıyor", pages: "Sayfalar", products: "Ürünler",
  offline: "Sunucuya ulaşılamıyor. Ekrandaki bilgiler güncel olmayabilir.",
  dashboardStale: "Panel güncellenemedi. Son yüklenen bilgiler gösteriliyor.",
  stockStale: "Stok listesi yenilenemedi. Son alınan miktarlar gösteriliyor.",
  invalidResponse: "Sunucudan geçerli bir yanıt alınamadı.",
  unconfirmedSave: "İşlemin sonucu doğrulanamadı. Tekrar denemeden önce kayıtları kontrol edin.",
  stockSending: "Kayıt sunucuya gönderiliyor…",
  stockPending: "Kayıt sonucu henüz bilinmiyor. Miktar korundu. Bağlantı gelince aynı işlemi tekrar deneyin.",
  stockRetry: "Aynı kaydı tekrar dene",
  scanNext: "Sonraki etiketi okut",
  cameraScan: "Barkod okut",
  countLines: "Sayım satırları",
  camera: "Kamera", camNo: "Bu tarayıcı kamerayla okumayı desteklemiyor — Chrome / Edge kullanın veya el okuyucu ile okutun.",
  camInsecure: "Kamera için güvenli bağlantı gerekli: bu cihaza sertifikayı bir kez kurun (giriş ekranındaki bağlantı ya da /ca) ve adresi https:// ile açın.",
  camHint: "Etiketi çerçeveye getirin", camRead: "Okundu: {x}",
  camDenied: "Kameraya izin verilmedi. Adres çubuğundaki kilit / ayarlar simgesi → İzinler → Kamera → İzin ver, sonra yeniden deneyin.",
  camNone: "Bu cihazda kullanılabilir kamera bulunamadı.",
  camBusy: "Kamera başka bir uygulamada açık; o uygulamayı kapatıp yeniden deneyin.",
  camFail: "Kamera açılamadı.",
  pick: "Ürün seç", pickPh: "Stok kodu, ad, marka, üretici kodu…", total: "Toplam", rows: "satır", records: "kayıt",
  edit: "Düzenle", photo: "Fotoğraf", techInfo: "Teknik bilgiler", stockInStore: "Depodaki stok", recent: "Son hareketler",
  rulesMachines: "Kurallar ve makineler", ana: "Ana depo", kucuk: "Küçük depo", area: "Ekipman alanında", place: "Adres",
  wh: "Depo", kind: "Yer", lot: "Parti", qty: "Miktar", expiry: "SKT", date: "Tarih", op: "İşlem", from: "Nereden", to: "Nereye",
  userH: "Kullanıcı", noLot: "partisiz", noStock: "Depoda stoğu yok", lastMove: "Son hareket", productInfo: "Ürün bilgisi",
  productBrowserSearch: "Tarayıcıda ara",
  mobileShortcuts: "Mobil kısayollar", mobileHome: "Özet", stockNavShort: "Stok", mobileParts: "Parçalar", mobileField: "Saha", mobileArea: "Alana ver", mobileCount: "Sayım",
  forgotPass: "Parolamı unuttum?", forgotTitle: "Parola kurtarma",
  forgotHint: "Yönetici onayıyla geçici parola oluşturun; ilk girişte yeni parolanızı belirlersiniz",
  forgotTarget: "Parolası sıfırlanacak kullanıcı adı", forgotAdmin: "Yönetici kullanıcı adı",
  forgotAdminPw: "Yönetici parolası", forgotNewPw: "Geçici parola", forgotGen: "Oluştur",
  forgotSubmit: "Parolayı sıfırla", forgotDone: "Parola sıfırlandı",
  forgotOther: "Yönetici yanınızda değilse, sistem yöneticiniz Kullanıcılar → Parola sıfırla ekranından geçici parola oluşturabilir.",
  definedShelves: "Tanımlı raflar", machines: "Kullanıldığı makineler", machineH: "Makine", lineH: "Hat", stationH: "İstasyon", enlarge: "Büyütmek için tıklayın", toList: "Listeye dön", alts: "Muadil ürünler", ruleNone: "kural yok",
  min: "min", target: "hedef", critical: "kritik", inMachines: "makinede / hatta", supplier: "Tedarikçi:", unitW: "birim:",
  copySku: "Stok kodunu kopyala", skuCopied: "Stok kodu kopyalandı", quickReceive: "Mal geldi", quickTransfer: "Transfer",
  quickIssue: "Kullanıldı", quickLabel: "Etiket",
};
L.desktopOnly = "Bu sayfa şimdilik yalnızca masaüstü uygulamasında kullanılabilir.";
let TR = {}, LANG = "tr";
// Live sync: the open page registers how to reload its data (live(fn)); every 5 s the data version is checked and,
// when something was saved elsewhere (desktop, another browser), the shell and that page are refreshed.
let LIVE = null, SEEN = null, STEP_BADGE = null, VERSION_OWNER = null;
let RECONNECT_REFRESH = false;
function live(fn) { LIVE = fn; }
// The user is in the middle of something: a dialog, the camera, or typing in a field — a redraw now would lose it.
const busy = () => !!document.querySelector(".dlg,.cam,.pop,#gres:not([hidden])") ||
  (document.activeElement && document.activeElement.matches("#app input, #app textarea, #app select"));
async function checkVersion() {
  const owner = ME;
  if (document.hidden || !owner || VERSION_OWNER === owner) return;
  VERSION_OWNER = owner;
  try {
    const r = await api("version");
    if (ME !== owner) return;
    if (!Number.isSafeInteger(r.v)) throw Object.assign(new Error(t("invalidResponse")), { kind: "response" });
    connectionStatus(false);
    if (RECONNECT_REFRESH || (SEEN !== null && r.v !== SEEN)) {
      if (document.hidden || busy()) return;
      refreshShell();
      if (LIVE) {
        const root = $("app");
        if ((await LIVE()) === false || ME !== owner || !root.isConnected) return;
      }
    }
    SEEN = r.v;
    RECONNECT_REFRESH = false;
  } catch (e) {
    if (ME === owner && (e.kind === "network" || e.kind === "response" || e.status >= 500)) {
      RECONNECT_REFRESH = true;
      connectionStatus(true);
    }
  } finally {
    if (VERSION_OWNER === owner) VERSION_OWNER = null;
  }
}
function connectionStatus(unavailable) {
  const banner = $("connection-status");
  if (banner.hidden !== !unavailable) {
    banner.hidden = !unavailable;
    banner.textContent = unavailable ? t("offline") : "";
  }
}
const t = k => TR[L[k]] || L[k] || k;          // UI text by key
const tr = s => (s && TR[s]) || s;             // a Turkish data word (status, warehouse, movement…)

// ---------------------------------------------------------------- helpers
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k === "value") el.value = v;
    else if (k === "style") el.style.cssText = v;   // CSSOM (the CSP blocks style attributes, not CSSOM)
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat(3)) if (c !== null && c !== undefined && c !== false)
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  return el;
}
const put = (el, ...kids) => el.replaceChildren(...h("div", {}, ...kids).childNodes);   // like replaceChildren, but null prints nothing
const narrow = () => matchMedia("(max-width: 900px)").matches;        // phone / tablet: the columns are stacked
// Stacked columns: the detail of a tapped row is below the whole list, out of sight — go there, with a way back.
function reveal(detail, list) {
  if (!detail?.isConnected || !narrow()) return;
  let back = detail.previousElementSibling;
  if (!back?.classList.contains("to-list")) {
    back = btn(t("toList"), "chevrons-left", "to-list", () => (list.querySelector("tr.sel") || list).scrollIntoView({ block: "center" }));
    detail.before(back);
  }
  back.scrollIntoView({ block: "start" });
}
function ic(name, cls) {                         // the desktop's line icons (ui/icons.PATHS via meta.js)
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "i " + (cls || ""));
  const tmp = new DOMParser().parseFromString(`<svg xmlns="http://www.w3.org/2000/svg">${META.icons[name] || ""}</svg>`, "image/svg+xml");
  for (const n of [...tmp.documentElement.childNodes]) s.append(document.importNode(n, true));
  return s;
}
const $ = id => document.getElementById(id);
const loc = () => (LANG === "tr" ? "tr-TR" : "en-GB");
const modelOf = p => p.code && p.code !== p.sku ? p.code : "";      // no model known: the stock code is stored in its place
function productSearchUrl({ brand = "", model = "", name = "", sku = "" }) {
  [brand, model, name, sku] = [brand, model, name, sku].map(value => (value || "").trim());
  if (["ifm", "ifm electronic"].includes(brand.toLowerCase()) && /^[A-Z]{2}[0-9]{4}$/.test(model.toUpperCase())) {
    return "https://www.ifm.com/tr/tr/product/" + model.toUpperCase();
  }
  const words = model ? [brand, `"${model}"`, "datasheet"]
    : name && name.toLowerCase() !== sku.toLowerCase() ? [brand, name, "teknik özellikler"] : [];
  return words.length ? "https://www.google.com/search?" + new URLSearchParams({ q: words.filter(Boolean).join(" ") }) : "";
}
function productSearchLink(url, compact = false) {
  const title = t("productBrowserSearch");
  return h("a", { class: compact ? "btn ghost part-browser-search" : "btn product-browser-search", href: url || null,
    target: "_blank", rel: "noopener noreferrer", title, "aria-label": compact ? title : null },
  ic("search"), compact ? null : title);
}
const fmt = n => Number(n || 0).toLocaleString(loc(), { maximumFractionDigits: 3 });
const dt = s => s ? new Date(s).toLocaleString(loc(), { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "—";
const dts = s => s ? new Date(s).toLocaleString(loc(), { day: "2-digit", month: "2-digit", year: "2-digit", hour: "2-digit", minute: "2-digit" }) : "—";
const day = s => s ? new Date(/^\d{4}-\d{2}-\d{2}$/.test(s) ? s + "T00:00:00" : s).toLocaleDateString(loc()) : "—";
const iso = d => new Date(d.getTime() - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
const u = x => tr(x);
const searchFold = text => String(text ?? "").toLocaleLowerCase("tr").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i");
function debounce(fn, ms = 250) { let tm; return (...a) => { clearTimeout(tm); tm = setTimeout(() => fn(...a), ms); }; }
const isObj = c => c !== null && typeof c === "object" && !(c instanceof Node);

const PREVIEW_ENDPOINTS = new Set(["w/ai_prompt", "w/ai_parse", "w/ai_product_question",
  "w/receive_document", "w/receive_document_row"]);
const RETRYABLE_STOCK_WRITES = new Set(["receive", "receive_batch", "putaway", "assign_lot", "stock_correct"]);
async function api(path, data) {
  const owner = ME;
  const read = data === undefined || path === "i18n" || path === "scan";
  const preview = PREVIEW_ENDPOINTS.has(path);
  const write = !read && !preview && path !== "login" && path !== "logout";
  const retryable = write && !!data?.request_id && (path === "op" || path === "count" || RETRYABLE_STOCK_WRITES.has(path.slice(2)));
  const opt = data === undefined ? { credentials: "same-origin" } : {
    method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json", "X-WMS": "1" }, body: JSON.stringify(data) };
  const controller = read || preview || retryable ? new AbortController() : null;
  const longRequest = (preview && path !== "w/receive_document_row") || path === "w/receive_batch";
  const timeout = controller ? setTimeout(() => controller.abort(), longRequest ? 120000 : retryable ? 45000 : 15000) : null;
  if (controller) opt.signal = controller.signal;
  let r, j, invalid = false;
  try {
    r = await fetch("/api/" + path, opt);
    try { j = await r.json(); }
    catch (e) {
      if (!(e instanceof SyntaxError)) throw e;
      invalid = true;
    }
  } catch (e) {
    throw Object.assign(new Error(t(write ? "unconfirmedSave" : "conn")), { kind: "network", status: r?.status });
  }
  finally { if (timeout !== null) clearTimeout(timeout); }
  if (r.status === 401 && path !== "login" && ME === owner && owner) {
    ME = null;
    showLogin(j?.error);
  }
  if (!r.ok) {
    const detail = write && r.status >= 500 ? t("unconfirmedSave") : j?.error || r.statusText || t("invalidResponse");
    throw Object.assign(new Error(detail), { status: r.status });
  }
  if (invalid || j === null || typeof j !== "object") {
    throw Object.assign(new Error(t(write ? "unconfirmedSave" : "invalidResponse")), { kind: "response" });
  }
  return j;
}
const rd = (name, params = {}) => api("r/" + name + "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null)));

const stockRetryIds = new Map(), stockRequests = new Map();
const stockToken = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2, "0")).join("");
const stockRejected = error => error.status >= 400 && error.status < 500 && ![401, 408, 429].includes(error.status);
function stockRequest(path, data) {
  const key = path === "op" ? "wms.pendingField:" + JSON.stringify([ME.username, data])
    : "wms.pendingStock:" + JSON.stringify([ME.username, path, data]);
  if (stockRequests.has(key)) return stockRequests.get(key);
  let id = stockRetryIds.get(key);
  try { id ||= sessionStorage.getItem(key); } catch (_) { /* Storage may be disabled. */ }
  if (!id) {
    id = stockToken();
    stockRetryIds.set(key, id);
    try { sessionStorage.setItem(key, id); } catch (_) { /* The in-memory request ID still works. */ }
  }
  const clear = () => {
    stockRetryIds.delete(key);
    try { sessionStorage.removeItem(key); } catch (_) { /* Storage may be disabled. */ }
  };
  const request = api(path, { ...data, request_id: id }).then(result => {
    clear();
    return result;
  }, error => {
    if (stockRejected(error)) clear();
    throw error;
  }).finally(() => stockRequests.delete(key));
  stockRequests.set(key, request);
  return request;
}

const formDrafts = new Map();
function formDraft(name) {
  const key = "wms.form:" + JSON.stringify([ME.username, name]);
  return {
    get() {
      if (formDrafts.has(key)) return formDrafts.get(key);
      try { return JSON.parse(sessionStorage.getItem(key)); } catch (_) { return null; }
    },
    set(value) {
      formDrafts.set(key, value);
      try {
        if (value === null) sessionStorage.removeItem(key);
        else sessionStorage.setItem(key, JSON.stringify(value));
      } catch (_) { /* Retain the draft in memory when storage is unavailable. */ }
    },
  };
}

function pendingStockForm(path, name, confirmed, changed) {
  const draft = formDraft(name);
  let pending = draft.get(), sending = false;
  const node = h("div", { class: "stock-save-status", role: "status", hidden: true });
  const retry = btn(t("stockRetry"), "refresh", "primary", () => send());
  function draw(error = "") {
    node.hidden = !pending && !error;
    put(node, pending
      ? msg(sending ? "info" : "warn", sending ? t("stockSending") : t("stockPending"),
        h("small", { text: pending.label }),
        !sending && pending.lines?.length ? h("details", { class: "pending-count-lines" },
          h("summary", { text: t("countLines") }), h("ul", {}, pending.lines.map(line => h("li", { text: line })))) : null,
        sending ? null : retry)
      : error ? msg("err", error) : null);
    changed?.(Boolean(pending));
  }
  async function send(data, label, lines) {
    if (sending) return;
    if (!pending) {
      pending = { data: { ...data, request_id: stockToken() }, label, lines };
      draft.set(pending);
    }
    const owner = ME;
    const token = pending.data.request_id;
    sending = true;
    draw();
    let result, error = "";
    try {
      result = await api(path, pending.data);
      pending = null;
    } catch (e) {
      if (stockRejected(e)) { pending = null; error = e.message; }
    } finally {
      if (draft.get()?.data.request_id === token) draft.set(pending);
      sending = false;
      draw(error);
    }
    if (result) confirmed(result, node.isConnected && ME === owner);
  }
  return { node, draw, send, locked: () => Boolean(pending) };
}

async function act(name, data) {
  const owner = ME;
  const path = "w/" + name;
  const r = await (owner && RETRYABLE_STOCK_WRITES.has(name) ? stockRequest(path, data || {}) : api(path, data || {}));
  if (ME === owner) {
    if (r.text) toast(r.text, "ok");
    refreshShell();
  }
  return r;
}
const can = p => !!(ME && ME.can && ME.can[p]);
function toast(text, kind) {
  const el = $("toast");
  el.setAttribute("role", kind === "err" ? "alert" : "status");
  el.setAttribute("aria-live", kind === "err" ? "assertive" : "polite");
  el.className = "toast " + (kind || ""); el.hidden = false; el.textContent = text;
  clearTimeout(toast.tm); toast.tm = setTimeout(() => (el.hidden = true), kind === "err" ? 9000 : 4500);
}
const fail = e => toast(e && e.message ? e.message : String(e), "err");
function msg(kind, text, ...extra) { return h("div", { class: "msg " + kind, role: kind === "err" ? "alert" : null }, text, ...extra); }

function loadingState(text = t("loading")) {
  return h("div", { class: "page-feedback", role: "status" }, h("span", { class: "loader", "aria-hidden": "true" }), text);
}
function retryState(title, detail, retry) {
  return h("div", { class: "page-feedback fail", role: "alert" },
    h("b", { text: title }), h("p", { text: detail }), btn(t("retry"), "refresh", "primary", retry));
}

// ---------------------------------------------------------------- desktop widgets
function btn(text, icon, variant, onclick, tip) {
  return h("button", { class: "btn " + (variant || "") + (text ? "" : " icon"), type: "button",
    title: tip, "aria-label": text ? null : tip, onclick }, icon ? ic(icon) : null, text || null);
}
function linkBtn(text, icon, href, variant) { return h("a", { class: "btn " + (variant || ""), href }, icon ? ic(icon) : null, text); }
function seg(options, current, onChange, group) {       // Segmented (separate rounded buttons, like the desktop)
  const box = h("div", { class: "seg" + (group ? " group" : "") });
  box.value = current;
  const mark = () => [...box.children].forEach((item, index) => {
    const active = options[index][0] === box.value;
    item.classList.toggle("on", active);
    item.setAttribute("aria-pressed", String(active));
  });
  const draw = () => {
    box.replaceChildren(...options.map(([v, label]) => h("button", { type: "button", text: label,
      onclick: () => { box.value = v; mark(); onChange?.(v); } })));
    mark();
  };
  box.set = v => { box.value = v; mark(); };
  box.redraw = opts => { if (opts) options = opts; draw(); };
  draw();
  return box;
}
function card(title, sub, actions, ...body) {
  return h("div", { class: "card" }, title || sub || (actions && actions.length) ? h("div", { class: "hd" },
    h("div", { class: "tt" }, title ? h("b", { text: title }) : null, sub ? h("div", { class: "sub", text: sub }) : null),
    ...(actions || [])) : null, ...body);
}
function kpi(title, icon, tone, onClick) {             // KpiCard: title, icon bubble, value, sub line
  const v = h("div", { class: "v", text: "—" }), s = h("div", { class: "s" });
  const attrs = { class: "kpi" + (onClick ? " click" : "") };
  if (onClick) {
    attrs.role = "button"; attrs.tabindex = "0"; attrs.onclick = onClick;
    attrs.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onClick(); } };
  }
  const el = h("div", attrs, h("div", { class: "kh" }, h("div", { class: "l", text: title }),
    h("span", { class: "bub " + (tone || "primary") }, ic(icon))), v, s);
  el.set = (value, sub, subTone) => { v.textContent = value; s.textContent = sub || ""; s.className = "s" + (subTone ? " tone-" + subTone : ""); };
  return el;
}
function inp(type, value, attrs = {}) {
  return h("input", { type, value: value ?? "", inputmode: type === "number" ? "decimal" : null, ...attrs });
}
function sel(options, value, attrs = {}) {
  const e = h("select", attrs, options.map(o => { const [v, l] = Array.isArray(o) ? o : [o, o]; return h("option", { value: v, text: l }); }));
  if (value !== undefined && value !== null) e.value = String(value);
  return e;
}
function srch(ph, oninput) {
  const i = inp("search", "", { placeholder: ph || "" });
  if (oninput) i.addEventListener("input", debounce(() => oninput(i.value)));
  const box = h("div", { class: "srch" }, ic("search"), i);
  box.input = i;
  return box;
}
function chk(checked, label) {
  const c = inp("checkbox"); c.checked = !!checked;
  if (!label) return c;
  const l = h("label", { class: "bar" }, c, label); l.input = c; return l;
}
let nextFieldId = 0;
function form(rows) {                                    // QFormLayout: label | field
  return h("div", { class: "form" }, rows.filter(Boolean).flatMap(([label, field]) => {
    if (label === null) return [h("div", { class: "full" }, field)];
    const selector = "input,select,textarea";
    const control = field instanceof Element && (field.matches(selector) ? field : field.querySelector(selector));
    if (control && !control.id) control.id = "field-" + ++nextFieldId;
    return [h("label", { text: label, for: control?.id }), field];
  }));
}

// Table (QTableWidget look): sortable headers, single / multi selection, double-click to open, footer row.
// cols: [{t, n (number, right), c (center), b (bold), wrap}]; rows: [{cells: [text | {t, v, node, cls}], key, cls}]
// opts.detail: () => the element that shows the selected row (scrolled to on a phone)
function table(cols, rows, opts = {}) {
  const tb = h("tbody"), wrap = h("div", { class: "tbl" + (opts.cap ? " cap" : "") });
  let sortCol = opts.sort ?? -1, asc = !opts.desc, selected = new Set();
  const batchSize = opts.batchSize || Infinity;
  let visibleRows = Math.max(batchSize, opts.visibleRows || 0);
  const more = Number.isFinite(batchSize) ? btn(tr("Daha fazla göster"), null, "", () => {
    const firstNewRow = tb.rows.length;
    visibleRows += batchSize;
    opts.onMore?.(visibleRows);
    draw(firstNewRow);
    tb.rows[firstNewRow]?.focus();
  }) : null;
  const val = c => isObj(c) ? (c.v ?? c.t) : c;
  const compare = new Intl.Collator(LANG, { numeric: true }).compare;
  let sortedRows;
  const sorted = () => {
    if (sortCol < 0) return rows;
    return sortedRows ??= [...rows].sort((a, b) => {
      const x = val(a.cells[sortCol]), y = val(b.cells[sortCol]);
      const comparison = typeof x === "number" && typeof y === "number" ? x - y : compare(String(x ?? ""), String(y ?? ""));
      return asc ? comparison : -comparison;
    });
  };
  const api_ = {};
  const rowKeys = new WeakMap();
  let focusRow, focusKey;
  const trackFocus = row => {
    if (focusRow && focusRow !== row) focusRow.tabIndex = -1;
    focusRow = row;
    focusKey = rowKeys.get(row);
    row.tabIndex = 0;
  };
  const draw = (start = 0) => {
    if (more) more.hidden = visibleRows >= rows.length;
    if (!rows.length) { tb.replaceChildren(h("tr", {}, h("td", { colspan: cols.length, class: "empty", text: opts.empty || t("noResults") }))); return; }
    const restoreFocus = document.activeElement === focusRow;
    const fragment = document.createDocumentFragment();
    for (const r of sorted().slice(start, visibleRows)) {
      const row = h("tr", { class: [r.cls, selected.has(r.key) ? "sel" : "", opts.onOpen || opts.select ? "click" : ""].filter(Boolean).join(" ") },
        r.cells.map((c, i) => {
          const o = isObj(c) ? c : { t: c }, col = cols[i] || {};
          return h("td", { class: [col.n ? "n" : "", col.c ? "c" : "", col.b ? "b" : "", col.wrap ? "wrap" : "", o.cls].filter(Boolean).join(" "), title: o.tip,
            "data-label": col.t || "" },                    // phone: the row is a card, each cell "label  value"
            (typeof o.node === "function" ? o.node() : o.node) ||
            (o.t === "" || o.t === null || o.t === undefined ? "—" : String(o.t)));
        }));
      rowKeys.set(row, r.key);
      if (opts.select) row.setAttribute("aria-selected", String(selected.has(r.key)));
      if (opts.onOpen || opts.select) {
        row.tabIndex = -1;
        row.addEventListener("focus", () => trackFocus(row));
        row.addEventListener("keydown", e => {
          if (e.target !== row) return;
          if (e.key === "Enter" && opts.onOpen) { e.preventDefault(); opts.onOpen(r.key); }
          else if (e.key === " " || (opts.select && e.key === "Enter")) { e.preventDefault(); row.click(); }
          else if (["ArrowDown", "ArrowUp", "Home", "End"].includes(e.key)) {
            e.preventDefault();
            const next = { ArrowDown: row.nextElementSibling, ArrowUp: row.previousElementSibling,
              Home: tb.firstElementChild, End: tb.lastElementChild }[e.key];
            next?.focus();
          }
        });
      }
      if (opts.select) row.addEventListener("click", e => {
        if (e.target.closest("button,a,input,select")) return;
        if (opts.select === "multi" && (opts.toggleSelect || e.ctrlKey || e.metaKey || matchMedia("(pointer: coarse)").matches)) { if (selected.has(r.key)) selected.delete(r.key); else selected.add(r.key); }
        else if (opts.select === "multi" && e.shiftKey && selected.size) {
          const list = sorted().map(x => x.key), last = [...selected].pop(), a = list.indexOf(last), b = list.indexOf(r.key);
          list.slice(Math.min(a, b), Math.max(a, b) + 1).forEach(k => selected.add(k));
        } else selected = new Set([r.key]);
        for (const tr of tb.rows) {
          const active = selected.has(rowKeys.get(tr));
          tr.classList.toggle("sel", active);
          tr.setAttribute("aria-selected", String(active));
        }
        const shown = opts.onSelect?.(api_.selected());
        if (opts.detail && selected.size) Promise.resolve(shown).then(() => reveal(opts.detail(), wrap));
      });
      if (opts.onOpen) row.addEventListener("dblclick", e => {
        if (!e.target.closest("button,a,input,select")) opts.onOpen(r.key);
      });
      fragment.append(row);
    }
    if (start) tb.append(fragment);
    else tb.replaceChildren(fragment);
    if (!focusRow?.isConnected && (opts.select || opts.onOpen)) {
      const candidate = [...tb.rows].find(row => rowKeys.get(row) === focusKey) || tb.firstElementChild;
      trackFocus(candidate);
      if (restoreFocus) candidate.focus({ preventScroll: true });
    }
  };
  const ths = cols.map((c, i) => {
    const sort = () => setSort(i, sortCol === i ? !asc : true);
    return h("th", { text: c.t, scope: "col", tabindex: c.t ? 0 : null, onclick: sort, onkeydown: e => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); sort(); }
    } });
  });
  const sortOptions = cols.flatMap((c, i) => c.t ? [[String(i), c.t]] : []);
  const mobileSort = sel([["-1", t("defaultOrder")], ...sortOptions], sortCol,
    { "aria-label": t("tableSort"), onchange: () => setSort(Number(mobileSort.value), true) });
  const direction = btn(t("sortAscending"), null, "", () => setSort(sortCol, !asc));
  function mark() {
    ths.forEach((x, j) => {
      x.classList.toggle("sorted", j === sortCol); x.classList.toggle("desc", j === sortCol && !asc);
      if (j === sortCol) x.setAttribute("aria-sort", asc ? "ascending" : "descending");
      else x.removeAttribute("aria-sort");
    });
    mobileSort.value = sortOptions.some(([index]) => Number(index) === sortCol) ? String(sortCol) : "-1";
    direction.disabled = mobileSort.value === "-1";
    direction.textContent = t(asc ? "sortAscending" : "sortDescending");
  }
  function setSort(column, ascending) {
    sortCol = column;
    asc = ascending;
    sortedRows = undefined;
    mark();
    draw();
    opts.onSort?.(column, ascending);
  }
  mark();
  const foot = opts.foot ? h("tfoot", {}, h("tr", {}, opts.foot.map((c, i) => h("td", { class: cols[i] && cols[i].n ? "n" : "", text: c ?? "", "data-label": (cols[i] && cols[i].t) || "" })))) : null;
  if (sortOptions.length > 1) wrap.append(h("div", { class: "mobile-table-sort", role: "group", "aria-label": t("tableSort") },
    mobileSort, direction));
  wrap.append(h("table", opts.select ? { role: "grid", "aria-multiselectable": String(opts.select === "multi") } : {},
    h("thead", {}, h("tr", {}, ths)), tb, foot));
  if (more) { more.classList.add("table-more"); wrap.append(more); }
  Object.assign(api_, {
    el: wrap,
    selected: () => [...selected],
    selectedRows: () => rows.filter(r => selected.has(r.key)),
    sync: () => opts.onSelect?.(api_.selected()),        // after setRows(rows, true): buttons follow what is still selected
    setRows: (nr, keep, resetWindow = false) => {
      rows = nr;
      if (resetWindow) visibleRows = batchSize;
      sortedRows = undefined;
      if (keep && selected.size) {
        const keys = new Set(rows.map(row => row.key));
        selected = new Set([...selected].filter(key => keys.has(key)));
      } else {
        selected.clear();
      }
      draw();
    },
    selectAll: on => { selected = on ? new Set(rows.map(r => r.key)) : new Set(); draw(); if (opts.onSelect) opts.onSelect(api_.selected()); },
    select: (key, fire) => { selected = new Set([key]); draw(); if (fire && opts.onSelect) opts.onSelect(api_.selected()); },
  });
  draw();
  return api_;
}
function dialog(title, body, buttons, wide) {           // QDialog: title, body, buttons on the right
  const previous = document.activeElement;
  const box = h("div", { class: "dlg", role: "dialog", "aria-modal": "true", "aria-label": title, tabindex: "-1" });
  let pending = false;
  const close = () => {
    if (!box.isConnected) return;
    box.remove();
    syncDialogLayers();
    box.dispatchEvent(new Event("close"));
    if (previous?.isConnected && !previous.closest("[inert]")) previous.focus({ preventScroll: true });
  };
  const cancel = () => { if (!pending) close(); };
  const closeButton = btn(t("close"), null, "", cancel);
  const feedback = h("div", { class: "dialog-feedback" });
  box.addEventListener("dismiss", close);
  box.append(h("div", { class: "box" + (wide ? " wide" : "") }, h("h2", { text: title }), body, feedback,
    h("div", { class: "bar dlg-actions" }, h("span", { class: "grow" }), closeButton,
      ...(buttons || []).map(b => btn(b.text, b.icon, b.cls ?? "primary", async e => {
        if (pending) return;
        pending = true;
        feedback.replaceChildren();
        const button = e.currentTarget;
        button.disabled = closeButton.disabled = true;
        try { if ((await b.onclick?.()) !== false) close(); }
        catch (error) {
          feedback.replaceChildren(msg("err", error.message));
          feedback.scrollIntoView({ block: "nearest" });
        }
        finally {
          pending = false;
          button.disabled = closeButton.disabled = false;
          if (button.isConnected && document.activeElement === document.body) button.focus();
        }
      })))));
  box.addEventListener("mousedown", e => { if (e.target === box) cancel(); });
  box.addEventListener("keydown", e => {
    if (e.key === "Escape") { e.preventDefault(); cancel(); }
    if (e.key !== "Tab") return;
    const controls = [...box.querySelectorAll("button,input,select,textarea,a[href],[tabindex='0']")].filter(el => !el.disabled && el.getClientRects().length);
    const edge = e.shiftKey ? controls[0] : controls.at(-1);
    if (document.activeElement === edge || document.activeElement === box) {
      e.preventDefault();
      (e.shiftKey ? controls.at(-1) : controls[0])?.focus();
    }
  });
  document.body.append(box);
  syncDialogLayers();
  (matchMedia("(pointer: coarse)").matches ? box :
    box.querySelector("input:not([disabled]),select,textarea") || box.querySelector("button"))?.focus({ preventScroll: true });
  return { close, box };
}
function syncDialogLayers() {
  const dialogs = [...document.querySelectorAll(".dlg")];
  document.querySelector(".shell").inert = !!dialogs.length;
  $("skip-nav").inert = !!dialogs.length || !$("scrim").hidden;
  dialogs.forEach((box, i) => { box.inert = i < dialogs.length - 1; });
}
function ask(text, okText) {
  return new Promise(res => {
    const d = dialog(t("sure"), h("p", { text }), [{ text: okText || t("ok"), onclick: () => res(true) }]);
    d.box.addEventListener("close", () => res(false), { once: true });
  });
}
function info(title, body) { return dialog(title, body, []); }

// ---------------------------------------------------------------- shell + router
let ME = null, SHELL = null;
const ROUTES = {};
const LIST_VIEWS = new Map();
function rememberList(root, key) {
  if (!LIST_VIEWS.has(key)) LIST_VIEWS.set(key, {});
  const state = LIST_VIEWS.get(key);
  root.addEventListener("scroll", () => { state.scroll = root.scrollTop; }, { passive: true });
  return state;
}
const ALIAS = { product: "products", count: "stock_adjust", machine: "machines", op: "operations", report: "reports" };
function go(hash) { if (location.hash === hash) render(); else location.hash = hash; }
window.addEventListener("hashchange", () => {
  document.querySelector(".cam")?.dispatchEvent(new Event("dismiss"));
  const chat = location.hash.match(/^#\/chat(?:\/(general|notes|inbox|[1-9]\d*))?$/);
  const layout = CUR === "chat" && $("app").querySelector(".chat-layout");
  if (chat && layout?.restoreChatRoute) {
    document.querySelectorAll(".dlg").forEach(x => x.dispatchEvent(new Event("dismiss")));
    layout.restoreChatRoute(chat[1] || "");
    return;
  }
  render();
});
window.addEventListener("online", checkVersion);
document.addEventListener("visibilitychange", checkVersion);
let CUR = "";
function render() {
  if (!ME) return showLogin();
  const [, page = "dashboard", ...rest] = (location.hash || "#/dashboard").split("/");
  $("alerts").hidden = page !== "dashboard";            // the banners belong to the dashboard
  const key = ALIAS[page] || page;
  if ((ME.hosted || {})[key]) { location.replace(ME.hosted[key]); return; }   // a page inside another page (old links)
  const allowed = (ME.nav || []).map(n => n.key);
  if (key === "operations" && allowed.includes("area_ops") &&
      ["area_out", "issue", "area_close"].includes(rest[0])) {
    location.replace("#/area_ops/" + rest.join("/"));
    return;
  }
  const canOpen = allowed.includes(key) || key === "chat";
  const k = canOpen ? key : "dashboard";
  document.querySelectorAll("#nav a, #mobile-shortcuts a").forEach(a => {
    a.classList.toggle("on", a.dataset.key === k);
    if (a.dataset.key === k) {
      a.setAttribute("aria-current", "page");
      const group = a.closest(".nav-group");
      if (group && CUR !== k) setNavGroup(group, true);
    } else a.removeAttribute("aria-current");
  });
  const m = META.pages[k] || {}, nav = ME.nav.find(n => n.key === k) || {};
  $("crumb-group").textContent = nav.group || ""; $("title").textContent = k === "chat" ? t("chatPage") : nav.title || tr(m.menu) || "";
  if (k === "chat") $("chat").setAttribute("aria-current", "page");
  else $("chat").removeAttribute("aria-current");
  setDrawer(false);
  document.querySelectorAll(".dlg").forEach(x => x.dispatchEvent(new Event("dismiss")));
  dismissPopup();
  LIVE = null; STEP_BADGE = null;                    // the new page registers its own reload
  const root = $("app").cloneNode(false); root.classList.remove("chat-page"); $("app").replaceWith(root); CUR = k;
  root.setAttribute("aria-busy", "true");
  const indicator = loadingState();
  root.append(indicator);
  const view = canOpen ? ROUTES[page] || ROUTES[k] : ROUTES.dashboard;
  return Promise.resolve().then(() => view(root, ...(canOpen ? rest.map(decodeURIComponent) : [])))
    .catch(error => {
      if (root.isConnected) root.replaceChildren(retryState(t("pageUnavailable"), error.message, render));
    }).finally(() => { indicator.remove(); root.removeAttribute("aria-busy"); });
}
// Page header: title + subtitle (the desktop Page's own) + (i) help + actions on the right
function header(root, key, actions, title, subtitle) {
  const m = META.pages[key] || {};
  const help = m.help && m.help.length ? btn("", "info", "ghost", () => info(tr(m.title),
    h("div", {}, m.help.map(([a, b]) => h("p", {}, h("b", { text: tr(a) + ": " }), tr(b)))))) : null;
  if (help) { help.title = t("help"); help.setAttribute("aria-label", help.title); help.classList.add("help"); }
  const controls = (actions || []).filter(Boolean);
  const el = h("div", { class: "ph" }, h("div", { class: "tt" }, h("h1", { text: title || tr(m.title) }),
    h("div", { class: "sub", text: subtitle ?? tr(m.subtitle) })),
    controls.length ? h("div", { class: "acts" }, ...controls) : null, help);
  root.append(el);
  return el;
}
function setNavGroup(group, expanded) {
  group.firstElementChild.setAttribute("aria-expanded", String(expanded));
  group.lastElementChild.classList.toggle("closed", !expanded);
}
function buildShell() {
  SEEN = null; RECONNECT_REFRESH = false; connectionStatus(false);
  LIST_VIEWS.clear();
  $("side").hidden = false; $("top").hidden = false;
  $("brand").textContent = t("app"); document.title = t("app");
  $("company").textContent = ME.company || "";
  $("company").title = ME.company || "";
  $("who-name").textContent = ME.full_name; $("who-role").textContent = ME.role_label;
  $("avatar").textContent = (ME.full_name || "?").split(/\s+/).map(x => x[0]).join("").slice(0, 2).toUpperCase();
  $("gsearch").placeholder = t("searchPh");
  $("gsearch").setAttribute("aria-label", t("searchPh"));
  $("search-open").replaceChildren(ic("search"));
  $("search-open").setAttribute("aria-label", t("searchPh"));
  drawChatButton(0);
  $("today").textContent = new Date().toLocaleDateString(loc(), { day: "numeric", month: "long", year: "numeric", weekday: "long" });
  const nav = $("nav"); nav.replaceChildren();
  CUR = "";
  const openSections = new Set(META.openSidebarSections.map(section => tr(section)));
  let title = null, links;
  for (const n of ME.nav) {
    if (n.group !== title) {
      title = n.group;
      const id = "nav-group-" + n.key;
      const toggle = h("button", { type: "button", class: "sec", "aria-controls": id, text: title,
        onclick: () => setNavGroup(group, toggle.getAttribute("aria-expanded") === "false") });
      const group = h("div", { class: "nav-group" }, toggle, h("div", { id, class: "nav-group-links" }));
      links = group.lastElementChild;
      setNavGroup(group, openSections.has(title));
      nav.append(group);
    }
    const m = META.pages[n.key] || {};
    links.append(h("a", { href: "#/" + n.key, "data-key": n.key, title: n.title }, ic(m.icon || "box"), h("span", { class: "lbl", text: n.title }),
      h("span", { class: "badge", hidden: true, "data-badge": n.key })));
  }
  const shortcuts = $("mobile-shortcuts");
  const pages = new Map(ME.nav.map(page => [page.key, page]));
  const primaryPages = [["dashboard", t("mobileHome")], ["stock", t("stockNavShort")],
    pages.has("operations") ? ["operations", pages.get("operations").title] : ["terminal", t("mobileField")],
    pages.has("area_ops") ? ["area_ops", t("mobileArea")] : null,
    pages.has("stock_adjust") && can("count") ? ["stock_adjust", t("mobileCount")] : ["part_quantities", t("mobileParts")]].filter(Boolean);
  shortcuts.replaceChildren(...primaryPages.filter(([key]) => pages.has(key)).map(([key, title]) =>
    h("a", { href: "#/" + (key === "stock_adjust" ? "stock_adjust/count" : key), "data-key": key, "aria-label": pages.get(key).title },
      ic(META.pages[key]?.icon || "box"), h("span", { text: title }),
      h("span", { class: "m-badge", hidden: true, "data-mobile-badge": key }))));
  shortcuts.setAttribute("aria-label", t("mobileShortcuts"));
  shortcuts.hidden = !shortcuts.childElementCount;
  refreshShell();
  clearInterval(buildShell.tm); buildShell.tm = setInterval(refreshShell, 60000);
  clearInterval(buildShell.vt); buildShell.vt = setInterval(checkVersion, 5000);
  checkVersion();
  startChatNotices();
}
const hideKey = k => { try { return localStorage.getItem("wms-hide-" + k); } catch (e) { return null; } };
let shellRequest = 0;
async function refreshShell() {
  if (!ME) return;
  const owner = ME;
  const request = ++shellRequest;
  let current;
  try { current = await rd("shell"); } catch (e) { return; }
  if (ME !== owner || request !== shellRequest) return;
  SHELL = current;
  if (typeof STEP_BADGE === "function") STEP_BADGE(SHELL.badges.operations || 0);
  for (const [k, n] of Object.entries(SHELL.badges)) {
    const labelTxt = n > 999 ? "999+" : n;
    for (const selAttr of [`[data-badge="${k}"]`, `[data-mobile-badge="${k}"]`]) {
      const b = document.querySelector(selAttr);
      if (b) {
        b.textContent = labelTxt;
        b.title = String(n);
        b.setAttribute("aria-label", `${n} ${t("records")}`);
        b.hidden = !n;
      }
    }
  }
  const nTodo = SHELL.todo.filter(x => x.allowed).length;
  $("bell").replaceChildren(...[ic("bell"), nTodo ? h("span", { class: "dot", text: nTodo }) : null].filter(Boolean));   // null would print "null"
  drawChatButton(SHELL.unread_messages || 0);
  const al = $("alerts"); al.replaceChildren();
  const today = iso(new Date());
  const hidden = k => hideKey(k) === today + "|" + SHELL.alerts["sig_" + k];
  const hide = k => { try { localStorage.setItem("wms-hide-" + k, today + "|" + SHELL.alerts["sig_" + k]); } catch (e) { /* ignore */ } refreshShell(); };
  const gaps = SHELL.alerts.ifs;                          // only the administrator gets numbers; stays until complete
  if (can("ifs") && (gaps.missing || gaps.pending))
    al.append(h("div", { class: "alert danger ifs-alert" }, h("span", { class: "t" }, h("b", { text: "⛔ " + t("ifsTop") + " " }),
      [gaps.missing ? `${fmt(gaps.missing)} ${t("ifsTopNone")}` : "", gaps.pending ? `${fmt(gaps.pending)} ${t("ifsTopWait")}` : ""].filter(Boolean).join(" · ")),
      gaps.missing ? linkBtn(t("ifsTopShow"), "list", "#/picklists/quality/ifs") : linkBtn(t("ifsApproval"), "check", "#/products/ifs")));
  if (SHELL.alerts.small && !hidden("small") && can("operate"))     // who acts on it sees it
    al.append(h("div", { class: "alert warning", title: SHELL.alerts.small_tip.join("\n") }, h("span", { class: "t" },
      h("b", { text: "⚠ " + t("smallLow") }), " ", h("b", { text: SHELL.alerts.small }), " " + t("smallLowT")),
      can("operate") ? linkBtn(t("transferBtn"), "truck", "#/operations/transfer") : null, btn("", "x", "ghost", () => hide("small"), t("hideToday"))));
  if (SHELL.alerts.main && !hidden("main") && can("catalog"))
    al.append(h("div", { class: "alert danger", title: SHELL.alerts.main_tip.join("\n") }, h("span", { class: "t" },
      h("b", { text: "⛔ " + t("mainCrit") }), " ", h("b", { text: SHELL.alerts.main }), " " + t("mainCritT")),
      linkBtn(t("shortage"), "list", "#/reports/shortage"), btn("", "x", "ghost", () => hide("main"), t("hideToday"))));
}
let activePopup = null;
function dismissPopup() { activePopup?.(); }
function popup(anchor, ...items) {
  dismissPopup();
  const p = h("div", { class: "pop" }, ...items);
  const listeners = new AbortController();
  const signal = listeners.signal;
  const close = () => {
    listeners.abort();
    p.remove();
    if (activePopup === close) activePopup = null;
  };
  activePopup = close;
  const place = () => {
    const r = anchor.getBoundingClientRect();
    if (!anchor.isConnected || !r.width || !r.height || r.right <= 0 || r.left >= innerWidth ||
        r.bottom <= 0 || r.top >= innerHeight) { close(); return; }
    const below = r.bottom + 6;
    const top = below + p.offsetHeight <= innerHeight - 8 ? below : r.top - p.offsetHeight - 6;
    p.style.top = Math.max(8, Math.min(innerHeight - p.offsetHeight - 8, top)) + "px";
    p.style.left = Math.max(8, Math.min(innerWidth - p.offsetWidth - 8, r.right - p.offsetWidth)) + "px";
  };
  document.body.append(p);
  place();
  p.addEventListener("click", e => { if (e.target.closest("a,button")) close(); }, { signal });
  window.addEventListener("resize", place, { signal });
  document.addEventListener("scroll", place, { signal, capture: true, passive: true });
  document.addEventListener("pointerdown", e => { if (!p.contains(e.target) && !anchor.contains(e.target)) close(); }, { signal });
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") { close(); anchor.focus({ preventScroll: true }); }
  }, { signal });
  return p;
}
// The selected preference and the visible palette are separate when following the device.
const systemTheme = matchMedia("(prefers-color-scheme: dark)");
function applyTheme(name, remember = false) {
  const dataset = document.documentElement.dataset;
  if (!META.themes.some(([id]) => id === name)) name = "system";
  const palette = name === "system" ? (systemTheme.matches ? "dark" : "light") : name;
  const dark = palette === "dark" || palette === "vs_dark";
  dataset.theme = palette;
  dataset.themePreference = name;
  dataset.accent = palette === "dark" ? dataset.darkAccent : dataset.lightAccent;
  const browserTheme = document.querySelector('meta[name="theme-color"]');
  if (browserTheme) browserTheme.content = getComputedStyle(document.documentElement).getPropertyValue("--chrome").trim();
  $("theme").replaceChildren(ic(dark ? "sun" : "moon"));
  $("theme").title = t(dark ? "themeLight" : "themeDark");
  $("theme").setAttribute("aria-label", $("theme").title);
  if (remember) {
    try {
      localStorage.setItem("wms-theme", name);
      localStorage.setItem("wms-accent", dataset.lightAccent);
      localStorage.setItem("wms-accent-dark", dataset.darkAccent);
    } catch (e) { /* private mode */ }
  }
  $("settings-theme")?.dispatchEvent(new Event("wms-theme-change"));
}
function initTheme() {
  const dataset = document.documentElement.dataset;
  let theme, lightAccent, darkAccent;
  try {
    theme = localStorage.getItem("wms-theme");
    lightAccent = localStorage.getItem("wms-accent");
    darkAccent = localStorage.getItem("wms-accent-dark");
  } catch (e) { /* private mode */ }
  const known = key => META.accents.some(([id]) => id === key);
  dataset.lightAccent = known(lightAccent) ? lightAccent : META.defaultAccents.light;
  dataset.darkAccent = known(darkAccent) ? darkAccent : META.defaultAccents.dark;
  applyTheme(theme || "system");
}
systemTheme.addEventListener("change", () => {
  if (document.documentElement.dataset.themePreference === "system") applyTheme("system");
});
$("theme").addEventListener("click", () => {
  applyTheme(META.counterpart[document.documentElement.dataset.theme], true);
});
const mobileMenu = matchMedia("(max-width: 900px)");
if (window.visualViewport) {
  const viewport = window.visualViewport;
  let viewportFrame;
  const updateViewport = () => {
    cancelAnimationFrame(viewportFrame);
    viewportFrame = requestAnimationFrame(() => {
      const editing = document.activeElement?.matches("textarea,[contenteditable=true],input:not([type=checkbox],[type=radio],[type=button],[type=submit],[type=file])");
      const keyboard = mobileMenu.matches && editing && viewport.scale === 1 && window.innerHeight - viewport.height > 120;
      const layout = document.documentElement;
      layout.classList.toggle("mobile-keyboard", Boolean(keyboard));
      if (keyboard) {
        layout.style.setProperty("--keyboard-view-height", viewport.height + "px");
        layout.style.setProperty("--keyboard-view-top", viewport.offsetTop + "px");
      }
    });
  };
  viewport.addEventListener("resize", updateViewport);
  viewport.addEventListener("scroll", updateViewport, { passive: true });
  document.addEventListener("focusin", updateViewport);
  document.addEventListener("focusout", updateViewport);
  mobileMenu.addEventListener("change", updateViewport);
}
function setDrawer(open, restore = false) {
  const active = open && mobileMenu.matches;
  $("side").classList.toggle("open", active);
  $("side").inert = mobileMenu.matches && !active;
  $("menu").setAttribute("aria-expanded", String(active));
  $("scrim").hidden = !active;
  $("app").closest(".main").inert = active;
  syncDialogLayers();
  if (active) $("menu-close").focus();
  else if (restore && mobileMenu.matches) $("menu").focus();
}
$("menu-close").replaceChildren(ic("x"));
$("menu").addEventListener("click", () => setDrawer(true));
$("menu-close").addEventListener("click", () => setDrawer(false, true));
$("scrim").addEventListener("click", () => setDrawer(false, true));
mobileMenu.addEventListener("change", () => setDrawer(false));
$("side").addEventListener("keydown", e => {
  if (e.key === "Escape" && $("side").classList.contains("open")) { e.preventDefault(); setDrawer(false, true); }
});
$("skip-nav").addEventListener("click", e => { e.preventDefault(); $("app").focus(); });
$("who-more").addEventListener("click", e => popup(e.currentTarget,
  h("div", { class: "note" }, h("b", { text: ME.full_name }), h("div", { class: "muted small", text: `${ME.username} · ${ME.role_label}` })),
  h("button", { type: "button", onclick: () => passwordDialog() }, ic("lock"), t("changePass")),
  h("a", { href: "/api/guide", target: "_blank", rel: "noopener" }, ic("list"), t("guideOpen")),
  h("button", { type: "button", onclick: () => $("theme").click() }, ic("moon"), t("themeDark") + " / " + t("themeLight")),
  h("button", { type: "button", onclick: async () => { await api("logout", {}).catch(() => {}); ME = null; showLogin(); } }, ic("logout"), t("signOut"))));
function drawChatButton(count) {
  const chat = $("chat");
  chat.title = t("chatPage");
  chat.setAttribute("aria-label", count ? t("chatPage") + " (" + count + ")" : t("chatPage"));
  chat.replaceChildren(ic("chat"), h("span", { class: "top-chat-label", text: t("chatPage") }));
  if (count) chat.append(h("span", { class: "dot", text: count > 9 ? "9+" : count }));
}
$("chat").addEventListener("click", () => go("#/chat"));
$("bell").addEventListener("click", e => {
  const items = (SHELL ? SHELL.todo : []).filter(x => x.allowed);
  popup(e.currentTarget, h("div", { class: "note" }, h("b", { text: t("notes") })),
    ...(items.length ? items.map(x => h("a", { href: x.href }, h("span", { class: "pill " + x.tone, text: x.n }), tr(x.text)))
      : [h("div", { class: "note muted", text: t("noNotes") })]));
});
// global search (desktop: Ctrl+K) — pages and products
(function () {
  const box = $("gsearch"), res = $("gres");
  const focusSearch = () => { $("top").classList.add("search-open"); box.focus(); };
  $("search-open").addEventListener("click", focusSearch);
  let items = [], idx = 0;
  const show = () => {
    res.hidden = !items.length;
    res.replaceChildren(...items.map((x, i) => h("a", { href: x.href, class: i === idx ? "sel" : "", onclick: () => { res.hidden = true; box.value = ""; } },
      ic(x.icon), h("span", { text: x.text }), h("span", { class: "k", text: x.kind }))));
  };
  const run = debounce(async input => {
    const owner = ME;
    if (!owner) return;
    const q = searchFold(input.trim());
    const commands = META.commands.filter(c => (!c.perm || can(c.perm)) && (owner.nav.some(n => n.key === c.page) || (owner.hosted || {})[c.page])
      && (q ? searchFold([c.title, tr(c.title), tr(c.desc), c.keywords || ""].join(" ")).includes(q) : c.quick))
      .map(c => ({ href: c.href, text: tr(c.title), icon: c.icon, kind: tr(META.pages[c.page].menu) }));
    const pages = owner.nav.filter(n => q && searchFold(n.title + " " + (META.pageWords[n.key] || "")).includes(q))
      .map(n => ({ href: "#/" + n.key, text: n.title, icon: (META.pages[n.key] || {}).icon || "box", kind: t("pages") }));
    let prods = [];
    let addresses = [];
    if (q.length >= 2) {
      const [products, locations] = await Promise.all([
        api("products?limit=8&q=" + encodeURIComponent(input.trim())).catch(() => []),
        api("search_locations?q=" + encodeURIComponent(input.trim())).catch(() => [])]);
      prods = products.map(p => ({ href: "#/product/" + p.id, text: `${p.sku} · ${p.name}`, icon: "box", kind: t("products") }));
      addresses = locations.map(a => ({ href: "#/stock/" + encodeURIComponent(a), text: a, icon: "pin", kind: t("place") }));
    }
    if (ME !== owner || box.value !== input || document.activeElement !== box) return;
    items = [...prods, ...addresses, ...commands, ...pages]; idx = 0; show();
  }, 200);
  box.addEventListener("input", () => run(box.value));
  box.addEventListener("focus", () => run(box.value));
  box.addEventListener("keydown", e => {
    if (e.key === "ArrowDown") { idx = Math.min(items.length - 1, idx + 1); show(); e.preventDefault(); }
    else if (e.key === "ArrowUp") { idx = Math.max(0, idx - 1); show(); e.preventDefault(); }
    else if (e.key === "Enter" && items[idx]) { go(items[idx].href); res.hidden = true; box.value = ""; }
    else if (e.key === "Escape") { res.hidden = true; box.blur(); }
  });
  box.addEventListener("blur", () => setTimeout(() => {
    if (document.activeElement !== box) { res.hidden = true; $("top").classList.remove("search-open"); }
  }, 200));
  document.addEventListener("keydown", e => {
    if (!ME || document.querySelector(".dlg,.cam")) return;
    const mod = e.ctrlKey || e.metaKey, key = e.key.toLowerCase();
    if (mod && key === "k") { e.preventDefault(); focusSearch(); }
    else if (mod && /^[1-9]$/.test(key) && ME.nav[Number(key) - 1]) { e.preventDefault(); go("#/" + ME.nav[Number(key) - 1].key); }
    else if (key === "f5") { e.preventDefault(); render(); }
    else if (key === "f1") { e.preventDefault(); info(t("shortcuts"), form([["Ctrl+K", t("searchPh")], ["Ctrl+1…9", t("pages")], ["F5", t("refresh")]])); }
  });
})();

// ---------------------------------------------------------------- sign in
function showLogin(error) {
  stopChatNotices();
  clearInterval(buildShell.tm); clearInterval(buildShell.vt);
  SHELL = null; SEEN = null; LIVE = null; STEP_BADGE = null;
  connectionStatus(false);
  $("toast").hidden = true;
  document.querySelectorAll(".dlg,.cam").forEach(x => x.dispatchEvent(new Event("dismiss")));
  dismissPopup();
  $("gres").hidden = true; $("gsearch").value = ""; setDrawer(false);
  $("side").hidden = true; $("top").hidden = true; $("mobile-shortcuts").hidden = true; $("alerts").replaceChildren();
  const root = $("app").cloneNode(false);
  $("app").replaceWith(root);
  root.removeAttribute("aria-busy");
  const user = inp("text", "", { id: "login-user", autocomplete: "username", autocapitalize: "none", required: true });
  const pass = inp("password", "", { id: "login-pass", autocomplete: "current-password", required: true });
  const toggle = btn("", "eye", "ghost", () => {
    const shown = pass.type === "password";
    pass.type = shown ? "text" : "password";
    toggle.setAttribute("aria-pressed", String(shown));
    toggle.setAttribute("aria-label", t(shown ? "hidePassword" : "showPassword"));
    toggle.title = t(shown ? "hidePassword" : "showPassword");
    toggle.replaceChildren(ic(shown ? "eye-off" : "eye"));
  }, t("showPassword"));
  toggle.setAttribute("aria-label", t("showPassword"));
  toggle.setAttribute("aria-pressed", "false");
  const forgotBtn = btn(t("forgotPass"), null, "link", () => forgotPasswordDialog(user.value, name => {
    if (name) user.value = name;
    pass.value = "";
    pass.focus();
  }));
  const out = h("div");
  if (error) out.append(msg("err", error));
  root.append(h("form", { class: "card login", onsubmit: async e => {
    e.preventDefault(); out.replaceChildren();
    const submit = e.currentTarget.querySelector("button[type=submit]");
    if (submit.disabled) return;
    submit.disabled = true;
    submit.textContent = t("loginWorking");
    try {
      let result;
      try { result = await api("login", { username: user.value, password: pass.value }); }
      catch (err) {                                          // open on another platform: close that one and sign in here?
        if (err.status !== 409 || !(await ask(err.message + "\n\n" + t("takeoverQ"), t("takeoverOk")))) throw err;
        result = await api("login", { username: user.value, password: pass.value, takeover: true });
      }
      if (result.must_change) passwordDialog({ username: user.value, password: pass.value });
      else { ME = result; buildShell(); render(); }
    }
    catch (err) { out.replaceChildren(msg("err", err.message)); pass.select(); }
    finally { submit.disabled = false; submit.textContent = t("signIn"); }
  } }, h("div", { class: "brand" }, h("img", { class: "logo", src: "icon.svg", alt: "" }), h("div", {}, h("b", { text: t("app") }))),
    h("div", { class: "fld" }, h("label", { for: user.id, text: t("user") }), user),
    h("div", { class: "fld" }, h("div", { class: "login-links" }, h("label", { for: pass.id, text: t("pass") }), forgotBtn),
      h("div", { class: "password-field" }, pass, toggle)), out,
    h("button", { class: "btn primary big", type: "submit", text: t("signIn") }), h("div", { class: "muted small", text: t("signInHint") }),
    h("a", { class: "small", href: "/ca", text: t("certHelp") })));
  setTimeout(() => { if (user.isConnected && !root.contains(document.activeElement)) user.focus(); }, 50);
}

function generateTempPassword() {
  const chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789";
  const bytes = new Uint8Array(10);
  crypto.getRandomValues(bytes);
  let out = "Aa1";
  for (const b of bytes) out += chars[b % chars.length];
  return out;
}

function forgotPasswordDialog(hint = "", onDone = null) {
  const target = inp("text", (hint || "").trim(), { autocomplete: "username", autocapitalize: "none", placeholder: t("forgotTarget") });
  const adminUser = inp("text", "", { autocomplete: "username", autocapitalize: "none", placeholder: t("forgotAdmin") });
  const adminPw = inp("password", "", { autocomplete: "current-password", placeholder: t("forgotAdminPw") });
  const newPw = inp("text", generateTempPassword(), { autocomplete: "new-password", placeholder: t("forgotNewPw") });
  const genBtn = btn(t("forgotGen"), "refresh", "", () => { newPw.value = generateTempPassword(); });
  const error = h("div", { role: "alert" });
  const field = (key, control) => h("label", { class: "fld" }, t(key), control);
  dialog(t("forgotTitle"), h("div", { class: "col" },
    h("div", { class: "muted small", text: t("forgotHint") }),
    field("forgotTarget", target),
    field("forgotAdmin", adminUser),
    field("forgotAdminPw", adminPw),
    field("forgotNewPw", h("div", { class: "bar" }, h("div", { class: "grow" }, newPw), genBtn)),
    h("div", { class: "muted small", text: t("forgotOther") }),
    error), [{ text: t("forgotSubmit"), icon: "check", onclick: async () => {
    error.replaceChildren();
    try {
      const res = await api("forgot_password", {
        target_username: target.value, admin_username: adminUser.value,
        admin_password: adminPw.value, new_password: newPw.value,
      });
      toast(`${t("forgotDone")}: ${res.username}`, "ok");
      if (onDone) onDone(res.username);
    } catch (e) {
      error.replaceChildren(msg("err", e.message));
      adminPw.value = "";
      adminPw.focus();
      return false;
    }
  } }]);
  setTimeout(() => (hint ? adminUser : target).focus(), 50);
}

function passwordDialog(login) {
  const old = inp("password", "", { autocomplete: "current-password" });
  const next = inp("password", "", { autocomplete: "new-password" });
  const repeat = inp("password", "", { autocomplete: "new-password" });
  const error = h("div", { role: "alert" });
  const field = (key, input) => h("label", { class: "fld" }, t(key), input);
  dialog(t("changePass"), h("div", { class: "col" }, login ? null : field("oldPass", old),
    field("newPass", next), field("confirmPass", repeat), error), [{ text: t("save"), onclick: async () => {
      try {
        if (next.value !== repeat.value || !next.value) throw new Error(t("passMismatch"));
        if (login) {
          ME = await api("login", { ...login, new_password: next.value });
          buildShell(); render();
        } else await api("password", { password: old.value, new_password: next.value });
        toast(t("passChanged"), "ok");
      } catch (e) { error.replaceChildren(msg("err", e.message)); return false; }
    } }]);
}

// ---------------------------------------------------------------- scanning (keyboard scanners + camera)
function scanInput(ph, onCode, cameraLabel = t("camera"), announce = true) {
  const i = inp("search", "", { placeholder: ph, "aria-label": ph, autocomplete: "off", enterkeyhint: "go" });
  i.addEventListener("keydown", e => {
    if (e.key === "Enter" && i.value.trim()) {
      e.preventDefault(); const v = i.value.trim(); i.value = ""; onCode(v);
    }
  });
  const touch = matchMedia("(any-pointer: coarse)").matches;
  const fromCamera = code => {                      // the code shows in the box, then it is handled like Enter
    i.value = code;
    i.classList.add("got");
    if (announce) toast(tf("camRead", { x: code }), "ok");
    i.classList.remove("got"); i.value = ""; if (i.isConnected) onCode(code);
  };
  const box = h("div", { class: "bar" }, h("div", { class: "srch" }, ic("scan"), i),
    touch ? btn(cameraLabel, "scan", "scan-camera", () => camera(fromCamera)) : null);
  box.input = i;
  box.next = () => touch ? camera(fromCamera) : i.focus();
  return box;
}
function scanNext(scan) { return btn(t("scanNext"), "scan", "", scan.next); }
// Use the browser decoder when it supports the warehouse's labels, otherwise load local ZXing.
let barcodeLibrary;
function loadBarcodeLibrary() {
  if (window.ZXing) return Promise.resolve(window.ZXing);
  barcodeLibrary ||= new Promise((ok, no) => {
    const s = h("script", { src: "vendor/zxing-0.23.0.min.js" });
    s.addEventListener("load", () => ok(window.ZXing));
    s.addEventListener("error", () => { barcodeLibrary = null; no(new Error(t("camNo"))); });
    document.head.append(s);
  });
  return barcodeLibrary;
}
async function barcodeDecoder() {
  // every frame is copied to a canvas first: some phones' BarcodeDetector cannot read a <video> directly
  const cv = document.createElement("canvas"), cx = cv.getContext("2d", { willReadFrequently: true });
  const grab = video => {
    const w = video.videoWidth, hh = video.videoHeight;
    if (!w || !hh || video.readyState < 2) return false;
    const k = Math.min(1, 960 / Math.max(w, hh));            // enough for a label, fast on a phone
    cv.width = Math.round(w * k); cv.height = Math.round(hh * k);
    cx.drawImage(video, 0, 0, cv.width, cv.height);
    return true;
  };
  let det = null, misses = 0, fallback;
  const formats = ["qr_code", "code_128", "ean_13", "ean_8", "code_39", "data_matrix"];
  const useFallback = async () => {
    const zx = await loadBarcodeLibrary();
    const reader = new zx.MultiFormatReader();
    reader.setHints(new Map([[zx.DecodeHintType.POSSIBLE_FORMATS, formats.map(f => zx.BarcodeFormat[f.toUpperCase()])]]));
    return () => {
      const image = new zx.BinaryBitmap(new zx.HybridBinarizer(new zx.HTMLCanvasElementLuminanceSource(cv)));
      try { return reader.decodeWithState(image).getText(); }
      catch (e) { if (!(e instanceof zx.NotFoundException)) throw e; return null; }
    };
  };
  if ("BarcodeDetector" in window) {
    try {
      const have = await BarcodeDetector.getSupportedFormats();
      if (formats.every(f => have.includes(f))) det = new BarcodeDetector({ formats });
    } catch (e) { det = null; }
  }
  if (!det) fallback = await useFallback();
  return async video => {
    if (!grab(video)) return null;
    if (det) {
      try {
        const c = await det.detect(cv);
        misses = 0;
        if (c.length && c[0].rawValue) return c[0].rawValue;
        return null;
      } catch (e) {
        if (++misses >= 5) { fallback = await useFallback(); det = null; }
        return null;
      }
    }
    return fallback();
  };
}
function camError(e) {
  const n = e && e.name;
  const key = n === "NotAllowedError" || n === "SecurityError" ? "camDenied" : n === "NotFoundError" ? "camNone"
    : n === "NotReadableError" || n === "AbortError" ? "camBusy" : "camFail";
  return t(key) + (key === "camFail" && e && e.message ? " " + e.message : "");
}
async function camera(onCode) {
  if (document.querySelector(".cam")) return;
  if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return fail(t("camInsecure"));
  const video = h("video", { autoplay: true, playsinline: true, muted: true });
  const opener = document.activeElement, marker = Date.now();
  let done = false, stream, timer;
  const stop = (back = true, restore = true) => {
    if (done) return;
    done = true;
    clearTimeout(timer);
    stream?.getTracks().forEach(track => track.stop());
    video.srcObject = null;
    window.removeEventListener("popstate", onBack);
    window.removeEventListener("pagehide", onExit);
    window.removeEventListener("keydown", onKey, true);
    box.remove();
    if (back && history.state?.wmsCamera === marker) history.back();
    if (restore && opener?.isConnected) opener.focus({ preventScroll: true });
  };
  const onBack = () => stop(false);
  const onExit = () => stop(false, false);
  const onKey = e => {
    if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); stop(); }
  };
  const close = btn(t("close"), "x", "", () => stop());
  const box = h("div", { class: "cam", role: "dialog", "aria-modal": "true", "aria-label": t("camera") },
    video, h("div", { class: "frame" }), h("div", { class: "camb" }, h("span", { text: t("camHint") }), close));
  box.addEventListener("dismiss", () => stop(false, false));
  try { history.pushState({ ...history.state, wmsCamera: marker }, "", location.href); } catch (e) { /* close still works */ }
  window.addEventListener("popstate", onBack);
  window.addEventListener("pagehide", onExit);
  window.addEventListener("keydown", onKey, true);
  document.body.append(box);
  close.focus({ preventScroll: true });
  let decode;
  try {
    decode = await barcodeDecoder();
    if (done) return;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: false,
        video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 } } });
    } catch (e) {
      if (done) return;
      if (e?.name === "NotAllowedError" || e?.name === "SecurityError") throw e;
      stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
    }
  } catch (e) {
    if (!done) { stop(); fail(decode ? camError(e) : t("camNo")); }
    return;
  }
  if (done) { stream.getTracks().forEach(track => track.stop()); return; }
  video.muted = true; video.srcObject = stream;
  video.play().catch(() => {});
  const tick = async () => {
    if (done) return;
    try {
      const code = await decode(video);
      if (code && !done) { stop(true, false); navigator.vibrate?.(60); onCode(code); return; }
    } catch (e) { /* frame not ready */ }
    if (!done) timer = setTimeout(tick, 150);
  };
  tick();
}
function pickProduct(onPick, title) {                    // product chooser dialog (search + list)
  const s = srch(t("pickPh"));
  let list = [];
  const tb = table([{ t: "Stok kodu", b: 1 }, { t: "Ürün", wrap: 1 }, { t: "Ana", n: 1 }, { t: "Küçük", n: 1 }, { t: "Alanda", n: 1 }], [],
    { select: "single", onOpen: k => { d.close(); onPick(list.find(p => p.id === k)); }, cap: 1 });
  const run = async () => {
    list = await api("products?q=" + encodeURIComponent(s.input.value)).catch(() => []);
    tb.setRows(list.map(p => ({ key: p.id, cells: [p.sku, p.name, { t: fmt(p.ana), v: p.ana }, { t: fmt(p.kucuk), v: p.kucuk }, { t: fmt(p.area), v: p.area }] })));
  };
  s.input.addEventListener("input", debounce(run));
  const d = dialog(title || t("pick"), h("div", { class: "card" }, s, tb.el), [{ text: t("pick"), onclick: () => {
    const k = tb.selected()[0]; if (!k) return false; onPick(list.find(p => p.id === k));
  } }], true);
  run(); setTimeout(() => s.input.focus(), 50);
}

function mobileOperationProduct(scope, onPick) {
  const selection = btn(t("chooseProduct"), "search", "operation-product", () => {
    const search = srch(t("pickPh"));
    search.input.setAttribute("aria-label", t("pickPh"));
    const results = h("div", { class: "operation-product-results" });
    const modal = dialog(t("chooseProduct"), h("div", { class: "operation-product-picker" }, search, results), []);
    let requestId = 0;
    async function load() {
      if (!modal.box.isConnected) return;
      const id = ++requestId, query = search.input.value.trim();
      results.replaceChildren(loadingState());
      try {
        const rows = await api("products?" + new URLSearchParams({ q: query, operation: scope, limit: 40 }));
        if (id !== requestId || search.input.value.trim() !== query || !modal.box.isConnected) return;
        const resultRows = rows.map(product => h("button", { type: "button", class: "operation-product-option", onclick: () => {
          modal.close();
          onPick(product);
        } }, h("strong", { text: product.name || product.sku }),
        h("span", { class: "muted", text: [product.sku, product.brand, modelOf(product)].filter(Boolean).join(" · ") }),
        h("span", { class: "operation-product-amounts" },
          [[t("ana"), product.ana], [t("kucuk"), product.kucuk], [t("area"), product.area]].map(([label, amount]) =>
            h("span", {}, h("small", { text: label }), h("b", { text: fmt(amount) }))))));
        if (!resultRows.length) resultRows.push(h("p", { class: "muted", text: t("noProductHere") }));
        results.replaceChildren(...resultRows);
      } catch (error) {
        if (id === requestId && search.input.value.trim() === query && modal.box.isConnected)
          results.replaceChildren(retryState(t("pageUnavailable"), error.message, load));
      }
    }
    const searchLater = debounce(load, 180);
    search.input.addEventListener("input", () => {
      results.replaceChildren(loadingState());
      searchLater();
    });
    load();
  });
  selection.setId = (id, product) => selection.replaceChildren(ic(id ? "box" : "search"),
    id && product ? [product.sku, product.name].filter(Boolean).join(" · ") : t("chooseProduct"));
  return selection;
}

// ---------------------------------------------------------------- product info (desktop: ProductInfoDialog)
async function stockCorrection(id, initial, onSaved) {
  const owner = ME;
  let data;
  try { data = await rd("stock_correction", { id }); }
  catch (error) { if (ME === owner) fail(error); return; }
  if (ME !== owner) return;
  const field = (title, control, cls) => h("label", { class: cls }, h("span", { text: title }), control);
  const option = (value, caption) => h("option", { value, text: caption });
  const address = sel([["", tr("Depo / raf seçin")], ...data.locations.map(loc => [loc.address,
    loc.wh === "KUCUK" ? t("kucuk") : loc.address])], initial?.location || "");
  const lot = sel([], "");
  const step = data.decimals ? 0.001 : 1;
  const qty = inp("number", "", { min: 0, max: 1e12, step, required: true, inputmode: data.decimals ? "decimal" : "numeric" });
  const reason = h("textarea", { rows: 2, maxlength: 200, required: true });
  const expiry = inp("date", "");
  const expiryField = field(t("expiry"), expiry);
  const current = h("strong"), delta = h("strong");
  const unit = tr(data.unit);
  const summary = h("div", { class: "correction-summary", "aria-live": "polite" },
    h("div", {}, h("span", { text: tr("Mevcut miktar") }), current),
    h("div", {}, h("span", { text: tr("Fark") }), delta));
  let lots = [], save, uncertain = false;
  const picked = () => lot.value === "new" ? { qty: 0, batch: null } : lots[lot.value];
  function refresh() {
    const selected = picked();
    const difference = selected && qty.value !== "" ? Math.round((Number(qty.value) - selected.qty) * 1000) / 1000 : null;
    current.textContent = selected ? `${fmt(selected.qty)} ${unit}` : "—";
    delta.textContent = difference === null ? "—" : `${difference > 0 ? "+" : ""}${fmt(difference)} ${unit}`;
    delta.className = difference > 0 ? "tone-success" : difference < 0 ? "tone-danger" : "";
    if (save) save.disabled = uncertain || !selected || !difference || !qty.validity.valid || !reason.value.trim();
  }
  function loadQuantity() {
    const selected = picked();
    qty.disabled = !selected;
    qty.value = selected?.qty ?? "";
    expiry.value = "";
    expiryField.hidden = lot.value !== "new" || data.has_expiry === false;
    refresh();
  }
  function loadLots(batch) {
    lots = data.locations.find(loc => loc.address === address.value)?.lots || [];
    lot.disabled = !address.value;
    lot.replaceChildren(option("", tr("Parti seçin")), ...lots.map((row, i) =>
      option(String(i), `${tr(row.label)} · ${fmt(row.qty)} ${unit}`)), option("new", tr("Yeni parti")));
    const index = lots.findIndex(row => row.batch === batch);
    lot.value = index < 0 ? "" : String(index);
    loadQuantity();
  }
  address.addEventListener("change", () => loadLots());
  lot.addEventListener("change", loadQuantity);
  qty.addEventListener("input", refresh);
  reason.addEventListener("input", refresh);
  const modal = dialog(tr("Stok düzelt"), h("div", { class: "correction-form" },
    h("p", { class: "correction-product", text: [data.sku, data.name].filter(Boolean).join(" · ") }),
    field(tr("Depo / raf"), address), field(t("lot"), lot), summary, field(tr("Doğru miktar"), qty),
    expiryField, field(tr("Gerekçe"), reason)), [{ text: tr("Düzeltmeyi kaydet"), icon: "check", onclick: async () => {
    const selected = picked();
    if (uncertain || !selected || !qty.reportValidity() || !reason.value.trim()) return false;
    try {
      await act("stock_correct", { id, address: address.value, batch: selected.batch, quantity: qty.value,
        expected: selected.qty, reason: reason.value, expiry: expiryField.hidden ? "" : expiry.value });
    } catch (error) {
      uncertain = error.kind === "network" || error.kind === "response" || error.status >= 500;
      setTimeout(refresh, 0);
      if (uncertain) throw new Error(tr("Kayıt doğrulanamadı. Pencereyi kapatıp yeniden açarak güncel stoğu kontrol edin."));
      throw error;
    }
    onSaved?.();
  } }]);
  modal.box.classList.add("stock-correction-dialog");
  save = modal.box.querySelector(".dlg-actions button:last-child");
  loadLots(initial?.batch);
}

async function productInfo(id) {
  const root = $("app"), owner = ME;
  let d;
  try { d = await api("product?id=" + encodeURIComponent(id)); }
  catch (e) { if (root.isConnected && ME === owner) fail(e); return; }
  if (!root.isConnected || ME !== owner) return;
  const p = d.product, tot = d.totals, unit = tr(p.unit);
  const rule = wh => { const r = d.rules[wh]; if (!r) return [`${unit} · ${t("ruleNone")}`, "muted"];
    if (tot[wh] <= r.min) return [`${unit} · ${t("min")} ${fmt(r.min)} — ${t("critical")}`, "danger"];
    return [`${unit} · ${t("min")} ${fmt(r.min)}${r.max ? " / " + t("target") + " " + fmt(r.max) : ""}`, "success"]; };
  const k1 = kpi(t("ana"), "layers", "primary"), k2 = kpi(t("kucuk"), "box", "success"), k3 = kpi(t("area"), "activity", "warning"), k4 = kpi(t("total"), "database", "muted");
  k1.set(fmt(tot.ANA), ...rule("ANA")); k2.set(fmt(tot.KUCUK), ...rule("KUCUK")); k3.set(fmt(tot.area), `${unit} · ${t("inMachines")}`); k4.set(fmt(tot.all), unit);
  const photoNames = { 1: t("firstPhoto"), 2: t("secondPhoto"), 3: t("thirdPhoto") };
  const slots = d.photo_slots || [];
  const photo = slots.length ? h("img", { class: "bigphoto" }) : h("div", { class: "bigphoto empty" }, ic("box"));
  const photoLink = h("a", { target: "_blank", rel: "noopener", title: t("enlarge") });   // click: full size (like the machine plate photo)
  function showPhoto(slot) { photo.src = photoLink.href = `/api/photo?id=${p.id}&slot=${slot}`; photo.alt = photoNames[slot]; }
  if (slots.length) showPhoto(slots[0]);
  if (slots.length) photoLink.append(photo);
  const photoPanel = h("div", { class: "fix col" }, slots.length ? photoLink : photo, slots.length > 1
    ? seg(slots.map(slot => [slot, photoNames[slot]]), slots[0], showPhoto) : null);
  const specGrid = h("div", { class: "spec-grid" }, d.tech.map(([a, b]) => h("div", { class: "spec-cell" },
    h("span", { class: "muted small", text: a }), h("b", { text: b }))));
  const tabs = h("div", { class: "tabbody" });
  const stockT = table([{ t: "Depo" }, { t: t("place") }, { t: t("kind") }, { t: t("lot") }, { t: t("qty"), n: 1, b: 1 }, { t: t("expiry") }],
    d.stock.map((r, i) => ({ key: i, cells: [tr(r.wh_name), r.location, tr(r.kind_name), r.batch_label || t("noLot"), { t: `${fmt(r.qty)} ${unit}`, v: r.qty },
      { t: r.expiry ? day(r.expiry) : t("expiryFree"), v: r.expiry || "", cls: r.expiry && r.expiry < iso(new Date()) ? "tone-danger" : "" }] })),
    { empty: t("noStock") });
  const moves = table([{ t: t("date") }, { t: t("op") }, { t: t("qty"), n: 1 }, { t: t("from") }, { t: t("to") }, { t: t("lot") }, { t: t("userH") }, { t: "Makine / ref" }],
    d.recent.map((m, i) => ({ key: i, cls: m.reversed ? "undone" : "", cells: [{ t: dt(m.ts), v: m.ts }, tr(m.type_label), { t: fmt(m.qty), v: m.qty }, m.from, m.to, m.batch, m.user, m.ref] })));
  const addrPills = list => (list && list.length ? list.map(a => h("span", { class: "pill primary mono", text: a })) : [h("span", { class: "muted", text: "—" })]);
  const more = h("div", { class: "col" },
    h("div", {}, h("b", { text: t("definedShelves") }),
      h("div", { class: "bar small" }, h("span", { class: "muted", text: t("ana") + ":" }), ...addrPills(d.addresses.ANA)),
      h("div", { class: "bar small" }, h("span", { class: "muted", text: t("kucuk") + ":" }), ...addrPills(d.addresses.KUCUK))),
    h("div", {}, h("b", { text: t("machines") }),
      d.machine_places.length ? h("table", { class: "kv" }, h("tbody", {},
        h("tr", {}, ["machineH", "lineH", "stationH"].map(x => h("td", { class: "muted", text: t(x) }))),
        d.machine_places.map(m => h("tr", {}, [m.name, m.line, m.station].map(x => h("td", { text: x || "—" }))))))
        : h("div", { class: "muted", text: "—" })),
    d.alternatives.length ? h("div", {}, h("b", { text: t("alts") }), ...d.alternatives.map(a => h("div", { class: "bar small" },
      h("b", { text: a.sku }), h("span", { text: a.name || "" }), h("span", { class: "pill " + (a.available > 0 ? "success" : ""), text: `${fmt(a.available)} ${tr(a.unit)}` })))) : null);
  const tabSeg = seg([["s", `${t("stockInStore")} · ${d.stock.length}`], ["r", t("rulesMachines")], ["m", `${t("recent")} · ${d.recent.length}`]], "s",
    v => tabs.replaceChildren(v === "s" ? stockT.el : v === "r" ? more : moves.el));
  tabs.append(stockT.el);
  const ifsTone = p.ifs_state === "approved" ? "success" : p.ifs_state === "pending" ? "warning" : "danger";
  const ifsLabel = p.ifs_state === "pending" ? `${p.ifs_code} · ${t("ifsWait")}` : p.ifs_code || t("ifsYok");
  const copySku = btn("", "copy", "ghost", () => {
    if (navigator.clipboard) navigator.clipboard.writeText(p.sku).then(() => toast(t("skuCopied"), "ok")).catch(() => {});
  }, t("copySku"));
  let dd;
  const jump = href => { dd.close(); go(href); };
  const quickActs = [];
  if (p.active !== false && can("stock_correct"))
    quickActs.push(btn(tr("Stok düzelt"), "edit", "", () => stockCorrection(p.id, null, () => {
      dd.close();
      productInfo(p.id);
    })));
  const research = productSearchUrl({ ...p, model: p.model ?? modelOf(p), name: p.raw_name ?? p.name });
  if (research) quickActs.push(productSearchLink(research));
  if (p.active !== false && can("operate")) {
    quickActs.push(btn(t("quickReceive"), "inbox", "", () => jump("#/operations/receive/" + p.id)),
      btn(t("quickTransfer"), "truck", "", () => jump("#/operations/transfer/" + p.id)),
      btn(t("quickIssue"), "check", "", () => jump("#/operations/issue/" + p.id)));
  }
  if (p.active !== false && can("labels")) quickActs.push(btn(t("quickLabel"), "tag", "", () => jump("#/labels")));
  dd = dialog(`${t("productInfo")} · ${p.sku}`, h("div", { class: "pinfo" },
    h("div", { class: "pinfo-hero" }, h("div", { class: "w2 col" },
      h("div", { class: "bar" }, h("h1", { text: p.sku }), copySku,
        h("span", { class: "pill primary", text: tr(p.category || "Kategorisiz") }),
        h("span", { class: "pill", text: unit }),
        h("span", { class: "pill " + ifsTone, text: ifsLabel })),
      h("h3", { text: p.name }),
      h("div", { class: "muted", text: [p.brand, modelOf(p), p.supplier].filter(Boolean).join(" · ") }),
      quickActs.length ? h("div", { class: "bar" }, ...quickActs) : null,
      d.tech.length ? [h("b", { text: t("techInfo") }), specGrid] : null,
      p.description ? h("div", { class: "muted", text: p.description }) : null), photoPanel),
    h("div", { class: "kpis" }, k1, k2, k3, k4), tabSeg, tabs,
    h("div", { class: "muted small", text: d.last_move ? `${t("lastMove")}: ${dt(d.last_move)}` : "" })),
    can("catalog") ? [{ text: t("edit"), icon: "edit", cls: "", onclick: () => { dd.close(); productEdit(p.id); } }] : [], true);
}
