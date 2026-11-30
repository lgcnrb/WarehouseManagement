// Copyright (c) 2026 Selim Birincioğlu. MIT License.
"use strict";

async function labelDesign(template, reload) {
  const { fields, ranges, printers } = await rd("label_designer");
  const design = { ...template.design, show: { ...template.design.show } };
  if (template.builtin) design.name += " (kopya)";
  const names = {
    w_mm: "Genişlik (mm)", h_mm: "Yükseklik (mm)", cols: "Sütun", rows: "Satır",
    margin_left_mm: "Sol kenar (mm)", margin_top_mm: "Üst kenar (mm)", gap_x_mm: "Yatay aralık (mm)",
    gap_y_mm: "Dikey aralık (mm)", qr_pct: "QR boyutu (%)", title_pt: "Başlık (punto)",
    text_pt: "Metin (punto)", offset_x_mm: "Sağa kaydır (mm)", offset_y_mm: "Aşağı kaydır (mm)"
  };
  const controls = {
    name: inp("text", design.name), company: inp("text", design.company),
    sheet: sel([["A4", "A4"], ["roll", tr("Etiket yazıcısı (rulo, termal)")]], design.sheet),
    dpi: sel([203, 300, 600], design.dpi), rotate: sel([0, 90, 180, 270], design.rotate),
    method: sel([["driver", tr("Windows sürücüsü (tüm yazıcılar)")], ["zpl", "ZPL"]], design.method),
    printer: sel([["", tr("Varsayılan yazıcı")], ...new Set([...printers, design.printer].filter(Boolean))], design.printer)
  };
  for (const [key, [min, max]] of Object.entries(ranges))
    controls[key] = inp("number", design[key], { min, max, step: ["cols", "rows"].includes(key) ? 1 : "any", required: true });
  const border = chk(design.border, tr("Çerçeve çiz")), thermal = chk(design.thermal, tr("Termal mod (yalnız siyah, keskin kenar)"));
  const shown = Object.fromEntries(Object.entries(fields).map(([key, label]) => [key, chk(design.show[key], tr(label))]));
  const data = () => ({ ...Object.fromEntries(Object.entries(controls).map(([key, el]) =>
    [key, key in ranges || ["dpi", "rotate"].includes(key) ? Number(el.value) : el.value])),
    border: border.input.checked, thermal: thermal.input.checked,
    show: Object.fromEntries(Object.entries(shown).map(([key, el]) => [key, el.input.checked])) });
  const preview = h("div", { class: "lprev", role: "status" });
  let revision = 0;
  async function draw() {
    const id = ++revision;
    try {
      const res = await labelResponse("label_preview", { design: data() });
      const blob = await res.blob();
      if (id !== revision || !preview.isConnected) return;
      const url = URL.createObjectURL(blob);
      const img = h("img", { src: url, alt: tr("Önizleme"), onload: () => URL.revokeObjectURL(url), onerror: () => URL.revokeObjectURL(url) });
      preview.replaceChildren(img);
    } catch (e) { if (id === revision) preview.textContent = e.message; }
  }
  const layout = form([["Ad", controls.name], ["Kâğıt", controls.sheet], ["Firma adı", controls.company],
    ...Object.keys(ranges).map(key => [tr(names[key]), controls[key]]),
    ["Çözünürlük", controls.dpi], ["Döndür", controls.rotate], ["Yöntem", controls.method], ["ZPL yazıcısı", controls.printer]]);
  const edit = h("div", { class: "col" }, layout, border, thermal, Object.values(shown));
  edit.addEventListener("input", debounce(draw));
  const actions = [
    { text: "ZPL", icon: "download", cls: "", onclick: async () => {
      await labelDownload("label_sample_zpl", { design: data() }, "etiket.zpl"); return false;
    } },
    ...(template.builtin ? [] : [{ text: tr("Şablonu sil"), cls: "danger", onclick: async () => {
      if (!await ask(template.name)) return false;
      await act("label_template_delete", { name: template.name }); await reload();
    } }]),
    { text: t("save"), icon: "check", onclick: async () => {
      const payload = { design: data() };
      const saved = await act("label_template_save", payload);
      if (saved.warnings && !await ask(saved.warnings.join("\n"))) return false;
      if (saved.warnings) await act("label_template_save", { ...payload, confirm: true });
      await reload();
    } }
  ];
  dialog(tr("Etiket şablonu tasarla"), h("div", { class: "row" }, h("div", { class: "w2" }, edit),
    h("div", { class: "w2 col" }, preview)), actions, true);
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

async function printLabels(payload) {
  const { printers, default_printer } = await rd("label_designer");
  if (!printers.length) return fail(tr("Kullanılabilir yazıcı bulunamadı"));
  const printer = sel(printers, printers.includes(default_printer) ? default_printer : printers[0]);
  dialog(t("print"), form([[tr("Yazıcı"), printer]]), [{ text: t("print"), icon: "printer", onclick: async () => {
    const response = await api("labels_print", { ...payload, printer: printer.value });
    toast(response.text, "ok");
  } }]);
}
