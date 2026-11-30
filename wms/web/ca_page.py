# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""The /ca page: how to install this installation's local certificate once per device, so the browser no longer
says "connection isn't private" (iPhone / iPad Safari, Android Chrome, Windows, Mac). Open without signing in."""
from html import escape

from .. import i18n

STEPS = [
    ("iPhone / iPad (Safari)", "/ca.mobileconfig", "Profili indir", [
        "Profili indir'e dokunun ve İzin ver deyin (Safari ile açın; Chrome indirmez).",
        "Ayarlar → Profil indirildi → Yükle (cihaz parolası istenir).",
        "Ayarlar → Genel → Hakkında → Sertifika Güven Ayarları → bu sertifikanın anahtarını açın.",
        "Safari'yi kapatıp web arayüzü adresini yeniden açın."]),
    ("Android (Chrome)", "/ca.crt", "Sertifikayı indir", [
        "Sertifikayı indir'e dokunun.",
        "Ayarlar → Güvenlik → Şifreleme ve kimlik bilgileri → Sertifika yükle → CA sertifikası → indirilen dosya.",
        "Chrome'u kapatıp adresi yeniden açın."]),
    ("Windows", "/ca.crt", "Sertifikayı indir", [
        "Sunucunun çalıştığı bilgisayarda: Web sunucusu sayfasında Bu bilgisayara güven düğmesi yeterli.",
        "Başka bir bilgisayarda: dosyayı açın → Sertifikayı yükle → Geçerli kullanıcı → Tüm sertifikaları aşağıdaki "
        "depolamada sakla → Güvenilen Kök Sertifika Yetkilileri.",
        "Tarayıcıyı kapatıp adresi yeniden açın."]),
    ("Mac", "/ca.crt", "Sertifikayı indir", [
        "Dosyayı açın: Anahtar Zinciri Erişimi açılır, sertifika Giriş anahtar zincirine eklenir.",
        "Sertifikaya çift tıklayın → Güven → Bu sertifikayı kullanırken: Her Zaman Güven.",
        "Tarayıcıyı kapatıp adresi yeniden açın."]),
]


def html(info: dict) -> str:
    t = i18n.t
    fp = (info.get("sha256") or "").upper()
    fp = ":".join(fp[i:i + 2] for i in range(0, min(len(fp), 32), 2)) + ("…" if fp else "")
    cards = "".join(
        f'<section class="card"><h2>{escape(t(title))}</h2>'
        f'<p><a class="btn primary" href="{href}">{escape(t(btn))}</a></p>'
        f'<ol>{"".join(f"<li>{escape(t(s))}</li>" for s in steps)}</ol></section>'
        for title, href, btn, steps in STEPS)
    return f"""<!doctype html>
<html lang="{escape(i18n.LANG)}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(t("Güvenli bağlantı — sertifika"))}</title>
<link rel="stylesheet" href="/theme.css"><link rel="stylesheet" href="/app.css"><link rel="icon" href="/icon.svg">
</head><body class="ca-page"><main class="page">
<div class="ph"><div class="tt"><h1>{escape(t("Güvenli bağlantı — sertifika"))}</h1>
<div class="sub">{escape(t("Tarayıcı 'bağlantınız gizli değil' diyorsa bu cihaza Depo Yönetimi'nin yerel sertifikasını bir kez kurun. Sertifika yalnız bu ağdaki adreslerde geçerlidir; internet sitelerinde kullanılamaz."))}</div></div></div>
{cards}
<p class="muted small">{escape(t("Sertifika"))}: {escape(info.get("cn", ""))} · SHA-256 {escape(fp)} · {escape(t("geçerlilik"))} {escape(info.get("until", ""))}</p>
<p><a class="btn" href="/">{escape(t("Giriş sayfasına dön"))}</a></p>
</main></body></html>"""
