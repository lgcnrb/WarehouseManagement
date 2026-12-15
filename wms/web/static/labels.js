// Copyright (c) 2026 Selim Birincioğlu. MIT License.
"use strict";

Object.assign(L, {
  labelQrValue: "QR içeriği", labelBarcodeValue: "Barkod içeriği",
  labelLotNeeded: "Parti barkodu için stoktaki bir partiyi seçin.",
  labelSelectStep: "Etiket seç", labelPrintStep: "Önizle ve bas",
  labelPreviewAlt: "Etiket önizlemesi", labelFields: "Etikette görünen alanlar", labelPrintCount: "{n} etiket · {pages} sayfa",
  labelLogo: "Firma logosu", labelLogoChoose: "Logo seç…", labelLogoRemove: "Logoyu kaldır",
  labelLogoReady: "Logo şablona eklendi.", labelLogoEmpty: "Logo seçilmedi.",
  labelLogoInvalid: "PNG veya JPEG logo seçin. Dosya en çok 2 MB olabilir.",
  labelLogoRead: "Logo okunamadı. PNG veya JPEG dosyası seçin.",
  labelLogoPosition: "Üstte hizalama", labelLogoWidth: "Logo genişliği (mm)",
  labelLogoFit: "Logo etiket alanına orantılı sığdırılır.",
  labelToggleHelp: "Seçmek veya seçimi kaldırmak için satıra dokunun.",
  labelAllStores: "Tüm depolar", labelCalibration: "Sonraki kalibrasyon",
  labelNarrowSearch: "Daha fazla sonuç var. Aramayı daraltın.",
  labelSelectionCount: "Seçili {selected} · Sonuç {results}", labelSelectResults: "Sonuçları seç",
  labelPrintLimit: "Bir baskıda en çok 10000 etiket seçilebilir"
});

function labelPreviewCodes(response, includeLotHint = false) {
  const read = name => decodeURIComponent(response.headers.get(name) || "");
  const barcode = read("X-Label-Barcode");
  return h("div", {}, h("dl", { class: "label-preview-codes" },
    h("div", {}, h("dt", { text: t("labelQrValue") }), h("dd", { text: read("X-Label-Payload") })),
    barcode ? h("div", {}, h("dt", { text: t("labelBarcodeValue") }), h("dd", { text: barcode })) : null),
    !barcode && includeLotHint ? h("p", { class: "muted small", text: t("labelLotNeeded") }) : null);
}

function labelPreviewImage(blob) {
  const url = URL.createObjectURL(blob);
  return h("img", { src: url, alt: t("labelPreviewAlt"),
    onload: () => URL.revokeObjectURL(url), onerror: () => URL.revokeObjectURL(url) });
}

async function labelDesign(template, reload) {
  const { fields, ranges, printers, qr_modes, qr_max, logo_positions, logo_max_bytes, logo_size } = await rd("label_designer");
  const design = { ...template.design, show: { ...template.design.show } };
  if (template.builtin) design.name += " (kopya)";
  const names = {
    w_mm: "Genişlik (mm)", h_mm: "Yükseklik (mm)", cols: "Sütun", rows: "Satır",
    margin_left_mm: "Sol kenar (mm)", margin_top_mm: "Üst kenar (mm)", gap_x_mm: "Yatay aralık (mm)",
    gap_y_mm: "Dikey aralık (mm)", qr_pct: "QR boyutu (%)", title_pt: "Başlık (punto)",
    text_pt: "Metin (punto)", offset_x_mm: "Sağa kaydır (mm)", offset_y_mm: "Aşağı kaydır (mm)",
    barcode_w_mm: "Barkod genişliği (mm)", barcode_h_mm: "Barkod yüksekliği (mm)"
  };
  const controls = {
    name: inp("text", design.name), company: inp("text", design.company),
    sheet: sel([["A4", "A4"], ["roll", tr("Etiket yazıcısı (rulo, termal)")]], design.sheet),
    dpi: sel([203, 300, 600], design.dpi), rotate: sel([0, 90, 180, 270], design.rotate),
    method: sel([["driver", tr("Windows yazıcı sürücüsü")], ["zpl", "ZPL"]], design.method),
    logo_position: sel(Object.entries(logo_positions).map(([key, caption]) => [key, tr(caption)]), design.logo_position),
    qr_mode: sel(Object.entries(qr_modes).map(([key, caption]) => [key, tr(caption)]), design.qr_mode),
    qr_text: inp("text", design.qr_text, { maxlength: qr_max, placeholder: tr("Özel metin veya bağlantı") }),
    printer: sel([["", tr("Varsayılan yazıcı")], ...new Set([...printers, design.printer].filter(Boolean))], design.printer)
  };
  for (const [key, [min, max]] of Object.entries(ranges))
    controls[key] = inp("number", design[key], { min, max, step: ["cols", "rows"].includes(key) ? 1 : "any", required: true });
  const border = chk(design.border, tr("Çerçeve çiz")), thermal = chk(design.thermal, tr("Termal mod (yalnız siyah, keskin kenar)"));
  const shown = Object.fromEntries(Object.entries(fields).map(([key, label]) => [key, chk(design.show[key], tr(label))]));
  let logo = design.logo_png || "";
  let imageVersion = 0, readingLogo = false;
  const data = () => ({ ...Object.fromEntries(Object.entries(controls).map(([key, el]) =>
    [key, key in ranges || ["dpi", "rotate"].includes(key) ? Number(el.value) : el.value])),
    border: border.input.checked, thermal: thermal.input.checked, content: design.content, logo_png: logo,
    show: Object.fromEntries(Object.entries(shown).map(([key, el]) => [key, el.input.checked])) });
  const preview = h("div", { class: "lprev", role: "status" });
  const codes = h("div");
  let revision = 0;
  async function draw() {
    const id = ++revision;
    try {
      const res = await labelResponse("label_preview", { design: data() });
      const blob = await res.blob();
      if (id !== revision || !preview.isConnected) return;
      preview.replaceChildren(labelPreviewImage(blob));
      codes.replaceChildren(labelPreviewCodes(res));
    } catch (e) {
      if (id === revision) { preview.textContent = e.message; codes.replaceChildren(); }
    }
  }
  const layout = form([["Ad", controls.name], ["Kâğıt", controls.sheet], ["Firma adı", controls.company],
    [tr("Ürün / parti QR içeriği"), controls.qr_mode], [tr("Özel QR içeriği"), controls.qr_text],
    ...Object.keys(ranges).filter(key => key !== "logo_w_mm").map(key => [tr(names[key]), controls[key]]),
    ["Çözünürlük", controls.dpi], ["Döndür", controls.rotate], ["Yöntem", controls.method], ["ZPL yazıcısı", controls.printer]]);
  const logoFile = h("input", { type: "file", accept: ".png,.jpg,.jpeg,image/png,image/jpeg", hidden: true });
  const logoState = h("div", { class: "muted", role: "status" });
  const removeLogo = btn(t("labelLogoRemove"), "x", "ghost", () => {
    imageVersion++;
    readingLogo = false;
    logo = "";
    syncLogo();
    draw();
  });
  function syncLogo() {
    logoState.textContent = t(readingLogo ? "loading" : logo ? "labelLogoReady" : "labelLogoEmpty");
    removeLogo.disabled = !logo && !readingLogo;
    controls.logo_position.disabled = controls.logo_w_mm.disabled = !logo;
  }
  logoFile.addEventListener("change", async () => {
    const file = logoFile.files[0];
    logoFile.value = "";
    if (!file) return;
    if (!/\.(?:png|jpe?g)$/i.test(file.name) || !file.size || file.size > logo_max_bytes) return fail(t("labelLogoInvalid"));
    const id = ++imageVersion;
    readingLogo = true;
    syncLogo();
    const url = URL.createObjectURL(file);
    try {
      const image = new Image();
      image.src = url;
      await image.decode();
      if (id !== imageVersion || !logoFile.isConnected) return;
      const scale = Math.min(1, logo_size[0] / image.naturalWidth, logo_size[1] / image.naturalHeight);
      const canvas = h("canvas", { width: Math.max(1, Math.round(image.naturalWidth * scale)),
        height: Math.max(1, Math.round(image.naturalHeight * scale)) });
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
      logo = canvas.toDataURL("image/png").split(",")[1];
      draw();
    } catch (_) {
      if (id === imageVersion && logoFile.isConnected) fail(t("labelLogoRead"));
    } finally {
      URL.revokeObjectURL(url);
      if (id === imageVersion) { readingLogo = false; syncLogo(); }
    }
  });
  const logoSection = h("details", { open: Boolean(logo), class: "label-fields" },
    h("summary", { text: t("labelLogo") }), h("div", { class: "bar" }, logoFile,
      btn(t("labelLogoChoose"), "upload", "", () => logoFile.click()), removeLogo),
    logoState, form([[t("labelLogoPosition"), controls.logo_position], [t("labelLogoWidth"), controls.logo_w_mm]]),
    h("p", { class: "muted small", text: t("labelLogoFit") }));
  syncLogo();
  const customHelp = h("div", { class: "muted", text: tr("Özel QR metni depo işlemlerinde ürün veya parti olarak tanınmayabilir.") });
  const edit = h("div", { class: "col" }, logoSection, layout,
    h("div", { class: "muted", text: tr("Barkod ölçülerinde 0 otomatik boyut demektir.") }), customHelp,
    border, thermal, Object.values(shown));
  const syncCodes = () => {
    controls.qr_text.disabled = controls.qr_mode.value !== "custom";
    customHelp.hidden = controls.qr_text.disabled;
  };
  controls.qr_mode.addEventListener("change", syncCodes);
  syncCodes();
  edit.addEventListener("input", debounce(draw));
  const actions = [
    { text: "ZPL", icon: "download", cls: "", onclick: async () => {
      if (readingLogo) return false;
      await labelDownload("label_sample_zpl", { design: data() }, "etiket.zpl"); return false;
    } },
    ...(template.builtin ? [] : [{ text: tr("Şablonu sil"), cls: "danger", onclick: async () => {
      if (!await ask(template.name)) return false;
      await act("label_template_delete", { name: template.name }); await reload();
    } }]),
    { text: t("save"), icon: "check", onclick: async () => {
      if (readingLogo) return false;
      const payload = { design: data() };
      const saved = await act("label_template_save", payload);
      if (saved.warnings && !await ask(saved.warnings.join("\n"))) return false;
      if (saved.warnings) await act("label_template_save", { ...payload, confirm: true });
      await reload();
    } }
  ];
  dialog(tr("Etiket şablonu tasarla"), h("div", { class: "row" }, h("div", { class: "w2" }, edit),
    h("div", { class: "w2 col" }, preview, codes)), actions, true);
  draw();
}

async function labelResponse(path, payload) {
  const response = await fetch("/api/" + path, { method: "POST", credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-WMS": "1" }, body: JSON.stringify(payload) });
  if (!response.ok) throw new Error((await response.json().catch(() => ({}))).error || response.statusText);
  return response;
}

async function labelDownload(path, payload, name) {
  const response = await labelResponse(path, payload);
  const url = URL.createObjectURL(await response.blob());
  const a = h("a", { href: url, download: name });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

async function printLabels(payload, preferred = "") {
  const { printers, default_printer } = await rd("label_designer");
  if (!printers.length) return labelsPdf(payload);
  const printer = sel(printers, [preferred, default_printer, ...printers].find(name => printers.includes(name)));
  dialog(t("print"), form([[tr("Yazıcı"), printer]]), [
    { text: t("savePdf"), icon: "download", cls: "", onclick: () => labelsPdf(payload) },
    { text: t("print"), icon: "printer", onclick: async () => {
    const response = await api("labels_print", { ...payload, printer: printer.value });
    toast(response.text, "ok");
  } }]);
}
