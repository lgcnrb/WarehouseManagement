# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Local desktop preference for the chat notification sound."""
from PyQt6.QtCore import QSettings
from PyQt6.QtWidgets import QCheckBox

from ..config import APP_ORG
from ..i18n import t

SOUND_KEY = "chat/sound"


def sound_enabled():
    return QSettings(APP_ORG, "WMS").value(SOUND_KEY, False, type=bool)


def sound_checkbox(parent=None):
    check = QCheckBox(t("Sohbet bildirim sesi"), parent)
    check.setChecked(sound_enabled())
    check.toggled.connect(lambda enabled: QSettings(APP_ORG, "WMS").setValue(SOUND_KEY, enabled))
    return check
