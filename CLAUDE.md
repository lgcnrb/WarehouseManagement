# Depo Yönetimi / WarehouseManagement

Windows maintenance-store WMS: PyQt6 desktop app + built-in HTTPS web UI (stdlib server, `wms/web/`), SQLite
(SQLAlchemy), PyInstaller + Inno Setup installer. Private repository; owner: Selim Birincioğlu.

## Commands (Git Bash)
```bash
PY=/c/Users/selim/miniconda3/envs/cv/python.exe
QT_QPA_PLATFORM=offscreen PYTHONIOENCODING=utf-8 $PY -m pytest -q -p no:cacheprovider        # all tests (~3 min)
QT_QPA_PLATFORM=offscreen PYTHONIOENCODING=utf-8 $PY -m pytest -q -p no:cacheprovider tests/test_x.py
$PY tools/web_meta.py                         # regenerate wms/web/static/meta.js + theme.css (a test checks freshness)
$PY tools/web_screens.py [pages] [--phone]    # web UI screenshots (headless Edge, copy of sample DB)
$PY tools/desktop_screens.py [pages] [--theme dark] # desktop page screenshots (offscreen Qt)
$PY tools/factory_sample.py --gun 120   # invented sample DB → ~/.wms/demo_factory.db (refuses to overwrite)
"/c/Program Files/Git/cmd/git.exe" ...        # git (not on PATH)
```
Build (PowerShell, do not redirect with `*>`):
`powershell -ExecutionPolicy Bypass -File .\build.ps1 -NoVenv -SkipTests -Python .venv-build\Scripts\python.exe`
→ `dist\WarehouseManagement-Setup-<ver>.exe`, `release\<ver>\`. Version: `wms/config.py` VERSION +
`installer/WarehouseManagement.iss` AppVersion + a row in `docs/CHANGELOG.md`.

## Rules that matter
- **Stock accuracy first.** Every flow change keeps the guards (services + DB triggers) and the ledger = balance
  check (`stock.verify_balances`); add an integrity test for it.
- **No free text in operations**: only quantities are typed. Names (brand, supplier, sarf type, technical values,
  nameplate properties) come from shared lists (`services/picklists.py`, `PickCombo`); every save uses
  `picklists.canonical`.
- **Code, comments, file names, log messages: English. UI strings: Turkish** with the English in
  `wms/i18n_en_ui.py` (`"TR || EN"`, `{}` patterns allowed). `tests/test_i18n.py` fails on untranslated UI text and
  on a source with two different translations (also checks `wms/i18n_en.py`).
- **Schema change** = model + `_NEW_COLUMNS` row in `wms/db.py` + `MIGRATIONS.append((N, "English description",
  fn))` + test. Data migrations must handle old databases.
- **Cost / price**: only ADMIN + ENGINEER (`cost` permission), desktop only, never sent to the web.
- **Desktop ↔ web stay in sync**: same services, same warnings (`services/op_warnings.py`), same texts; web
  strings live in `L.*` in `wms/web/static/pages.js`.
- **No real data in the repository:** no company name, product, shelf, IFS code or plant detail in code, tests, guides,
  pictures or commit messages. Examples are invented and general (Örnek Marka, Pres 2, `1-02-03-00000-00001`).
- Keep the current visual style (no redesigns / new themes).
- **Never** regenerate or touch signing keys (`muhur.key`, `LICENSE_PUBKEY`, `UPDATE_PUBKEY`, `..\wms_vendor\*`,
  `~/.depo_lisans/`). Never commit secrets (`.gitignore` lists them).
- Git: commit when asked or after finished work; **push only when the user says "gönder"**. Commit messages in
  **English**, with **no Co-Authored-By / AI attribution line** — every commit is the owner's own (he continues
  the project himself).
- **Everything on GitHub is English:** commit messages, README, docs/BUILD / ARCHITECTURE / DEVELOPER_GUIDE /
  CHANGELOG, release titles and notes, workflow names. Only the user guides keep a Turkish edition (`*.tr.md`).
- Releases: tag `vX.Y.Z` + a GitHub release (English notes from CHANGELOG) with `WarehouseManagement-Setup-<ver>.exe`;
  CI (`.github/workflows/tests.yml`) runs the tests on every push.
- Files are CRLF; when patching from scripts, normalise `\r\n` → `\n`, edit, write back with the file's own newline.
- Ask before closing the user's running app; back up before touching data or vendor files.

## Layout
`wms/models.py` · `wms/db.py` (migrations) · `wms/services/` (business rules, no Qt) · `wms/ui/` (desktop pages,
dialogs) · `wms/web/` (server.py, static/*.js) · `wms/services/web_pages.py` + `web_views.py` (web API) ·
`tools/` (build helpers) · `installer/` · `docs/` · `tests/`.
