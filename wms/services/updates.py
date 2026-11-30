# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Update notification: is there a newer setup file in the network folder (Settings → Update folder).

The 'WarehouseManagement-Setup-<version>.exe' produced by build.ps1 is copied into the folder together with its signature
(.exe.sig). Versions up to 1.5.1 look for 'DepoYonetimi-Kurulum-<version>.exe': build.ps1 also produces that name (with its own
signature, the name is signed) so older installations keep getting updates; both names are accepted here.
Optional 'release.txt' (English UI: 'release.en.txt'; older name 'surum.txt' / 'surum.en.txt'): first line version,
following lines release notes.
No internet needed; the app does not modify itself, it only notifies — setup runs with the user's consent (data is
kept, a backup is taken before setup).
"""
import hashlib
import re
import shutil
import tempfile
from pathlib import Path

from .. import ed25519
from ..config import VERSION

# WarehouseManagement-Setup-X.exe (1.5.5+); DepoYonetimi-Setup / -Kurulum-X.exe: names of the older versions
_PAT = re.compile(r"(?:WarehouseManagement|DepoYonetimi)[-_](?:Setup|Kurulum)[-_](\d+(?:\.\d+){1,3})\.exe$", re.I)

# Publisher's update-signature public key (Ed25519). The private key is only on the build computer
# (tools/sign_update.py). Even someone who can write to the network folder and changes / fakes the setup file cannot
# produce a valid signature; the app NEVER RUNS an unsigned file or one whose signature does not match.
UPDATE_PUBKEY = "41b1020edcd339e745d213d6e587de7c7a1bd8dec68bf47f21be4010a475e087"


class UpdateError(Exception):
    pass


def signature_message(installer: Path) -> bytes:
    """Signed message: file name (carries the version: an old setup cannot be renamed as a new version) + content digest."""
    h = hashlib.sha256()
    with open(installer, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return b"wms-update|" + Path(installer).name.lower().encode("utf-8") + b"|" + h.digest()


def verify_installer(installer, sig_file=None) -> str | None:
    """Verifies the setup file's signature (signature: '<name>.sig' next to it). None if valid, otherwise the reason."""
    installer = Path(installer)
    sig_file = Path(sig_file) if sig_file else installer.with_name(installer.name + ".sig")
    if not _PAT.search(installer.name):
        return "Dosya adı kurulum dosyası biçiminde değil"
    try:
        sig = bytes.fromhex(sig_file.read_text(encoding="ascii").strip())
    except OSError:
        return f"İmza dosyası yok: {sig_file.name}"
    except ValueError:
        return "İmza dosyası bozuk"
    try:
        msg = signature_message(installer)
    except OSError as e:
        return f"Kurulum dosyası okunamadı: {e}"
    if not ed25519.verify(bytes.fromhex(UPDATE_PUBKEY), msg, sig):
        return "İmza geçersiz: dosya yayıncıdan gelmiyor ya da değiştirilmiş"
    return None


def stage(installer: str) -> Path:
    """Copies the setup file and its signature to a local temp folder, verifies the COPY and returns its path.
    The verified file is the one that runs: changing the file in the network folder after verification has no effect.
    UpdateError if there is no signature / it does not match (nothing is run)."""
    src = Path(installer)
    tmp = Path(tempfile.mkdtemp(prefix="wms_update_"))
    try:
        local = tmp / src.name
        shutil.copyfile(src, local)
        sig = src.with_name(src.name + ".sig")
        if sig.is_file():
            shutil.copyfile(sig, tmp / sig.name)
    except OSError as e:
        shutil.rmtree(tmp, ignore_errors=True)
        raise UpdateError(f"Kurulum dosyası kopyalanamadı: {e}") from e
    err = verify_installer(local)
    if err:
        shutil.rmtree(tmp, ignore_errors=True)
        raise UpdateError(err)
    return local


def parse(v: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in v.strip().split("."))
    except ValueError:
        return (0,)


def check(folder: str, current: str = VERSION, *, strict: bool = False) -> dict | None:
    """Return the newest release, or None. With strict=True, report inaccessible folders as OSError."""
    if not folder:
        return None
    d = Path(folder)
    try:
        found = [(parse(m.group(1)), m.group(1), f) for f in d.iterdir() if (m := _PAT.search(f.name)) and f.is_file()]
        notes = ""
        from .. import i18n                     # English release notes in the English UI if present (release.en.txt)
        names = (["release.en.txt", "surum.en.txt"] if i18n.LANG == "en" else []) + ["release.txt", "surum.txt"]
        txt = next((d / n for n in names if (d / n).is_file()), None)
        if txt is not None:
            lines = txt.read_text(encoding="utf-8", errors="replace").splitlines()
            if lines and parse(lines[0]) > (0,):
                notes = "\n".join(lines[1:]).strip()
                if not found:
                    found = [(parse(lines[0]), lines[0].strip(), None)]
    except OSError:
        if strict:
            raise
        return None
    if not found:
        return None
    ver_t, ver, inst = max(found, key=lambda x: x[0])
    if ver_t <= parse(current):
        return None
    return {"version": ver, "installer": str(inst) if inst else "", "notes": notes}
