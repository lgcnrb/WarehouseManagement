# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Device activation window: this computer's device code (sent to the vendor) and the activation code input."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout

from .. import license as lic
from .widgets import Card, button, dialog_header, divider, label


class LicenseDialog(QDialog):
    def __init__(self, parent=None, st: dict | None = None):
        super().__init__(parent)
        self.st = st or lic.status()
        self.setWindowTitle("Cihaz etkinleştirme")
        self.setMinimumSize(580, 560)
        self.resize(620, 600)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(12)
        lay.addWidget(dialog_header("Cihaz etkinleştirme", self.st["message"], "shield",
                                    tone="success" if self.st.get("ok") else "primary"))
        dev_card = Card("Bu bilgisayarın cihaz kodu", icon_name="lock")
        if self.st.get("customer"):
            owner = QLabel()
            owner.setTextFormat(Qt.TextFormat.PlainText)
            owner.setText(self.st["customer"])
            owner.setStyleSheet("font-size:15px; font-weight:700;")
            dev_card.body.addWidget(label("Kayıtlı:", muted=True))
            dev_card.body.addWidget(owner)
        row = QHBoxLayout()
        code = QLabel(self.st["device"])
        code.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        code.setStyleSheet("font-size:20px; font-weight:800; letter-spacing:2px;")
        row.addWidget(code)
        cp = button("Kopyala", "copy")
        cp.clicked.connect(lambda: (QApplication.clipboard().setText(self.st["device"]), cp.setText("Kopyalandı")))
        row.addWidget(cp)
        row.addStretch(1)
        dev_card.body.addLayout(row)
        dev_card.body.addWidget(label(
            "Etkinleştirme bu bilgisayara ve Windows kurulumuna bağlıdır (Windows korumalı). Eski bir "
            "sürümden güncellemede, Windows yeniden kurulduğunda veya donanım değiştiğinde kodu bir kez "
            "yeniden girmeniz gerekebilir; verileriniz etkilenmez. Ayrıntı: program klasöründeki "
            "Lisans ve Kullanım Bilgileri.txt.", muted=True, wrap=True))
        lay.addWidget(dev_card)

        key_card = Card("Etkinleştirme kodu", "Satıcının gönderdiği WMS3-… metnini yapıştırın", icon_name="tag")
        paste = button("Yapıştır", "copy")
        paste.clicked.connect(lambda: self.key.setPlainText(QApplication.clipboard().text().strip()))
        key_card.actions.addWidget(paste)
        self.key = QPlainTextEdit()
        self.key.setPlaceholderText("WMS3-XXXXXXXX-XXXXXXXX-…")
        self.key.setStyleSheet("font-family:Consolas,monospace; font-size:13px;")
        self.key.setFixedHeight(84)
        self.key.setTabChangesFocus(True)
        key_card.body.addWidget(self.key)
        lay.addWidget(key_card)
        self.err = label("", wrap=True)
        self.err.setProperty("error", True)
        lay.addWidget(self.err)
        lay.addWidget(divider())
        btns = QHBoxLayout()
        btns.addStretch(1)
        later = button("Kapat" if self.st.get("ok") else "Uygulamayı kapat")
        later.clicked.connect(self.accept if self.st.get("ok") else self.reject)
        btns.addWidget(later)
        go = button("Etkinleştir", "check", variant="primary")
        go.setDefault(True)
        go.clicked.connect(self.activate)
        btns.addWidget(go)
        lay.addLayout(btns)

    def activate(self):
        try:
            lic.activate(self.key.toPlainText())
        except (ValueError, OSError) as e:      # OSError: the activation could not be stored
            from ..i18n import t
            self.err.setText(t(str(e)))
            return
        self.st = lic.status()
        if self.st["ok"]:
            self.key.clear()
            self.accept()
        else:
            self.err.setText(self.st["message"])


def ensure_license(tray: bool = False) -> bool:
    """At start-up: shows the activation window if this computer is not activated. Returns whether the app may open.
    No window is shown in the background (tray)."""
    st = lic.status()
    if st["ok"]:
        return True
    if tray:
        return False
    LicenseDialog(None, st).exec()
    return lic.status()["ok"]
