# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Runs long read-only jobs (audit, seal verification) on a background thread without freezing the UI; the result
is called back on the UI thread.

The bridge object is not parented to any window (if the window is closed and deleted before the job ends, the
thread does not signal a deleted Qt object); if the owner has been deleted, no callback is made."""
import threading

from PyQt6 import sip
from PyQt6.QtCore import QObject, pyqtSignal

_LIVE: set = set()                                   # keep bridges alive until their job ends (not garbage-collected)


class _Bridge(QObject):
    done = pyqtSignal(object, object)


def run_async(fn, on_done, owner: QObject | None = None):
    """fn() in the background; when done, on_done(result, error) on the UI thread. For read-only jobs only.
    If the owner (e.g. a window) has been deleted meanwhile, on_done is not called."""
    bridge = _Bridge()
    _LIVE.add(bridge)

    def finish(result, error):
        _LIVE.discard(bridge)
        bridge.deleteLater()
        if owner is not None and sip.isdeleted(owner):
            return
        on_done(result, error)
    bridge.done.connect(finish)

    def job():
        try:
            result, error = fn(), None
        except Exception as e:                            # noqa: BLE001 — the error is passed to the caller
            result, error = None, e
        bridge.done.emit(result, error)
    threading.Thread(target=job, name="wms-arka-plan", daemon=True).start()
    return bridge
