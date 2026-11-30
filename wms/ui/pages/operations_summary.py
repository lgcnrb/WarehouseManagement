# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Operations page — live summary (what will happen before saving), warnings and the product info card.

Added to the OperationsPage class as a mixin; fields and other methods are in the main class (operations.py)."""
from html import escape


from ..theme import T

from ... import units
from ...services import catalog, stock
from ...units import fmt
from ... import log as applog

_log = applog.get("işlemler")
from .operations_defs import OPS, AREA_OPS, TRANSIT_SOURCE


class _OpsSummary:
    def _have(self, addr: str, batch: str | None) -> float:
        lots = self._lots.get(addr, [])
        return units.norm(sum(q for b, q in lots if batch is None or b == batch))

    def _summary(self) -> tuple[str, str]:
        """Summary + warnings: situations needing attention are appended to an 'ok' sentence → 'warn' (saved with confirmation)."""
        text, tone = self._summary_base()
        if tone != "ok":
            return text, tone
        pid = self._product_id()
        p = next((x for x in self.products if x["id"] == pid), None)
        w = self._warnings(p, self._qty(), self._from_addr(), self.f_to.currentText().strip().upper(),
                           self._batch_value()) if p else []
        self._current_warnings = w
        if not w:
            return text, "ok"
        return text + "<br>" + "".join(f"<br>⚠ {escape(x)}" for x in w), "warn"

    def _summary_base(self) -> tuple[str, str]:
        """(sentence, tone): tone 'ok' → can be saved, 'need' → information missing, 'bad' → not possible (not enough stock etc.)."""
        op = self.op
        pid = self._product_id()
        if not pid:
            return "Ürünü seçin: QR etiketini okutun veya listeden seçin.", "need"
        p = next((x for x in self.products if x["id"] == pid), None)
        if p is None:
            return "Ürün listede yok.", "bad"
        frm, to = self._from_addr(), self.f_to.currentText().strip().upper()
        batch = self._batch_value()
        qty, unit = self._qty(), p["unit"]
        what = f"<b>{fmt(qty)} {escape(unit)}</b> {escape(p['sku'])} · {escape(p['name'])}"
        btxt = f" (parti {escape(stock.batch_label(batch))})" if batch else ""
        wh_name = self.f_wh.currentText()
        need_from = OPS[op][2] is not None
        if need_from and not frm:
            return "Nereden alınacağını seçin" + (": bu ürün için stoklu adres yok." if not self.f_from.count() else "."), \
                "bad" if not self.f_from.count() else "need"
        if op == "putaway" and not batch:                  # putaway is never done without a lot code
            loose = units.norm(sum(q for b, q in self._lots.get(frm, []) if not b))
            return ("Önce paketin <b>parti etiketini okutun</b> veya yandaki listeden partiyi seçin. Parti kodu "
                    "olmadan adresleme yapılmaz."
                    + (f"<br>Bu üründe girişte <b>{fmt(loose)} {escape(unit)} partisiz</b> stok var: "
                       "<b>Parti kodu ver</b> ile paketin kodunu verip etiketini basın." if loose else "")), "need"
        if OPS[op][3] is not None and not to:
            return "Nereye konacağını seçin.", "need"
        if op in ("transfer", "putaway") and frm and to == frm.upper():
            return (f"{escape(p['sku'])}{btxt} zaten <b>{escape(to)}</b> adresinde; aynı adrese ikinci kez "
                    "adreslenemez. Başka bir hedef adres seçin."), "bad"
        if op in ("transfer", "putaway", "return_use") and to:
            l = next((x for x in self.locs if x["full"] == to), None)
            defs = self._targets.get(to.split(":")[0])
            if (l is not None and not self._shelf_ok(l)) or (l is None and defs):
                return (f"<b>{escape(to)}</b> {escape(p['sku'])} ürününe tanımlı adres değil. Tanımlı: "
                        f"<b>{escape(', '.join(defs or []))}</b>. (Değiştirmek için Ürünler → ürün kartı → "
                        "Tanımlı adresler.)"), "bad"
        if self._need_machine() and not self.f_ref.text().strip():
            return ("Hangi <b>makine / hat</b> için kullanılacağını seçin — kullanım raporları bu bilgiyle "
                    "hazırlanır."), "need"
        if self._need_machine() and not self._machine_ok():
            return (f"'{escape(self.f_ref.text().strip())}' makine listesinde yok. Listeden seçin"
                    + (" veya yanındaki + ile ekleyin." if self.ctx.can("catalog") else
                       " (yeni makineyi depo sorumlusu ekler).")), "bad"
        newa = self._new_address(to) if op in ("putaway", "transfer", "return_use") else None
        if op == "putaway" and newa is None and to and not to.startswith(frm.split(":")[0] + ":"):
            return f"Adresleme aynı depodaki bir rafa yapılır ({escape(frm.split(':')[0])}:…).", "bad"
        if newa == "invalid":
            return (f"'{escape(to)}' geçerli bir adres değil. Listeden seçin veya DEPO:RAF biçiminde yazın "
                    f"(ör. {escape(self.f_wh.currentData() or 'ANA')}:A1-1)."), "bad"
        if newa == "new" and not self.ctx.can("catalog"):
            return f"{escape(to)} adresi tanımlı değil; yeni adresi yönetici / depo sorumlusu açabilir.", "bad"
        src = TRANSIT_SOURCE.get(op) or (frm if need_from else None)
        if src:
            have = self._have(src, batch)
            if op in AREA_OPS or (op == "issue" and self._from_area()):
                if not have:
                    return f"{escape(frm)} alanında bu üründen{btxt} stok yok.", "bad"
                if qty > have:
                    return f"Alanda yalnızca <b>{fmt(have)} {escape(unit)}</b> var; daha fazlası girilemez.", "bad"
                rest = f" Alanda <b>{fmt(units.norm(have - qty))} {escape(unit)}</b> kalır." if qty < have else ""
                if op != "area_close":
                    return (f"{escape(frm)} alanından <b>{fmt(qty)} {escape(unit)}</b> {escape(p['sku'])}{btxt} "
                            f"<b>tüketildi</b> sayılır, stoktan düşer.{rest}"), "ok"
                return (f"{escape(frm)} alanından <b>{fmt(qty)} {escape(unit)}</b> {escape(p['sku'])}{btxt} "
                        f"{escape(wh_name)} giriş alanına iade edilir.{rest}"), "ok"
            if qty > have:
                alt = [a for a in self._alts if a["available"] > 0]
                return (f"{escape(src)} adresinde yalnızca <b>{fmt(have)} {escape(unit)}</b> var{btxt}; {fmt(qty)} istendi."
                        + ("<br>Stoklu muadil: " + ", ".join(f"<b>{escape(a['sku'])}</b> ({fmt(a['available'])})"
                                                             for a in alt) if alt else "")), "bad"
            left = f" Kalan: {fmt(units.norm(have - qty))} {escape(unit)}."
        else:
            left = ""
        split = self._split_sentence(src, batch, qty, unit) if op in ("transfer", "area_out") and src else ""
        if op == "return_use" and self._returnable is not None and qty > self._returnable:
            return (f"Bu üründen çıkış yapılmış ve henüz dönmemiş miktar <b>{fmt(self._returnable)} {escape(unit)}</b>; "
                    f"daha fazlası geri dönemez ({fmt(qty)} girildi)."), "bad"
        if op == "transfer" and frm.split(":")[0] != to.split(":")[0]:
            kind = "depolar arası transfer (" + ("ana → küçük" if frm.startswith("ANA") else "küçük → ana") + ")"
        else:
            kind = "adres değişimi"
        sentences = {
            "receive": (f"<b>{self.f_packs.value()} paket × {fmt(qty)} {escape(unit)}</b> = "
                        f"<b>{fmt(units.norm(qty * self.f_packs.value()))} {escape(unit)}</b> {escape(p['sku'])} · "
                        f"{escape(p['name'])} → <b>{escape(self.f_wh.currentData() or 'ANA')}:GIRIS</b> (giriş alanı) "
                        f"girecek · her paket ayrı parti kodu alır: <b>{self.f_packs.value()} etiket</b> basıp "
                        "paketlere yapıştırın.")
                       if self.f_packs.value() > 1 else
                       f"{what} → <b>{escape(self.f_wh.currentData() or 'ANA')}:GIRIS</b> (giriş alanı) girecek · "
                       "bu paket için <b>parti kodu şimdi verilir</b>; etiketini basıp pakete yapıştırın."
                       + (f" Üretici SKT: <b>{self._expiry():%d.%m.%Y}</b> (partiye geçer)." if self._expiry() else "")
                       + self._shelf_sentence(),
            "putaway": f"{escape(frm)} → <b>{escape(to)}</b>: {what}{btxt} — paketin tamamı rafa yerleştirilecek; "
                       "giriş alanından düşer.",
            "transfer": f"{escape(frm)} → <b>{escape(to)}</b>: {what}{btxt} taşınacak · {kind}, tek adımda.{left}{split}"
                        + self._first_shelf_sentence(to),
            "issue": f"{escape(frm)} adresinden {what}{btxt} <b>depodan çıkacak</b> (tüketim).{left}",
            "area_out": f"{escape(frm)} adresinden {what}{btxt} → <b>{escape(to)}</b> alanına verilecek; kullanılabilir "
                        f"stoktan düşer.{left}{split}",
            "return_use": f"Kullanılmadan dönen {what} → <b>{escape(to)}</b> adresine girecek (yeni parti kodu).",
        }
        return sentences[op], "ok"

    def _first_shelf_sentence(self, to: str) -> str:
        """Transfer into a warehouse where the product has no assigned shelf yet: this one becomes it."""
        wh = (to or "").split(":")[0]
        if not to or self._targets.get(wh, []) is not None:
            return ""
        name = "küçük depo" if wh == "KUCUK" else "ana depo"
        tag = " (önerilen boş raf)" if getattr(self, "_suggest", {}).get(wh) == to else ""
        return f" <b>{escape(to)}</b>{tag} bu ürünün {name} tanımlı adresi olur; sonraki transferler yalnız buraya."

    def _shelf_sentence(self) -> str:
        """Goods receipt: which shelf the package goes to with Putaway (assigned, or the one chosen now)."""
        shelf = self.f_shelf.currentText().strip().upper() if hasattr(self, "f_shelf") else ""
        if not shelf:
            return " <b>Ürünün rafı yok</b>: Raf listesinden boş bir raf seçin (zorunlu)."
        if not self.f_shelf.isEnabled():
            return f" Raf: <b>{escape(shelf)}</b> (tanımlı)."
        return f" Raf: <b>{escape(shelf)}</b> — kaydedince ürünün tanımlı rafı olur."

    def _update_summary(self, *_):
        text, tone = self._summary()
        # blue: information missing · green: ready · yellow: can be saved but needs attention · red: not possible
        fg, bg = T.tone({"ok": "success", "need": "primary", "warn": "warning", "bad": "danger"}[tone])
        icon = {"ok": "✓", "need": "•", "warn": "⚠", "bad": "✕"}[tone]
        self.summary.setText(f"<span style='font-weight:700'>{icon}</span>&nbsp; {text}")
        self.summary.setStyleSheet(f"background:{bg}; color:{T.c['text']}; border:1px solid {fg}; border-radius:9px; "
                                   f"padding:10px 12px;")
        self.go.setEnabled(self.allowed and tone in ("ok", "warn"))
        self.go.setText("Uyarılara rağmen kaydet" if tone == "warn" else "İşlemi kaydet")

    def _warnings(self, p: dict, qty: float, frm: str, to: str, batch) -> list[str]:
        """The same warnings as the web UI (services/op_warnings.py)."""
        from ...services import op_warnings
        op = self.op
        new_addr = op in ("putaway", "transfer", "return_use") and self._new_address(to) == "new"
        with self.ctx.scope() as s:
            return op_warnings.warnings(s, op, p["id"], qty, frm, to, batch,
                                        self._expiry() if op == "receive" else None, new_addr, p["unit"])

    def _shelf_others(self, addr: str, pid: int) -> list[str]:
        key = (addr, pid)
        if key not in self._shelf_cache:
            with self.ctx.scope() as s:
                self._shelf_cache[key] = stock.other_products_at(s, addr, pid)
        return self._shelf_cache[key]

    def _fill_info(self, pid: int, tot: dict, last):
        """Product info card: identity, overall status, location × lot (oldest first), rules, last movement."""
        p = next((x for x in self.products if x["id"] == pid), None)
        if p is None:
            return
        u = escape(p["unit"])
        muted = T.c["muted"]
        photo = getattr(self, "_photo", None)
        lines = ([f"<img src='{photo.as_uri()}' width='160' style='float:right'><br>"] if photo else []) + [
                 f"<div style='font-size:18px; font-weight:800'>{escape(p['sku'])}</div>",
                 f"<div style='font-weight:600'>{escape(p['name'])}</div>",
                 f"<div style='color:{muted}'>{escape(p['brand'])} {escape(catalog.real_model(p['code'], p['sku']))} · {escape(p['category'] or 'Kategorisiz')}"
                 f" · birim: {u}</div>"]
        spec = catalog.specs_summary(p, getattr(self, "_cat_fields", {}))
        if spec:
            lines.append(f"<div style='margin-top:6px'><b>Teknik:</b> {escape(spec)}</div>")
        if p.get("description"):
            lines.append(f"<div style='color:{muted}'>{escape(p['description'])}</div>")
        lines += ["<br>",
                 f"<b>Kullanılabilir:</b> {fmt(tot.get('available', 0))} {u} &nbsp; "
                 f"<span style='color:{muted}'>alanda {fmt(tot.get('area', 0))}"
                 f" · karantina {fmt(tot.get('quarantine', 0))}</span><br>"]
        kinds = {l["full"]: l["kind"] for l in self.locs}
        rows = [(addr, b, q) for addr, lots in self._lots.items() for b, q in lots if kinds.get(addr) != "TRANSIT"]
        if rows:
            lines.append("<b>Adres · parti</b> <span style='color:%s'>(en eski önce)</span>" % muted)
            lines.append("<table cellspacing='0' cellpadding='2'>" + "".join(
                f"<tr><td>{escape(a)}</td><td>&nbsp;{escape(stock.batch_label(b))}</td>"
                f"<td align='right'>&nbsp;<b>{fmt(q)}</b> {u}</td></tr>" for a, b, q in rows[:8]) + "</table>"
                + (f"<span style='color:{muted}'>… +{len(rows) - 8} satır</span>" if len(rows) > 8 else ""))
        else:
            lines.append(f"<span style='color:{muted}'>Depoda stoğu yok.</span>")
        alts = getattr(self, "_alts", [])
        if alts:
            out = tot.get("available", 0) <= 0
            lines.append("<br><b style='color:%s'>%s</b> " % (T.c["danger"] if out else T.c["text"],
                                                              "Stokta yok — muadil:" if out else "Muadil:")
                         + ", ".join(f"{escape(a['sku'])} ({fmt(a['available'])} {escape(a['unit'])})" for a in alts))
        mach = getattr(self, "_pmachines", [])
        if mach:
            lines.append(f"<br><b>Kullanıldığı makineler:</b> {escape(', '.join(mach[:6]))}"
                         + (f" +{len(mach) - 6}" if len(mach) > 6 else ""))
        defs = [a for v in getattr(self, "_targets", {}).values() if v for a in v]
        lines.append(f"<br><b>Tanımlı adres:</b> {escape(', '.join(defs))}" if defs else
                     f"<br><b>Tanımlı adres:</b> <span style='color:{muted}'>yok — ilk adresleme tanımlar</span>")
        if self._rules:
            lines.append("<br><b>Kurallar:</b> " + " · ".join(
                f"{'Ana' if wh == 'ANA' else 'Küçük'} min {fmt(mn)}" + (f" / hedef {fmt(mx)}" if mx else "")
                for wh, (mn, mx) in self._rules.items()))
        if last:
            lines.append(f"<br><span style='color:{muted}'>Son hareket: {last:%d.%m.%Y %H:%M}</span>")
        self.pinfo.setText("".join(lines))

    def _split_sentence(self, src: str, batch, qty: float, unit: str) -> str:
        """Part of a lot going to another place is split off as a sub-lot (stock._out); the rest stays in the lot."""
        need = qty
        for b, q in self._lots.get(src, []):
            if batch and b != batch:
                continue
            take = units.norm(min(need, q))
            if take <= 0:
                break
            if b and take < q:
                return (f"<br><b>Parti bölünür:</b> {escape(b)} partisinden <b>{fmt(take)} {escape(unit)}</b> alınır (yeni alt "
                        f"parti kodu verilir, etiketini basın); <b>{fmt(units.norm(q - take))} {escape(unit)}</b> "
                        f"{escape(b)} partisiyle yerinde kalır.")
            need = units.norm(need - take)
        return ""
