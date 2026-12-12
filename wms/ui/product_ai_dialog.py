# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Desktop dialogs for single-product AI/smart lookup and batch catalog enrichment."""
from __future__ import annotations

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QHBoxLayout, QLabel, QPlainTextEdit,
                             QSpinBox, QTableWidgetItem, QVBoxLayout)

from ..i18n import t
from ..services import catalog, picklists, product_ai as pai, product_guide
from .base import Cell, make_table, set_rows
from .widgets import Card, button, dialog_header, divider, flow_host, label, no_wheel


class ProductQuestionDialog(QDialog):
    """Explain a catalog field and make a read-only research question."""

    def __init__(self, product, categories, parent=None):
        super().__init__(parent)
        self.product, self.categories = product, categories
        self.setWindowTitle("Malzemeyi ve özellikleri sor")
        screen = self.screen().availableGeometry()
        self.resize(min(760, screen.width() - 40), min(680, screen.height() - 60))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.addWidget(dialog_header("Malzemeyi ve özellikleri sor", product.get("name") or product.get("code") or "", "search"))
        self.topic = QComboBox()
        self.topic.setAccessibleName(t("Özellik veya konu"))
        for row in product_guide.topics(categories, product.get("category_id")):
            title = t(row["label"])
            self.topic.addItem(f"{title} ({row['unit']})" if row["unit"] else title, row["key"])
        layout.addWidget(self.topic)
        self.identity = label(muted=True, wrap=True)
        layout.addWidget(self.identity)
        self.guide = QPlainTextEdit()
        self.guide.setReadOnly(True)
        self.guide.setAccessibleName(t("Teknik özellik rehberi"))
        layout.addWidget(self.guide, 2)

        self.question = QPlainTextEdit()
        self.question.setMaximumHeight(74)
        self.question.setPlaceholderText("Örn. Gövde malzemesini nasıl doğrularım? Bu değer çalışma sıcaklığına göre değişir mi?")
        layout.addWidget(self.question)
        actions = flow_host(8)
        copy = button("Soruyu kopyala", "copy")
        copy.clicked.connect(self._copy)
        browser = button("Google AI Arama’yı aç", "search")
        browser.clicked.connect(lambda: self._browser(pai.GOOGLE_AI_SEARCH_URL))
        chatgpt = button("ChatGPT’yi aç", "search")
        chatgpt.clicked.connect(lambda: self._browser(pai.CHATGPT_SEARCH_URL))
        actions.layout().addWidget(copy)
        actions.layout().addWidget(browser)
        actions.layout().addWidget(chatgpt)
        layout.addWidget(actions)
        self.status = label(muted=True, wrap=True)
        layout.addWidget(self.status)
        close = button("Kapat")
        close.clicked.connect(self.reject)
        layout.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
        self.topic.currentIndexChanged.connect(self._update)
        self._update()

    def _update(self):
        result = product_guide.explain(self.product, self.categories, self.topic.currentData())
        self.identity.setText(t(
            "Marka ve üretici kodu girilmiş. Üretici belgesinde son ekleri de karşılaştırın." if result["has_identity"] else
            "Kesin ürün bilgisi için etiketten marka ve son ekleriyle birlikte üretici kodunu okuyun."
        ))
        saved = result["saved"]
        lines = [(t("Karttaki değer"), str(saved))] if saved not in (None, "") else []
        lines += [(t("Ne anlama gelir?"), t(result["meaning"])), (t("Neye göre değişir?"), t(result["depends"])),
                  (t("Nereden doğrulanır?"), t(result["verify"])), (t("Uygun değer nasıl seçilir?"), t(result["selection"]))]
        self.guide.setPlainText("\n\n".join(f"{title}\n{body}" for title, body in lines))
        self.status.clear()

    def _prompt(self):
        return product_guide.question_prompt(self.product, self.categories, self.topic.currentData(), self.question.toPlainText())

    def _copy(self):
        QApplication.clipboard().setText(self._prompt())
        self.status.setText("Hazır soru panoya kopyalandı.")

    def _browser(self, url):
        self._copy()
        QDesktopServices.openUrl(QUrl(url))

class ProductAISuggestDialog(QDialog):
    """Prepare a browser research query and review the pasted response."""

    def __init__(self, ctx, product_input: dict, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.product_input = dict(product_input)
        self.suggestion: dict | None = None
        self.accepted_changes: dict = {}
        self.add_category_fields: bool = False

        with ctx.scope() as s:
            self.categories = catalog.list_categories(s)

        self.setWindowTitle(t("Ürün araştır"))
        area = (parent.screen() if parent else self.screen()).availableGeometry()
        self.resize(min(840, area.width() - 40), min(680, area.height() - 60))

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(10)
        lay.addWidget(dialog_header(
            "Ürün araştır",
            " · ".join(str(self.product_input[k]) for k in ("name", "brand", "code") if self.product_input.get(k)),
            "search",
        ))

        layout_help = label("Hazır sorguyu Google AI Arama veya ChatGPT’de çalıştırın. Yanıtı yapıştırıp aktarılacak alanları seçin.",
                            muted=True, wrap=True)
        lay.addWidget(layout_help)
        self.prompt = QPlainTextEdit()
        self.prompt.setReadOnly(True)
        self.prompt.setMaximumHeight(100)
        self.prompt.setPlainText(pai.build_ai_prompt(self.product_input, self.categories))
        self.prompt.setAccessibleName(t("Hazır araştırma sorgusu"))
        lay.addWidget(self.prompt)
        self.paste_box = QPlainTextEdit()
        self.paste_box.setMaximumHeight(85)
        self.paste_box.setPlaceholderText(t("Araştırma yanıtını buraya yapıştırın."))
        lay.addWidget(self.paste_box)
        actions = flow_host(8)
        for caption, symbol, method in (
            ("Google AI Arama’yı aç", "search", lambda: self._ask_in_browser(pai.GOOGLE_AI_SEARCH_URL)),
            ("ChatGPT’yi aç", "search", lambda: self._ask_in_browser(pai.CHATGPT_SEARCH_URL)),
            ("Sorguyu kopyala", "copy", self._copy_prompt),
            ("Yanıtı ayrıştır", "check", self._parse_pasted),
        ):
            control = button(caption, symbol)
            control.clicked.connect(method)
            actions.layout().addWidget(control)
        lay.addWidget(actions)
        self.status_lbl = label("", muted=True, wrap=True)
        self.status_lbl.setTextFormat(Qt.TextFormat.PlainText)
        lay.addWidget(self.status_lbl)

        # Preview table with per-field checkboxes
        prev_card = Card("Önerilen bilgiler (uygulanacakları seçin)", icon_name="check")
        prev_card.layout().setContentsMargins(14, 10, 14, 10)
        self.table = make_table(["", "Alan", "Mevcut", "Önerilen"], stretch=3, widths={0: 38, 1: 170}, keep=[0, 1])
        self.table.setSortingEnabled(False)
        prev_card.body.addWidget(self.table, 1)

        self.chk_add_fields = QCheckBox("Önerilen yeni teknik özellikleri kategori tanımına da ekle")
        self.chk_add_fields.setVisible(False)
        prev_card.body.addWidget(self.chk_add_fields)

        self.sources_lbl = QLabel()
        self.sources_lbl.setWordWrap(True)
        self.sources_lbl.setOpenExternalLinks(True)
        self.sources_lbl.setVisible(False)
        prev_card.body.addWidget(self.sources_lbl)
        lay.addWidget(prev_card, 1)

        lay.addWidget(divider())
        foot = QHBoxLayout()
        ask = button("Malzemeyi ve özellikleri sor", "search")
        ask.clicked.connect(lambda: ProductQuestionDialog(
            self.product_input, self.categories, self).exec())
        foot.addWidget(ask)
        foot.addStretch(1)
        cancel = button("Vazgeç")
        cancel.clicked.connect(self.reject)
        self.apply_btn = button("Seçilenleri forma uygula", "check", variant="primary")
        self.apply_btn.setEnabled(False)
        self.apply_btn.clicked.connect(self._apply)
        self.table.itemChanged.connect(self._sync_selection)
        foot.addWidget(cancel)
        foot.addWidget(self.apply_btn)
        lay.addLayout(foot)

        self._items: list[tuple[str, str, object]] = []

    def _copy_prompt(self):
        prompt = pai.build_ai_prompt(self.product_input, self.categories)
        QApplication.clipboard().setText(prompt)
        self.status_lbl.setText("Hazır soru panoya kopyalandı.")

    def _ask_in_browser(self, url):
        self._copy_prompt()
        QDesktopServices.openUrl(QUrl(url))

    def _parse_pasted(self):
        self._items = []
        self.suggestion = None
        set_rows(self.table, [])
        self.chk_add_fields.hide()
        self.sources_lbl.hide()
        self.apply_btn.setEnabled(False)
        try:
            res = pai.parse_ai_response(self.paste_box.toPlainText(), self.product_input, self.categories)
        except pai.ProductAIError as e:
            self.status_lbl.setText(f"⚠ {e}")
            return
        self._show_result(res)

    def _show_result(self, res: dict):
        self.suggestion = res
        self.status_lbl.setText(f"{t('Yapıştırılan metin')} · {res.get('notes', '')}")
        cur = self.product_input
        cur_specs = dict(cur.get("specs") or {})
        cur_cat = next((c["name"] for c in self.categories if c["id"] == cur.get("category_id")), "")

        entries: list[tuple[str, str, str, str, object, bool]] = []
        if res.get("name") and res["name"] != cur.get("name", ""):
            entries.append(("meta", "name", "Ürün adı", cur.get("name") or "—", res["name"], not cur.get("name")))
        if res.get("brand") and res["brand"] != cur.get("brand", ""):
            entries.append(("meta", "brand", "Marka", cur.get("brand") or "—", res["brand"], not cur.get("brand")))
        if res.get("code") and res["code"] != cur.get("code", ""):
            entries.append(("meta", "code", "Model / üretici kodu", cur.get("code") or "—", res["code"], not cur.get("code")))
        if res.get("category_id") and res["category_id"] != cur.get("category_id"):
            entries.append(("category", "category_id", "Kategori", cur_cat or "—",
                            (res["category_id"], res.get("category_name", "")), not cur.get("category_id")))
        if res.get("description") and res["description"] != cur.get("description", ""):
            entries.append(("meta", "description", "Açıklama", cur.get("description") or "—",
                            res["description"], not cur.get("description")))
        fields = next((c["fields"] for c in self.categories if c["id"] == res.get("category_id")), [])
        field_titles = {f["key"]: f["label"] + (f" ({f['unit']})" if f.get("unit") else "") for f in fields}
        for k, v in (res.get("specs") or {}).items():
            old = str(cur_specs.get(k, ""))
            if v and v != old:
                entries.append(("spec", k, field_titles.get(k, k), old or "—", v, not old))
        for nf in res.get("new_category_fields") or []:
            unit_s = f" ({nf['unit']})" if nf.get("unit") else ""
            entries.append(("new_field", nf["label"], f"+ Yeni kategori özelliği: {nf['label']}{unit_s}",
                            "—", nf, False))

        self._items = [(kind, key, val) for kind, key, _, _, val, _ in entries]
        rows = []
        for kind, _, lbl, old_s, val, _ in entries:
            disp = val[1] if kind == "category" else val.get("value", "") if kind == "new_field" else str(val)
            rows.append(["", Cell(lbl, bold=True), Cell(old_s, "muted"), Cell(disp, "primary")])
        set_rows(self.table, rows)
        for i in range(len(entries)):
            it = QTableWidgetItem()
            it.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            it.setCheckState(Qt.CheckState.Unchecked)
            self.table.setItem(i, 0, it)
        self.table.empty_text = "Yanıtta aktarılabilecek yeni bilgi bulunamadı."
        has_new = any(e[0] == "new_field" for e in entries)
        self.chk_add_fields.setVisible(has_new)
        self.chk_add_fields.setChecked(False)
        self._sync_selection()

        sources = res.get("sources") or []
        if sources:
            from html import escape
            links = " · ".join(f"<a href='{escape(s['url'])}'>{escape(s['title'])}</a>" for s in sources)
            self.sources_lbl.setText(f"<b>{t('Yanıttaki kaynaklar')}</b> {links}")
            self.sources_lbl.setVisible(True)
        else:
            self.sources_lbl.setVisible(False)

    def _sync_selection(self):
        self.apply_btn.setEnabled(any(
            self.table.item(i, 0) and self.table.item(i, 0).checkState() == Qt.CheckState.Checked
            for i in range(self.table.rowCount())))

    def _apply(self):
        changes: dict = {"specs": {}, "new_category_fields": []}
        for i, (kind, key, val) in enumerate(self._items):
            it = self.table.item(i, 0)
            if not it or it.checkState() != Qt.CheckState.Checked:
                continue
            if kind == "meta":
                changes[key] = val
            elif kind == "category":
                changes["category_id"] = val[0]
                changes["category_name"] = val[1]
            elif kind == "spec":
                changes["specs"][key] = val
            elif kind == "new_field":
                changes["new_category_fields"].append(val)
        current_category = self.product_input.get("category_id")
        if (changes["specs"] or changes["new_category_fields"]) and not changes.get("category_id") and (
            not current_category or self.suggestion.get("category_id") != current_category
        ):
            self.status_lbl.setText(t("Teknik özellikleri aktarmak için bir kategori seçin."))
            return
        if changes["new_category_fields"] and not self.chk_add_fields.isChecked():
            self.status_lbl.setText("Yeni özellikleri kaydetmek için kategoriye eklemeyi onaylayın.")
            return
        if self.suggestion:
            changes["field_schema"] = self.suggestion.get("field_schema", {})
        self.accepted_changes = changes
        self.add_category_fields = self.chk_add_fields.isChecked() and bool(changes["new_category_fields"])
        self.accept()

class BatchEnrichDialog(QDialog):
    """Queue products for individual searches. Only reviewed suggestions can be written."""

    def __init__(self, ctx, selected_ids=None, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.selected_ids = selected_ids
        self.products = []
        self.reviewed = {}
        self.applied_count = 0
        self.setWindowTitle(t("Ürünleri araştır"))
        self.resize(900, 650)
        layout = QVBoxLayout(self)
        layout.addWidget(dialog_header(self.windowTitle(),
                                       "Bir ürün seçin, araştırın ve gelen yanıttan aktarılacak alanları onaylayın.", "search"))
        controls = flow_host(8)
        self.scope = QComboBox()
        for title, key in (("Teknik özelliği eksik ürünler", "missing_specs"), ("Herhangi bir eksiği olanlar", "any_missing"),
                           ("Markası eksik ürünler", "missing_brand"), ("Tüm aktif ürünler", "all")):
            self.scope.addItem(title, key)
        self.limit = QSpinBox()
        self.limit.setRange(1, 300)
        self.limit.setValue(30)
        self.limit.setSuffix(" ürün")
        no_wheel(self.scope, self.limit)
        prepare = button("Ürünleri listele", "sliders")
        prepare.clicked.connect(self._load_products)
        self.research = button("Seçili ürünü araştır", "search")
        self.research.clicked.connect(self._research)
        self.research.setEnabled(False)
        for control in (self.scope, self.limit, prepare, self.research):
            controls.layout().addWidget(control)
        layout.addWidget(controls)
        self.table = make_table(["Stok kodu", "Ürün", "Durum"], stretch=1)
        self.table.setSortingEnabled(False)
        self.table.itemSelectionChanged.connect(self._sync_selection)
        self.table.doubleClicked.connect(self._research)
        layout.addWidget(self.table, 1)
        self.status = label(muted=True, wrap=True)
        layout.addWidget(self.status)
        foot = QHBoxLayout()
        self.unreview = button("Ürün onayını kaldır", "x")
        self.unreview.setEnabled(False)
        self.unreview.clicked.connect(self._unreview)
        foot.addWidget(self.unreview)
        foot.addStretch(1)
        close = button("Kapat")
        close.clicked.connect(self.reject)
        self.apply = button("Onaylananları kaydet", "check", variant="primary")
        self.apply.setEnabled(False)
        self.apply.clicked.connect(self._save)
        foot.addWidget(close)
        foot.addWidget(self.apply)
        layout.addLayout(foot)

    def _load_products(self):
        with self.ctx.scope() as s:
            self.products = pai.candidates_for_enrichment(s, self.scope.currentData(), self.limit.value(), self.selected_ids)
        self._draw()

    def _draw(self):
        set_rows(self.table, [[p["sku"], p["name"], "Onaylandı" if p["id"] in self.reviewed else "Araştırma bekliyor"]
                              for p in self.products])
        self.apply.setEnabled(bool(self.reviewed))
        self._sync_selection()
        self.status.setText(f"{t('Onaylanan ürünler')} · {len(self.reviewed)}")

    def _sync_selection(self):
        row = self.table.currentRow()
        active = 0 <= row < len(self.products)
        self.research.setEnabled(active)
        self.unreview.setEnabled(active and self.products[row]["id"] in self.reviewed)

    def _unreview(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.products):
            self.reviewed.pop(self.products[row]["id"], None)
            self._draw()
            self.table.selectRow(row)

    def _research(self):
        row = self.table.currentRow()
        if not 0 <= row < len(self.products):
            return
        product = self.products[row]
        current = {**product, "code": product["model"]}
        dialog = ProductAISuggestDialog(self.ctx, current, self)
        if dialog.exec():
            changes = pai.diff_suggestion(current, dialog.accepted_changes)
            if changes:
                self.reviewed[product["id"]] = (changes, dialog.add_category_fields)
                self._draw()
                self.table.selectRow(row)
            else:
                self.status.setText("Uygulanacak değişiklik bulunamadı.")

    def _save(self):
        applied = 0
        try:
            with self.ctx.scope() as s:
                for pid, (changes, add_fields) in self.reviewed.items():
                    result = pai.apply_enrichment(s, pid, changes, add_fields, self.ctx.username)
                    applied += int(result["changed"])
        except (pai.ProductAIError, catalog.CatalogError, picklists.PickListError) as error:
            self.status.setText(str(error))
            return
        self.applied_count = applied
        self.ctx.data_changed.emit()
        self.accept()
