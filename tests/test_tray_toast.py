"""Notification area: a click on the icon is handled without arguments (ActivationReason is not translated), a
double click opens once; while the window is closed, notifications appear bottom right as app-styled cards."""
import time

from PyQt6.QtWidgets import QApplication


def _wait(app, ms):
    end = time.monotonic() + ms / 1000
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(0.01)


def test_tray_click_and_desktop_toast():
    app = QApplication.instance() or QApplication([])
    from wms.ui.background import Tray
    t = Tray()
    opened = []
    t.open_requested.connect(lambda: opened.append(1))
    t._clicked()
    t._clicked()                                          # double click → opens once
    _wait(app, 400)
    assert opened == [1]
    t.message("Son kullanma", "4 partinin süresi geçti", "warning")
    t.message("Yedek", "Yedek alındı", "success")
    assert len(t.toasts.wins) == 2
    w = t.toasts.wins[-1]
    assert w.isVisible() and w.card.notice.title == "Yedek"
    scr = app.primaryScreen().availableGeometry()
    assert w.geometry().right() <= scr.right() + 20 and w.geometry().bottom() <= scr.bottom() + 30
    for _ in range(5):
        t.message("Stok", "uyarı", "info")
    _wait(app, 50)
    assert len([x for x in t.toasts.wins if not x.card._closing]) <= t.toasts.MAX
    opened.clear()
    t.toasts.wins[-1].card._run_action()                  # "Open the application"
    assert opened == [1]
    t.toasts.clear()
    _wait(app, 300)


def test_tray_status_menu_and_mute():
    app = QApplication.instance() or QApplication([])
    from datetime import datetime
    from wms.ui.background import Tray
    t = Tray()
    t.set_status({"last_tick": datetime(2026, 11, 9, 14, 5), "crit_main": 2, "crit_small": 1, "expiring": 4,
                  "expired": 1, "integrity": 0})
    assert t._level == "warning" and "14:05" in t.icon.toolTip() and "Kritik stok: 3" in t.icon.toolTip()
    t.set_status({"integrity": 2})
    assert t._level == "danger"
    t._refresh_menu()
    assert "TUTARLILIK" in t.st_lines[2].text()
    assert not t.muted()
    t._toggle_mute()                                        # muted for 1 hour: only errors come through
    assert t.muted() and t.a_mute.isChecked()
    t.message("Stok", "uyarı", "warning")
    assert not t.toasts.wins
    t.message("Yedek alınamadı", "disk dolu", "error")
    assert len(t.toasts.wins) == 1
    t._toggle_mute()
    assert not t.muted()
    t.toasts.clear()
    _wait(app, 300)


def test_manual_check_and_backup_now(engine, monkeypatch, tmp_path):
    app = QApplication.instance() or QApplication([])
    import wms.config as cfg
    from wms.ui import background as bg
    monkeypatch.setattr(cfg, "DATA_DIR", tmp_path)
    jobs = bg.BackgroundJobs(engine)
    got = []
    jobs.notify.connect(lambda *a: got.append(a))
    jobs.tick(manual=True)
    assert got and got[-1][0] == "Kontrol tamamlandı" and "Kritik stok" in got[-1][1]
    assert jobs.status["last_tick"] is not None
    got.clear()
    jobs.backup_now()
    _wait(app, 1500)
    assert got and got[-1][0] == "Yedek alındı" and list((tmp_path / "backups").glob("wms_backup_*.db"))
    assert bg.last_backup_time() is not None and not jobs.status["backup_busy"]