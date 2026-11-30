# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Daily email summary: critical stock, receiving stock waiting for putaway, overdue orders, upcoming replacements,
backup-copy errors. Sent once a day after the configured time while the app is running.

The SMTP password is never stored as plain text: on Windows it is encrypted with DPAPI (only the same Windows user
can decrypt it).
"""
import base64
import smtplib
import ssl
import sys
from datetime import datetime
from email.message import EmailMessage
from html import escape

from sqlalchemy.orm import Session

from .. import log as applog
from ..config import APP_NAME, WARNING_FACTOR
from ..db import get_setting, set_setting
from ..errors import DomainError

_log = applog.get("eposta")
KEYS = ("mail_enabled", "mail_host", "mail_port", "mail_security", "mail_user", "mail_pass", "mail_from", "mail_to",
        "mail_hour")
SECURITY = {"starttls": "STARTTLS (587)", "ssl": "SSL/TLS (465)", "none": "Şifresiz (25)"}


class MailError(DomainError):
    pass


# ---------------- parola saklama (DPAPI) ----------------
def _dpapi(data: bytes, encrypt: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]
    buf = ctypes.create_string_buffer(data, len(data))
    inp, out = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), BLOB()
    fn = ctypes.windll.crypt32.CryptProtectData if encrypt else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(inp), None, None, None, None, 0, ctypes.byref(out)):
        raise MailError("Parola şifrelenemedi / çözülemedi (başka Windows kullanıcısında kaydedilmiş olabilir)")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def protect(secret: str) -> str:
    if not secret:
        return ""
    raw = secret.encode("utf-8")
    if sys.platform == "win32":
        return "dpapi:" + base64.b64encode(_dpapi(raw, True)).decode()
    return "b64:" + base64.b64encode(raw).decode()


def unprotect(stored: str) -> str:
    if not stored:
        return ""
    kind, _, body = stored.partition(":")
    raw = base64.b64decode(body)
    return (_dpapi(raw, False) if kind == "dpapi" else raw).decode("utf-8")


# ---------------- settings ----------------
def load_config(s: Session) -> dict:
    c = {k: get_setting(s, k, "") for k in KEYS}
    c["mail_port"] = int(c["mail_port"] or 587)
    c["mail_hour"] = int(c["mail_hour"] or 8)
    c["mail_security"] = c["mail_security"] or "starttls"
    c["mail_enabled"] = c["mail_enabled"] == "1"
    c["recipients"] = [x.strip() for x in c["mail_to"].replace(";", ",").split(",") if x.strip()]
    return c


def save_config(s: Session, cfg: dict, password: str | None = None):
    """password None = leave unchanged; "" = delete."""
    for k in KEYS:
        if k == "mail_pass":
            continue
        v = cfg.get(k, "")
        set_setting(s, k, "1" if v is True else "0" if v is False else str(v))
    if password is not None:
        set_setting(s, "mail_pass", protect(password))


def validate(cfg: dict):
    if not cfg.get("mail_host"):
        raise MailError("SMTP sunucusu boş")
    if not cfg.get("recipients"):
        raise MailError("Alıcı e-posta adresi yok")
    for a in cfg["recipients"] + ([cfg["mail_from"]] if cfg.get("mail_from") else []):
        if "@" not in a or "." not in a.split("@")[-1]:
            raise MailError(f"Geçersiz e-posta adresi: {a}")


# ---------------- summary ----------------
def build_summary(s: Session) -> tuple[str, str, str, int]:
    """(subject, html, plain text, number of items needing attention)."""
    from . import maintenance, reports, stock
    from .report_builder import Params, replacement_interval
    factor = float(get_setting(s, "warning_factor", str(WARNING_FACTOR)))
    crit = [c for c in reports.critical_items(s, factor) if c["status"] == "KRİTİK"]
    pending = maintenance.on_order(s)
    no_order = [c for c in crit if c["wh"] == "ANA" and not pending.get(c["product_id"])]
    entry = {}
    for r in stock.stock_rows(s):
        if r["kind"] == "GIRIS" and r["qty"] > 0:
            entry[r["sku"]] = entry.get(r["sku"], 0) + r["qty"]
    late = [o for o in maintenance.orders(s, open_only=True) if o["late"]]
    today = datetime.now().date()
    ri = replacement_interval(s, Params(today, today))
    due = [r for r in ri.rows if r[9] in ("GECİKTİ", "YAKLAŞIYOR")]
    mirror_err = get_setting(s, "backup_mirror_error", "")

    sections = []

    def sec(title, items):
        if items:
            sections.append((title, items))
    sec("Kritik stok — siparişi verilmemiş", [f"{c['code']} · {c['name']} — {c['qty']:g} (min {c['min']:g}) · {c['wh']}"
                                              for c in no_order])
    sec("Kritik stok — siparişte", [f"{c['code']} · {c['name']} — {c['qty']:g} · siparişte {pending[c['product_id']]:g}"
                                    for c in crit if c["wh"] == "ANA" and pending.get(c["product_id"])])
    sec("Küçük depoda kritik", [f"{c['code']} · {c['name']} — {c['qty']:g} (min {c['min']:g})" for c in crit if c["wh"] == "KUCUK"])
    sec("Geciken siparişler", [f"{o['no']} · {o['supplier'] or '—'} · beklenen {o['expected']:%d.%m.%Y}" for o in late])
    sec("Değişimi gecikmiş / yaklaşan", [f"{r[0]} · {r[1]} {r[2]} — son değişim {r[5]:%d.%m.%Y}, ort. {r[6]} gün ({r[9]})"
                                         for r in due[:20]])
    sec("Adreslenmeyi bekleyen giriş stoğu", [f"{k}: {v:g}" for k, v in sorted(entry.items())])
    from . import counting, shelf_life
    sec("Onay bekleyen sayım farkları", [f"{r['location']} · {r['sku']} — sistem {r['system']:g}, sayılan "
                                         f"{r['counted']:g} (sayan {r['user']})" for r in counting.pending(s)])
    sec("Son kullanma tarihi geçen / yaklaşan", [f"{r['sku']} · parti {r['batch'] or 'partisiz'} · {r['location']} — "
                                                f"{r['expiry']:%d.%m.%Y} ({r['days_left']} gün)"
                                                for r in shelf_life.expiring(s)[:20]])
    if mirror_err:
        sec("Yedek kopyası alınamadı", [mirror_err])
    n = sum(len(x) for _, x in sections)
    subject = f"{APP_NAME} günlük özet · {today:%d.%m.%Y}" + (f" · {n} konu" if n else " · sorun yok")
    if not sections:
        body_h, body_t = "<p>Bugün dikkat gerektiren bir durum yok.</p>", "Bugün dikkat gerektiren bir durum yok."
    else:
        body_h = "".join(f"<h3 style='margin:16px 0 6px'>{escape(t)} ({len(i)})</h3><ul>"
                         + "".join(f"<li>{escape(x)}</li>" for x in i) + "</ul>" for t, i in sections)
        body_t = "\n\n".join(f"{t} ({len(i)})\n" + "\n".join(f"  - {x}" for x in i) for t, i in sections)
    html = (f"<div style='font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#182230'>"
            f"<h2 style='margin:0 0 4px'>{escape(APP_NAME)} — günlük özet</h2>"
            f"<div style='color:#667085'>{today:%d.%m.%Y} · otomatik e-posta</div>{body_h}</div>")
    return subject, html, body_t, n


# ---------------- sending ----------------
def send(cfg: dict, subject: str, html: str, text: str, timeout: int = 20,
         attachments: list[tuple[str, bytes]] | None = None):
    """Network operation: must not be called on the UI thread (MainWindow calls it on a separate thread).
    attachments: [(file name, content)] — e.g. the weekly Excel report."""
    validate(cfg)
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = cfg.get("mail_from") or cfg.get("mail_user") or f"depo@{cfg['mail_host']}"
    msg["To"] = ", ".join(cfg["recipients"])
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    for name, data in attachments or []:
        msg.add_attachment(data, maintype="application",
                           subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet", filename=name)
    password = unprotect(cfg.get("mail_pass", ""))
    try:
        if cfg["mail_security"] == "ssl":
            server = smtplib.SMTP_SSL(cfg["mail_host"], cfg["mail_port"], timeout=timeout,
                                      context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(cfg["mail_host"], cfg["mail_port"], timeout=timeout)
        with server:
            if cfg["mail_security"] == "starttls":
                server.starttls(context=ssl.create_default_context())
            if cfg.get("mail_user"):
                server.login(cfg["mail_user"], password)
            server.send_message(msg)
    except (OSError, smtplib.SMTPException) as e:
        _log.error("EMAIL NOT SENT | %s", e)
        raise MailError(f"E-posta gönderilemedi: {e}") from e
    _log.info("EMAIL SENT | %s | %s", ", ".join(cfg["recipients"]), subject)


def due(s: Session, now: datetime | None = None) -> bool:
    now = now or datetime.now()
    c = load_config(s)
    return (c["mail_enabled"] and bool(c["mail_host"]) and bool(c["recipients"]) and now.hour >= c["mail_hour"]
            and get_setting(s, "mail_last_sent", "") != now.strftime("%Y-%m-%d"))


def mark_sent(s: Session, now: datetime | None = None):
    set_setting(s, "mail_last_sent", (now or datetime.now()).strftime("%Y-%m-%d"))


# ---------------- weekly Excel report ----------------
WEEKDAYS = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
WEEKLY_REPORTS = ("usage_summary", "usage_by_machine", "shortage", "count_diffs", "expiry", "replacement_interval")


def weekly_due(s: Session, now: datetime | None = None) -> bool:
    now = now or datetime.now()
    c = load_config(s)
    if not (get_setting(s, "report_weekly", "0") == "1" and c["mail_host"] and c["recipients"]):
        return False
    day = int(get_setting(s, "report_weekday", "0") or 0)
    week = now.strftime("%G-%V")
    return now.weekday() == day and now.hour >= c["mail_hour"] and get_setting(s, "report_last_week", "") != week


def mark_weekly_sent(s: Session, now: datetime | None = None):
    set_setting(s, "report_last_week", (now or datetime.now()).strftime("%G-%V"))


def build_weekly(s: Session, now: datetime | None = None) -> tuple[str, str, str, list[tuple[str, bytes]]]:
    """Reports of the last 7 days in one Excel file (Summary sheet + one sheet per report)."""
    import os
    import tempfile
    from datetime import timedelta
    from . import report_builder as rb
    from .report_export import to_excel_pack
    now = now or datetime.now()
    end = now.date()
    p = rb.Params(end - timedelta(days=6), end)
    reps = [rb.REPORTS[k][2](s, p) for k in WEEKLY_REPORTS if k in rb.REPORTS]
    fd, path = tempfile.mkstemp(suffix=".xlsx")
    os.close(fd)
    try:
        to_excel_pack(reps, path, "otomatik", f"{p.start:%d.%m.%Y} – {p.end:%d.%m.%Y}")
        with open(path, "rb") as f:
            data = f.read()
    finally:
        os.remove(path)
    name = f"depo_haftalik_{end:%Y%m%d}.xlsx"
    subject = f"{APP_NAME} haftalık rapor · {p.start:%d.%m} – {p.end:%d.%m.%Y}"
    items = "".join(f"<li>{escape(r.title)} — {len(r.rows)} satır</li>" for r in reps)
    html = (f"<div style='font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#182230'>"
            f"<h2 style='margin:0 0 4px'>{escape(APP_NAME)} — haftalık rapor</h2>"
            f"<div style='color:#667085'>{p.start:%d.%m.%Y} – {p.end:%d.%m.%Y} · ekteki Excel dosyasında</div>"
            f"<ul>{items}</ul></div>")
    text = "Haftalık rapor ekte:\n" + "\n".join(f"  - {r.title} ({len(r.rows)} satır)" for r in reps)
    return subject, html, text, [(name, data)]
