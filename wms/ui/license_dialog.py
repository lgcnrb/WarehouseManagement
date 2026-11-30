# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Device activation window: this computer's device code (sent to the vendor) and the activation code input."""
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout

from .. import license as lic
from .widgets import button, label


class LicenseDialog(QDialog):
    def __init__(self, parent=None, st: dict | None = None):
        super().__init__(parent)
        self.st = st or lic.status()
        self.setWindowTitle("Cihaz etkinleştirme")
        self.setMinimumWidth(520)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(12)
        lay.addWidget(label("Cihaz etkinleştirme", h2=True))
        lay.addWidget(label(self.st["message"], wrap=True))
        lay.addWidget(label("Etkinleştirme bu bilgisayara ve Windows kurulumuna bağlıdır (Windows korumalı). Eski bir "
                            "sürümden güncellemede, Windows yeniden kurulduğunda veya donanım değiştiğinde kodu bir kez "
                            "yeniden girmeniz gerekebilir; verileriniz etkilenmez. Ayrıntı: program klasöründeki "
                            "Lisans ve Kullanım Bilgileri.txt.", muted=True, wrap=True))
        if self.st.get("customer"):
            owner = QLabel()
            owner.setTextFormat(Qt.TextFormat.PlainText)
            owner.setText(self.st["customer"])
            owner.setStyleSheet("font-size:15px; font-weight:700;")
            lay.addWidget(label("Kayıtlı:", muted=True))
            lay.addWidget(owner)
        lay.addWidget(label("Bu bilgisayarın cihaz kodu:", muted=True))
        row = QHBoxLayout()
        code = QLabel(self.st["device"])
        code.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        code.setStyleSheet("font-size:20px; font-weight:800; letter-spacing:2px;")
        row.addWidget(code)
        cp = button("Kopyala", "copy")
        cp.clicked.connect(lambda: (QApplication.clipboard().setText(self.st["device"]), cp.setText("Kopyalandı")))
        row.addWidget(cp)
        row.addStretch(1)
        lay.addLayout(row)
        krow = QHBoxLayout()
        krow.addWidget(label("Etkinleştirme kodu (satıcının gönderdiği WMS3-… metnini yapıştırın)", muted=True), 1)
        paste = button("Yapıştır", "copy")
        paste.clicked.connect(lambda: self.key.setPlainText(QApplication.clipboard().text().strip()))
        krow.addWidget(paste)
        lay.addLayout(krow)
        self.key = QPlainTextEdit()
        self.key.setPlaceholderText("WMS3-XXXXXXXX-XXXXXXXX-…")
        self.key.setStyleSheet("font-family:Consolas,monospace; font-size:13px;")
        self.key.setFixedHeight(84)
        self.key.setTabChangesFocus(True)
        lay.addWidget(self.key)
        self.err = label("", wrap=True)
        self.err.setStyleSheet("color:#D92D20;")
        lay.addWidget(self.err)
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
