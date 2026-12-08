# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# SPDX-License-Identifier: MIT
"""Read-only pilot lookup in the Turkish ifm product catalogue."""
import re
from html.parser import HTMLParser

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PyQt6.QtWidgets import QDialog, QLabel, QMessageBox, QVBoxLayout

from ..services import catalog
from .widgets import button


class PageTitle(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.inside = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.parts.append(data)


def product_name(html, model):
    parser = PageTitle()
    parser.feed(html)
    parts = re.split(r"\s+[-–|]\s+", " ".join("".join(parser.parts).split()))
    if len(parts) == 3 and parts[-1].casefold() == "ifm":
        for index in (0, 1):
            if parts[index].upper() == model:
                return parts[1 - index]
    return ""


def lookup(form):
    model = form.code.text().strip().upper()
    brand = form.brand.value()
    if (brand and brand.casefold() not in {"ifm", "ifm electronic"}) or not re.fullmatch(r"[A-Z]{2}\d{4}", model):
        QMessageBox.information(form, "Katalog denemesi", "İlk deneme ifm modellerini destekler. Örnek model: IF5538.")
        return
    with form.ctx.scope() as session:
        matches = [p["sku"] for p in catalog.list_products(session, active_only=False)
                   if (p["model"] or "").upper() == model and (p["brand"] or "").casefold() in {"ifm", "ifm electronic"}]
    if matches:
        QMessageBox.information(form, "Ürün zaten kayıtlı", "Mevcut stok kodu: " + ", ".join(matches))
        return

    dialog = QDialog(form)
    dialog.setWindowTitle("ifm katalog sorgusu")
    layout = QVBoxLayout(dialog)
    status = QLabel("Katalog sorgulanıyor…")
    status.setTextFormat(Qt.TextFormat.PlainText)
    status.setWordWrap(True)
    layout.addWidget(status)
    url = QUrl("https://www.ifm.com/tr/tr/product/" + model)
    source = QLabel(f'<a href="{url.toString()}">Üretici sayfasını aç · {model}</a>')
    source.setOpenExternalLinks(True)
    layout.addWidget(source)
    apply = button("Ürün adını forma aktar")
    apply.setEnabled(False)
    apply.clicked.connect(dialog.accept)
    layout.addWidget(apply)
    close = button("Kapat")
    close.clicked.connect(dialog.reject)
    layout.addWidget(close)
    manager = QNetworkAccessManager(dialog)
    request = QNetworkRequest(url)
    request.setTransferTimeout(12000)
    request.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                         QNetworkRequest.RedirectPolicy.SameOriginRedirectPolicy)
    reply = manager.get(request)
    name = ""

    def finished():
        nonlocal name
        if reply.error() == QNetworkReply.NetworkError.ContentNotFoundError:
            status.setText("Bu model için doğrulanmış bilgi bulunamadı.")
        elif reply.error() != QNetworkReply.NetworkError.NoError:
            status.setText("Kataloğa erişilemedi. Bağlantıyı kontrol edip tekrar deneyin.")
        else:
            name = product_name(bytes(reply.readAll()).decode("utf-8", "replace"), model)
            status.setText(f"Üreticinin ürün adı: {name}" if name else "Bu model için doğrulanmış bilgi bulunamadı.")
            apply.setEnabled(bool(name))

    reply.finished.connect(finished)
    if dialog.exec() == QDialog.DialogCode.Accepted and name:
        form.name.setText(name)
    if reply.isRunning():
        reply.abort()
    dialog.deleteLater()
