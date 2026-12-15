// Copyright (c) 2026 Selim Birincioğlu. MIT License.
"use strict";

Object.assign(L, {
  guideOpen: "Kullanım kılavuzunu aç", licenseDevice: "Lisans ve cihaz", licenseOwner: "Lisans sahibi",
  deviceCode: "Cihaz kodu", copyDevice: "Cihaz kodunu kopyala", copiedDevice: "Cihaz kodu panoya kopyalandı",
  packagedBuild: "Windows paketi", devBuild: "Geliştirme sürümü", activationNeeded: "Etkinleştirme gerekiyor",
  schemaVersion: "Veritabanı şeması", developerName: "Geliştirici", systemName: "İşletim sistemi",
  updateTitle: "Güncelleme", checkNow: "Şimdi kontrol et", updateUnknown: "Klasör ayarlanmamış",
  updateUnavailable: "Klasöre ulaşılamıyor", updateCurrent: "Yeni sürüm bulunamadı", updateAvailable: "Yeni sürüm var",
  releaseNotes: "Sürüm notları", releaseInfo: "Sürüm bilgileri",
  selectedTheme: "Seçili tema", systemThemeMatch: "Sistemle eşleşen tema",
  presetAccent: "Bu tema kendi vurgu rengini kullanır",
  githubProfile: "GitHub profili", projectRepository: "Proje deposu",
  updateDesktop: "Güncellemeyi sunucu bilgisayardaki masaüstü uygulamasından başlatın.",
  generalSettings: "Genel", stockSettings: "Stok ve denetim", dataSettings: "Veri ve yedek",
  notifySettings: "Bildirim ve arka plan", supportSettings: "Destek", aboutSettings: "Hakkında",
  myAccount: "Hesabım", myPassword: "Parolamı değiştir", appearance: "Görünüm", themeName: "Tema",
  accentName: "Vurgu rengi", companyName: "Firma adı", factorName: "Uyarı eşiği",
  expiryDays: "Son kullanma uyarısı", daysBefore: "gün önce", idleName: "Oturum zaman aşımı",
  minutes: "dk", verifyStock: "Olası hataları denetle", stockChecks: "Veri tutarlılığı",
  backupName: "Yedek al", manualBackup: "Yedek sunucudaki backups/manual klasörüne kaydedilir.",
  weeklyReport: "Haftalık Excel raporu", reportDay: "Gönderim günü", enabled: "Açık", disabled: "Kapalı",
  reportMailSetup: "SMTP sunucusunu, alıcıları ve gönderim saatini masaüstü uygulamasındaki Bildirim ayarlarından yapılandırın.",
  mon: "Pazartesi", tue: "Salı", wed: "Çarşamba", thu: "Perşembe", fri: "Cuma", sat: "Cumartesi", sun: "Pazar",
  versionName: "Sürüm", webSessions: "Açık oturumlar", accessLog: "Erişim kaydı", webConnection: "Bağlantı",
  serverStart: "Başlangıç", certFingerprint: "Sertifika parmak izi", certExpires: "Sertifika bitişi",
  webDevice: "Cihaz", webIp: "IP adresi", lastSeen: "Son etkinlik", requestCount: "İstek",
  requestToday: "Bugün istek", operationsToday: "Bugün işlem", loginFailures: "Hatalı giriş",
  endSession: "Oturumu kapat", endAll: "Tüm oturumları kapat", detailsName: "Ayrıntı",
  allUsers: "Tüm kullanıcılar", loginsOnly: "Girişler", errorsOnly: "Hatalar", importantOnly: "Önemli",
  searchLog: "IP, cihaz, ayrıntı ara…", latency: "Süre (ms)", statusName: "Sonuç",
  noIssues: "Sorun bulunamadı", refreshSettings: "Yenile", allItems: "Tümü", started: "Açık oturum",
  todayName: "Bugün", dateRange7: "7 gün", dateRange30: "30 gün", dateRange90: "90 gün",
  appInfo: "Uygulama bilgileri", serverPage: "İstatistikler", otherCards: "Diğer ağ kartları (sanal ağ veya VPN olabilir):", auditPage: "Denetim kaydı",
  consistencyCheck: "Stok tutarlılığını kontrol et", ledgerName: "Hareket defteri", differencesName: "Fark",
  techTitle: "Teknik bilgi", appName2: "Uygulama", runtimeName: "Çalışma ortamı", componentsTitle: "Açık kaynak bileşenler",
  componentsSub: "Bu uygulama aşağıdaki açık kaynak yazılımlarla geliştirilmiştir",
  updateSub: "Ağ klasöründeki yeni sürüm arka planda kontrol edilir; internet gerekmez",
  updateSetup: "Klasör, sunucu bilgisayardaki masaüstü uygulamasında seçilir: Ayarlar → Hakkında → Güncelleme → Klasör seç.",
  devNote: "Geliştirme sürümü (cihaz kilidi yok)",
  legalTitle: "Lisans ve sözleşmeler", legalSub: "Kurulumda gösterilen metinler",
  legal_terms: "Lisans ve Kullanım Bilgileri", legal_privacy: "Kişisel Veriler (KVKK)",
  legalMissing: "Metin bulunamadı. Uygulamayı yeniden kurun.",
  xlTitle: "Excel'den aktarım", xlSub: "Boş şablonu doldurun, sonra aktarın. Kaydetmeden önce dosya kontrol edilir",
  xlProducts: "Ürünler (stok değişmez)", xlMachines: "Makineler", xlProductBtn: "Excel'den ürün aktar",
  xlMachineBtn: "Excel'den makine aktar", xlTemplate: "Boş şablon oluştur", xlFilled: "Kayıtlı ürünleri indir",
  xlNote: "Dosya kontrol edildi, henüz hiçbir şey kaydedilmedi. Hatalı satırlar aktarılmaz; stok değişmez.",
  xl_new: "Yeni", xl_update: "Güncellenecek", xl_same: "Değişmeyecek", xl_photos: "Resim", xl_note: "Uyarı", xl_error: "Hatalı",
  xlPhotoErr: "Açılamayan resimler alınmadı. Excel satırları: {rows}",
  xlIgnored: "Kullanılmayan sütunlar", xlRow: "Satır no", xlRecord: "Kayıt", xlState: "Durum", xlIssue: "Açıklama", xlApply: "Aktar",
  xlIfs: "Dosyadaki IFS kodları yönetici onayına gönderilir.",
  xlSaved: "{n} kayıt aktarıldı",
  systemInfo: "Sistem bilgisi", copyInfo: "Sistem bilgisini kopyala", copiedInfo: "Sistem bilgisi panoya kopyalandı"
});

ROUTES.settings = async (root, section = "general", sub = "") => {
  header(root, "settings");
  const d = await rd("settings");
  const sections = [["general", "generalSettings"], ["stock", "stockSettings"], ["data", "dataSettings"],
    ["notify", "notifySettings"], ["web", "serverPage"], ["support", "supportSettings"], ["about", "aboutSettings"]];
  if (!sections.some(([key]) => key === section)) section = "general";
  const body = h("div", { class: "settings-body" });
  root.append(h("div", { class: "settings-layout" }, h("div", { class: "settings-menu" },
    sections.map(([key, label]) => h("a", { href: "#/settings/" + key, text: t(label), class: section === key ? "active" : "" }))), body));

  function setting(title, key, input, suffix = "") {
    const submit = h("button", { class: "btn primary", type: "submit" }, ic("check"), t("save"));
    const row = h("form", { class: "bar", onsubmit: async event => {
      event.preventDefault(); submit.disabled = true;
      try {
        const result = await act("setting_save", { key, value: input.value });
        input.value = result.value;
        if (key === "company_name") { ME.company = result.value; $("company").textContent = result.value; }
      } catch (e) { fail(e); } finally { submit.disabled = false; }
    } }, input, suffix, submit);
    input.setAttribute("aria-label", t(title));
    return card(t(title), "", [], row);
  }
  if (section === "general") {
    const dataset = document.documentElement.dataset;
    const themeButtons = META.themes.map(([key, title]) => {
      const [bg, sidebar, surface, primary] = META.themePreviews[key === "system" ? "light" : key];
      const preview = h("span", { class: "theme-preview", "aria-hidden": "true",
        style: `--preview-bg:${bg};--preview-side:${sidebar};--preview-surface:${surface};--preview-accent:${primary}` });
      if (key === "system") {
        const [darkBg, , , darkPrimary] = META.themePreviews.dark;
        preview.classList.add("system");
        preview.style.setProperty("--preview-dark-bg", darkBg);
        preview.style.setProperty("--preview-dark-accent", darkPrimary);
      }
      return h("button", { type: "button", class: "btn theme-choice", "data-choice": key,
        onclick: () => applyTheme(key, true) }, preview, tr(title));
    });
    const theme = h("div", { id: "settings-theme", class: "theme-choices", role: "group", "aria-label": t("themeName") }, themeButtons);
    const themeNote = h("p", { class: "theme-note", role: "status" });
    const swatches = META.accents.map(([key, title, light, dark]) => h("button", {
      type: "button", class: "btn accent-swatch", "data-choice": key, "aria-label": tr(title), title: tr(title),
      style: `--swatch-light:${light};--swatch-dark:${dark}`, onclick: () => {
        dataset[dataset.theme === "dark" ? "darkAccent" : "lightAccent"] = key;
        applyTheme(dataset.themePreference, true);
      }
    }, ic("check")));
    const accent = h("div", { class: "accent-choices" }, swatches);
    const accentNote = h("span", { class: "theme-note", role: "status" });
    const sync = () => {
      const fixed = !(dataset.theme in META.defaultAccents);
      themeButtons.forEach(button => button.setAttribute("aria-pressed", button.dataset.choice === dataset.themePreference));
      const title = META.themes.find(([key]) => key === dataset.theme)[1];
      themeNote.textContent = t(dataset.themePreference === "system" ? "systemThemeMatch" : "selectedTheme") + " · " + tr(title);
      accent.hidden = fixed;
      swatches.forEach(button => button.setAttribute("aria-pressed", button.dataset.choice === dataset.accent));
      accentNote.textContent = fixed ? t("presetAccent") : tr(META.accents.find(([key]) => key === dataset.accent)[1]);
    };
    sync();
    theme.addEventListener("wms-theme-change", sync);
    body.append(card(t("myAccount"), ME.full_name + " · " + ME.role_label, [btn(t("myPassword"), "lock", "", () => passwordDialog())]),
      card(t("appearance"), "", [], h("div", { class: "appearance-settings" },
        h("div", {}, h("strong", { text: t("themeName") }), theme, themeNote),
        h("div", { role: "group", "aria-label": t("accentName") }, h("strong", { text: t("accentName") }),
          h("div", { class: "accent-line" }, accent, accentNote)))),
      card(t("chatSettings"), "", [], chatSoundSetting()));
  } else if (section === "stock") {
    const consistency = btn(t("consistencyCheck"), "shield", "primary", async () => {
      consistency.disabled = true;
      try {
        const v = await api("stock_integrity");
        const status = chain => chain.ok ? "✓ " + fmt(chain.checked) : "✕ #" + chain.first_bad;
        info(t("stockChecks"), h("div", {}, form([[t("ledgerName"), status(v.ledger)], [t("auditPage"), status(v.audit)],
          [t("differencesName"), fmt(v.differences)]]), v.problems.map(problem => msg("err", tr(problem)))));
      } catch (e) { fail(e); } finally { consistency.disabled = false; }
    });
    const check = btn(t("verifyStock"), "shield", "", async () => {
      check.disabled = true;
      try {
        const result = await api("stock_audit");
        info(t("stockChecks"), result.rows.length ? table([{ t: t("statusName") }, { t: t("productInfo") }, { t: t("detailsName") }],
          result.rows.map(r => ({ cells: [tr(r.severity_text), r.sku || "—", tr(r.title) + " · " + tr(r.detail)] }))).el : msg("ok", t("noIssues")));
      } catch (e) { fail(e); } finally { check.disabled = false; }
    });
    body.append(setting("companyName", "company_name", inp("text", d.company_name, { maxlength: 60 })),
      setting("factorName", "warning_factor", inp("number", d.warning_factor, { min: 1, max: 5, step: .01, required: true })),
      setting("expiryDays", "expiry_warn_days", inp("number", d.expiry_warn_days, { min: 1, max: 365, required: true }), t("daysBefore")),
      setting("idleName", "session_idle_min", inp("number", d.session_idle_min, { min: 0, max: 480, required: true }), t("minutes")),
      card(t("stockChecks"), "", [consistency, check]));
  } else if (section === "data") {
    const result = h("div", { role: "status" });
    const backup = btn(t("backupName"), "database", "primary", async () => {
      backup.disabled = true;
      try { result.replaceChildren(msg("ok", (await api("backup", {})).file)); }
      catch (e) { fail(e); } finally { backup.disabled = false; }
    });
    if (can("catalog")) body.append(card(t("xlTitle"), t("xlSub"), [], form([["products", "xlProducts", "xlProductBtn"],
      ["machines", "xlMachines", "xlMachineBtn"]].map(([kind, title, text]) =>
      [t(title), h("div", { class: "bar" }, excelImportButton(kind, t(text)), linkBtn(t("xlTemplate"), "download", "/api/x/template_" + kind),
        kind === "products" ? linkBtn(t("xlFilled"), "download", "/api/x/template_filled") : null)]))));
    body.append(card(t("dataSettings"), t("manualBackup"), [backup], result));
  } else if (section === "notify") {
    body.append(h("p", { class: "muted", text: t("reportMailSetup") }),
      setting("weeklyReport", "report_weekly", sel([["0", t("disabled")], ["1", t("enabled")]], d.report_weekly)),
      setting("reportDay", "report_weekday", sel(["mon", "tue", "wed", "thu", "fri", "sat", "sun"].map((x, i) => [i, t(x)]), d.report_weekday)));
  } else if (section === "web") {
    await webAdmin(body, sub || "statistics");
  } else if (section === "support") {
    const {rows} = await api("support_info");
    body.append(card(t("systemInfo"), "", [copyInfoButton(rows)], table([{ t: t("systemInfo") }, { t: t("detailsName"), wrap: true }],
      rows.map(([k, v]) => ({ cells: [tr(k), tr(v)] }))).el), card(t("supportSettings"), "", [], h("div", { class: "bar" },
      linkBtn(t("serverPage"), "database", "#/settings/web"), linkBtn(t("auditPage"), "shield", "#/audit_log"))));
  } else {
    const about = await api("about");
    if (!root.isConnected) return;
    const guide = linkBtn(t("guideOpen"), "list", "/api/guide", "primary");
    guide.target = "_blank"; guide.rel = "noopener";
    const author = h("a", { href: about.author_url, target: "_blank", rel: "noopener", text: about.author });
    const repository = linkBtn(t("projectRepository"), "archive", about.project_url);
    const profile = linkBtn(t("githubProfile"), "user", about.author_url);
    for (const link of [repository, profile]) {
      link.target = "_blank";
      link.rel = "noopener noreferrer";
    }
    const hero = h("div", { class: "about-hero" }, h("img", { src: "icon.svg", alt: "" }),
      h("div", { class: "col" }, h("h2", { text: t("app") }), h("div", { class: "muted", text: about.tagline }),
        h("div", { class: "bar" }, pill(`${t("versionName")} ${about.version}`, "primary"),
          pill(t(about.packaged ? "packagedBuild" : "devBuild"), "muted")),
        h("div", { class: "bar" }, guide, copyInfoButton(), linkBtn(t("supportSettings"), "activity", "#/settings/support"))));
    const updateStatus = h("div", { role: "status", class: "muted", text: "—" }), notes = h("div", { class: "about-notes" });
    const check = btn(t("checkNow"), "refresh", "", async () => {
      check.disabled = true; updateStatus.textContent = t("loading"); notes.replaceChildren();
      try {
        const r = await api("about_update");
        const states = { available: "updateAvailable", current: "updateCurrent", unconfigured: "updateUnknown", unavailable: "updateUnavailable" };
        updateStatus.replaceChildren(pill(t(states[r.state]), { available: "primary", current: "success", unavailable: "warning" }[r.state] || "muted"),
          r.version ? " " + r.version : "");
        if (r.state === "unconfigured") put(notes, h("div", { class: "muted", text: t("updateSetup") }));
        if (r.state === "available") put(notes, h("div", { text: t("updateDesktop") }),
          r.notes ? h("details", {}, h("summary", { text: t("releaseNotes") }), h("p", { text: r.notes })) : null);
      } catch (error) { updateStatus.replaceChildren(msg("err", error.message)); }
      finally { check.disabled = false; }
    });
    const history = h("details", {},
      h("summary", { text: t("releaseNotes") }),
      (about.release_history || []).map(([version, items]) =>
        h("details", {}, h("summary", { text: version }), h("ul", {}, items.map(text => h("li", { text }))))));
    body.append(hero,
    card("GitHub", `${about.author} · @${about.github_username}`, [], h("div", { class: "bar" }, repository, profile)),
    card(t("releaseInfo"), `${t("versionName")} ${about.version}`, [], history),
    card(t("updateTitle"), t("updateSub"), [check], updateStatus, notes),
    card(t("techTitle"), "", [], form([[t("appName2"), `${t("app")} ${about.version}`], [t("schemaVersion"), String(about.schema)],
      [t("developerName"), author], [t("runtimeName"), about.runtime], [t("systemName"), about.system], [t("companyName"), d.company_name || "—"]])),
    card(t("componentsTitle"), t("componentsSub"), [], h("table", { class: "kv about-components" }, h("tbody", {}, about.components.map(([name, use, lic]) =>
      h("tr", {}, h("td", {}, h("b", { text: name })), h("td", { class: "muted wrap", text: use }), h("td", { class: "muted wrap", text: lic })))))),
    card(t("legalTitle"), t("legalSub"), [], h("div", { class: "bar" }, about.legal.map(x =>
      btn(t("legal_" + x.key), x.key === "privacy" ? "shield" : "list", "", () => dialog(t("legal_" + x.key),
        h("div", { class: "legal-text", text: (loc().startsWith("en") ? x.en : x.tr) || t("legalMissing") })))))),
    h("div", { class: "muted small", text: about.copyright }));
    check.click();
  }
};

function excelImportButton(kind, text, onDone) {                // choose a file → what would happen → confirm
  const file = h("input", { type: "file", accept: ".xlsx,.xlsm", hidden: true });
  const open = btn(text, "upload", "", () => file.click());
  file.addEventListener("change", async () => {
    if (!file.files[0]) return;
    open.disabled = true;
    try {
      const data = await fileB64(file.files[0]);
      const r = await api("w/excel_setup", { kind, data });
      const rows = [...["new", "update", "same", "photos", "note", "error"].filter(k => r[k] || k === "new" || k === "update").map(k => [t("xl_" + k), String(r[k])]),
        ...r.new_names.filter(([, names]) => names.length).map(([title, names]) => [tr(title), names.join(", ")]),
        r.ignored.length ? [t("xlIgnored"), r.ignored.join(", ")] : null].filter(Boolean);
      const bad = x => x.state === "error";
      const lines = [...[...r.issues].sort((a, b) => bad(b) - bad(a) || a.row - b.row)
        .map(x => [x.row, { node: pill(t(bad(x) ? "xl_error" : "xl_note"), bad(x) ? "danger" : "warning") }, x.title || "—", x.note]),
        ...r.changes.map(x => [x.row, { node: pill(t("xl_update"), "primary") }, x.title || "—",
          x.fields.map(([f, a, b]) => `${tr(f)}: ${a || "—"} → ${b}`).join(" · ")])];
      const issues = table([{ t: t("xlRow"), n: 1 }, { t: t("xlState") }, { t: t("xlRecord"), wrap: 1 }, { t: t("xlIssue"), wrap: 1 }],
        lines.map((cells, i) => ({ key: i, cells })), { cap: 1 });
      dialog(text, h("div", { class: "col" }, h("p", { class: "muted", text: t("xlNote") }), form(rows),
        lines.length ? issues.el : null, kind === "products" ? h("p", { class: "muted", text: t("xlIfs") }) : null), r.new + r.update ? [{ text: t("xlApply"), icon: "check", onclick: async () => {
        const done = await act("excel_setup", { kind, data, apply: true });
        toast(t("xlSaved").replace("{n}", done.saved), "ok");
        if ((done.photo_errors || []).length) toast(t("xlPhotoErr").replace("{rows}", done.photo_errors.join(", ")), "err");
        onDone?.();
      } }] : [], true);
    } catch (e) { fail(e); } finally { open.disabled = false; file.value = ""; }
  });
  return h("span", {}, open, file);
}

function copyInfoButton(rows) {                         // Support and About (About loads the rows on the first click)
  return btn(t("copyInfo"), "copy", "", async () => {
    try {
      rows = rows || (await api("support_info")).rows;
      await navigator.clipboard.writeText(rows.map(([k, v]) => tr(k) + " · " + v).join("\n"));
      toast(t("copiedInfo"), "ok");
    } catch (e) { fail(e); }
  });
}

// Web server (a section of Settings): connection, open sessions, access log
async function webAdmin(root, tab) {
  if (!["statistics", "sessions", "log"].includes(tab)) tab = "statistics";
  root.append(seg([["statistics", t("serverPage")], ["sessions", t("webSessions")], ["log", t("accessLog")]], tab,
    key => go(key === "statistics" ? "#/settings/web" : "#/settings/web/" + key)));
  if (tab === "statistics") return statisticsView(root);
  const [server, logs] = await Promise.all([api("web_admin"), rd("access_log")]);
  root.append(h("div", { class: "bar" }, h("span", { class: "grow" }), btn(t("refreshSettings"), "refresh", "", render)));
  const metrics = [["started", "users", server.sessions.length], ["requestToday", "activity", logs.summary.requests],
    ["operationsToday", "repeat", logs.summary.operations], ["loginFailures", "lock", logs.summary.failed_logins]];
  root.append(h("div", { class: "kpis" }, metrics.map(([label, icon, value]) => {
    const box = kpi(t(label), icon, label === "loginFailures" ? "warning" : "primary"); box.set(fmt(value)); return box;
  })), card(t("webConnection"), "", [], form([["HTTPS", server.urls.join(" · ")], server.other_urls.length ? [t("otherCards"), server.other_urls.join(" · ")] : null,
    [t("serverStart"), dt(server.started_at)],
    [t("certFingerprint"), h("code", { class: "cert-fingerprint", text: server.fingerprint })], [t("certExpires"), server.cert_until]])));
  if (tab !== "log") {
    let selected = "";
    const end = async all => {
      if (!all && !selected) return;
      if (!await ask(t(all ? "endAll" : "endSession") + "?")) return;
      try { await api("end_sessions", all ? { all: true } : { sid: selected }); render(); } catch (e) { fail(e); }
    };
    const one = btn(t("endSession"), "lock", "", () => end(false)); one.disabled = true;
    const all = btn(t("endAll"), "lock", "", () => end(true));
    const list = table(["userH", "webIp", "webDevice", "serverStart", "lastSeen", "requestCount"].map(k => ({ t: t(k) })),
      server.sessions.map(r => ({ key: r.sid, cells: [r.username, r.ip, r.device, dt(r.created), dt(r.seen), r.requests] })),
      { select: "single", onSelect: keys => { selected = keys[0]; one.disabled = !selected; } });
    root.append(card(t("webSessions"), "", [one, all], list.el)); return;
  }
  const days = sel([[1, t("todayName")], [7, t("dateRange7")], [30, t("dateRange30")], [90, t("dateRange90")]]);
  const kind = sel([["important", t("importantOnly")], ["all", t("allItems")], ["logins", t("loginsOnly")], ["errors", t("errorsOnly")]]);
  const users = sel([["", t("allUsers")], ...logs.users.map(u => [u, u])]);
  const search = srch(t("searchLog"), load);
  const excel = linkBtn(t("excelOut"), "download", "/api/x/access_log");
  const filters = () => ({ days: days.value, kind: kind.value, user: users.value, q: search.input.value });
  excel.addEventListener("click", () => { excel.href = "/api/x/access_log?" + new URLSearchParams(filters()); });
  const list = table(["date", "userH", "webIp", "webDevice", "op", "statusName", "latency", "detailsName"].map(k => ({ t: t(k) })), []);
  const show = rows => list.setRows(rows.map(r => ({ key: r.id, cells: [dt(r.ts), r.username, r.ip, r.device, tr(r.action_label), r.status, r.ms, r.detail] })));
  let version = 0;
  async function load() {
    const ticket = ++version;
    try { const value = await rd("access_log", filters());
      if (ticket === version) show(value.rows);
    } catch (e) { fail(e); }
  }
  for (const input of [days, kind, users]) input.onchange = load;
  show(logs.rows);
  root.append(card(t("accessLog"), "", [excel], h("div", { class: "bar" }, days, kind, users, search), list.el));
}
