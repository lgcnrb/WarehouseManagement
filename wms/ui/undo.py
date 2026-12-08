# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Cancel / undo an operation: shared confirm + record flow of the Operations and Movements pages."""
from datetime import date


from ..services import stock
from ..units import fmt

# what undoing does per operation type (shown in the confirmation text)
EFFECT = {
    "RECEIVE": "Mal kabul iptal edilir; ürün giriş alanından düşer.",
    "PUTAWAY": "Ürün raftan giriş alanına geri alınır.",
    "ISSUE": "Çıkış iptal edilir; ürün adrese geri eklenir.",
    "TRANSFER_OUT": "Sevkiyat iptal edilir; ürün yoldan kaynak adrese döner.",
    "TRANSFER_IN": "Teslim iptal edilir; ürün yeniden 'yolda' görünür.",
    "RETURN_OUT": "İade sevkiyatı iptal edilir; ürün iade yolundan kaynak adrese döner.",
    "RETURN_IN": "İade teslimi iptal edilir; ürün yeniden iade yolunda görünür.",
    "RETURN_USE": "Kullanımdan dönüş iptal edilir; ürün adresten düşer.",
    "AREA_OUT": "Alana verme iptal edilir; ürün alandan kaynak adrese döner.",
    "AREA_RETURN": "Kullanım & iade iptal edilir; kullanılan ve iade edilen miktar alana geri döner.",
    "ADJUST": "Sayım düzeltmesi iptal edilir; adresteki miktar önceki hâline döner.",
}


def can_cancel(ctx, row: dict | None) -> bool:
    if not row or row.get("reversed") or row["type"] in ("REVERSE", "TRANSIT_SPLIT"):
        return False
    if row.get("ref") == stock.CORRECTION_REF:
        return ctx.can("stock_correct")
    if ctx.can("cancel_any"):
        return True
    return ctx.can("operate") and row["user"] == ctx.username and row["ts"].date() == date.today()


def ask_reason(parent, msg: str) -> str | None:
    """Undo reason (mandatory, from the standard list). None if cancelled."""
    from PyQt6.QtWidgets import QInputDialog
    reason, ok = QInputDialog.getItem(parent, "İşlemi iptal et / geri al", msg + "\n\nGeri alma nedeni:",
                                      stock.CANCEL_REASONS, 0, False)
    return reason if ok and reason else None


def cancel_with_confirm(parent, ctx, row: dict) -> bool:
    """Asks for the reason (replaces the confirmation) and cancels the operation. True if recorded."""
    effect = EFFECT.get(row["type"], "")
    if row["type"] == "ISSUE" and row["from"].startswith("EKIPMAN:"):
        effect = EFFECT["AREA_RETURN"]
    msg = (f"{row['type_label']} · {fmt(row['qty'])} {row['unit']} {row['name']}\n"
           f"{row['from']} → {row['to']}\n\n{effect}\n"
           "Kayıt silinmez; ters yönde 'Geri alma' kaydı yazılır.")
    reason = ask_reason(parent, msg)
    if reason is None:
        return False
    try:
        with ctx.scope() as s:
            revs = stock.cancel_operation(s, row["id"], ctx.username, any_user=ctx.can("cancel_any"), note=reason)
    except stock.StockError as e:
        ctx.fail(str(e))
        return False
    ctx.ok(f"#{row['id']} geri alındı" + (f" ({len(revs)} kayıt birlikte)" if len(revs) > 1 else ""))
    ctx.data_changed.emit()
    return True
