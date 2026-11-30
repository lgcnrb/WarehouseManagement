---
name: build
description: Build and package the app (tests → web meta → build.ps1 → package check), optionally bump the version and commit. Use when the user says "derle", "build", "kurulum hazırla", "sürüm çıkar" or asks for a new installer.
---

# Build / release

1. **Tests first** (unless the user only wants a rebuild of already-tested code):
   `/c/Users/selim/miniconda3/envs/cv/python.exe tools/web_meta.py` then the full suite
   (`QT_QPA_PLATFORM=offscreen PYTHONIOENCODING=utf-8 … -m pytest -q -p no:cacheprovider`). Stop on any failure, fix it
   and rerun; never build on red.
2. **Version** (only when the user asks for a new version, e.g. "1.6.1 yap"): update all three together:
   - `wms/config.py` → `VERSION = "x.y.z"`
   - `installer/WarehouseManagement.iss` → `#define AppVersion "x.y.z"` (and the example in the header comment)
   - `docs/CHANGELOG.md` → new top row `| x.y.z | <English summary of the changes since the last version> |`
3. **Commit** what is not committed yet (English message, no Co-Authored-By line). Do not push unless the user said "gönder".
4. **Build** in PowerShell (no `*>` redirection, timeout 600000):
   `powershell -ExecutionPolicy Bypass -File .\build.ps1 -NoVenv -SkipTests -Python .venv-build\Scripts\python.exe | Select-Object -Last 6`
5. **Check** the tail says `Pakette veri, anahtar ya da günlük dosyası yok.` and confirm the installer's time stamp:
   `Get-Item dist\WarehouseManagement-Setup-<ver>.exe | Select-Object LastWriteTime, Length`
6. Report in Turkish, briefly: version, test count, installer path, whether the version number changed (an unchanged
   number overwrites the previous installer — mention it).

Never: regenerate keys, touch `..\wms_vendor`, sign with other keys, or push without "gönder".
