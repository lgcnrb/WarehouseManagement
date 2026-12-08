# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""UI motion: short, functional animations (page fade-in, chart growth, counters).

Principle: animation informs, it never makes you wait — all ≤ 450 ms, never blocks interaction. Can be turned off
in Settings → Appearance; off automatically when running headless (offscreen: tests, screenshots)."""
import os

from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, QSettings, QVariantAnimation
from PyQt6.QtWidgets import QGraphicsOpacityEffect, QWidget

from ..config import APP_ORG

KEY = "ui/animations"


def enabled() -> bool:
    if os.environ.get("QT_QPA_PLATFORM") == "offscreen" or os.environ.get("WMS_NO_ANIM"):
        return False
    return str(QSettings(APP_ORG, "WMS").value(KEY, "1")) == "1"


def set_enabled(on: bool):
    QSettings(APP_ORG, "WMS").setValue(KEY, "1" if on else "0")


def fade_in(w: QWidget, ms: int = 180):
    """Fades the widget in from transparent; the effect is removed when done (for painting performance)."""
    if not enabled():
        return
    eff = QGraphicsOpacityEffect(w)
    eff.setOpacity(0.0)
    w.setGraphicsEffect(eff)
    anim = QPropertyAnimation(eff, b"opacity", w)
    anim.setDuration(ms)
    anim.setStartValue(0.0)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def done():
        if w.graphicsEffect() is eff:
            w.setGraphicsEffect(None)
    anim.finished.connect(done)
    anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)


def tween(owner, start: float, end: float, ms: int, on_value, easing=QEasingCurve.Type.OutCubic):
    """Produces values from start to end (on_value(v)); if disabled, the end value directly. Stops the previous tween."""
    old = getattr(owner, "_tween", None)
    if old is not None:
        try:
            old.stop()
        except RuntimeError:
            pass
    if not enabled() or ms <= 0 or float(start) == float(end):
        on_value(end)
        return
    a = QVariantAnimation(owner)
    a.setStartValue(float(start))
    a.setEndValue(float(end))
    a.setDuration(ms)
    a.setEasingCurve(easing)
    a.valueChanged.connect(lambda v: on_value(float(v)))
    owner._tween = a
    a.start(QVariantAnimation.DeletionPolicy.DeleteWhenStopped)
