# Warehouse Management — Developer Guide

This document explains **how the app is coded**: which part is where, how data flows, why stock never gets corrupted,
how to add a feature and how to build. For the user side see `docs/USER_GUIDE.en.md`, for build details `BUILD.md`, and
for a summary of the layers `ARCHITECTURE.md`.

---

## 1. In short

| Topic | Choice | Why |
|---|---|---|
| Language | Python 3.13 | Fast development, one language |
| UI | PyQt6 (desktop) + a built-in web UI | Native look on Windows, scanner / printer support, no internet needed; phones and tablets use the browser |
| Database | SQLite + SQLAlchemy 2 | One file (`warehouse.db`), no installation; can be shared in a network folder |
| Package | PyInstaller + Inno Setup | One setup file (`WarehouseManagement-Setup-<version>.exe`) |
| Tests | pytest (~500 tests), also on GitHub Actions | Every flow and stock rule is tried automatically |

**The most important principle:** a stock quantity is never "written" anywhere. Every change is a **movement
(Movement)** record; stock = receipts − issues. So the origin of every unit can always be traced and undone.

---

## 2. Folder map

```
run.py                  launcher (in the protected package wms_loader loads the encrypted code first)
wms_loader.py           code protection: verifies the encrypted app.bin and runs it in memory
wms/
  app.py                start-up: database, schema migration, theme, device lock, sign-in
  config.py             constants (data folder, version, thresholds, permissions)
  navigation.py         menu: NAV, SECTIONS, pages shown inside other pages (HOSTED), per-user pages
  db.py                 connection, schema migrations, database guards, backups
  models.py             tables (Product, Location, Movement, StockCount, User, Equipment…)
  money.py              currency of costs (a setting: ₺ / $ / €)
  seal.py               ledger seal (tamper-evident chain)
  license.py            device lock (device code → activation code)
  i18n.py, i18n_en*.py  Turkish / English UI
  services/             BUSINESS RULES (independent of the UI, testable)
    stock.py            every stock movement (receipt, putaway, transfer, give to area, used, bring back, undo)
    counting.py         count order → blind count → approval
    catalog.py          products / categories / suppliers
    picklists.py        shared lists (brands, suppliers, technical values, people, places…); no free text
    equipment.py        equipment register (who has what, where; calibration) — never stock
    audit.py            possible-error audit (read only)
    reports.py, report_builder.py, report_export.py   reports and Excel / PDF output
    label_content.py, labels.py, zpl.py, label_templates.py   label content, Code128 barcode, ZPL printer language
    auth.py             users, passwords, roles, account lock
    maintenance.py      machines, fitting parts, replacement intervals
    shelf_life.py       expiry tracking
    web_pages.py, web_views.py   the web UI's API (same services; never sends money)
  web/                  stdlib HTTPS server (server.py) and the static web UI (static/*.js, generated meta.js)
  ui/                   DESKTOP UI (only calls services, holds no rules)
    main_window.py      sidebar, top bar, alert banners, page stack
    base.py             Context (session + permissions + database), Page base class, table helpers
    widgets.py, theme.py, icons.py   shared widgets, light / dark theme, icons
    background.py       notification area, background jobs, session timeout
    worker.py           running heavy jobs in a separate thread (so the UI does not freeze)
    pages/              one file per menu page (terminal.py, counting.py, equipment.py…). The Operations page is
                        split: operations.py (setup, form) · operations_defs.py (operation definitions / texts) ·
                        operations_side.py (side list, lot codes) · operations_summary.py (live summary, warnings) ·
                        operations_scan.py (scanning) · operations_save.py (save, undo)
tests/                  pytest tests
tools/                  build, protection, translation checks, device code tool, guide / flowchart generators
docs/                   user guides, build / architecture / developer notes, changelog
```

**Layer rule:** `ui` → `services` → `models/db`. The UI never writes to the database directly; it calls a service
function. So the same rule works identically on the desktop screen, the field terminal, the web UI and in tests.

---

## 3. Data model

| Table | Holds |
|---|---|
| `Product` | product: stock code (SKU), brand + maker code, name, unit, min / max, photos, price (cost permission) |
| `Warehouse`, `Location` | warehouse (ANA, KUCUK, EKIPMAN) and location (`ANA:A1-1`, `ANA:GIRIS`, machine areas) |
| `ProductLocation` | the product's **assigned shelves** — it can only be put on these |
| `Movement` | the **movement ledger**: type, product, quantity, from, to, lot, operation no (`op_id`), user, time, expiry, seal |
| `StockBalance` | current stock table (for speed). Can be rebuilt from the ledger; compared on every start |
| `StockCount`, `StockCountLine` | count orders and their lines (the system quantity is stored when counting) |
| `Machine`, `MachinePart` | machines / lines, nameplate data, fitting parts and their replacement intervals |
| `Equipment`, `EquipmentLog` | equipment register and its history (information only) |
| `User`, `AuditLog`, `UserSession` | users, the audit log (sign-in, permission changes, settings…), one session per user |
| `PickValue`, `Supplier` | shared lists |
| `Setting` | app settings (key → value) |

The schema version is kept in `PRAGMA user_version` (currently 27). When a new version starts, `db.migrate()` adds
missing columns and runs the migrations in order; **an automatic backup is taken before migrating**.

---

## 4. Stock flow (the lot code drives everything)

```
Goods arrived ──────────► ANA:GIRIS  every package = one LOT CODE (e.g. 26110308390001: date-time + the day's package
                               │      number), its label is printed at receipt; several packages: receive_packages (one op_id)
                               │
                        Put on shelf (putaway): ONLY with a lot code, and the WHOLE lot goes to the shelf
                               │      (old stock without a lot first gets a code with assign_lot)
                               ▼
                        ANA:H6-4 [lot]  ──Send to line-side store (transfer)──►  KUCUK shelf / another assigned shelf
                               │
                     Give to area (area_out, only from the line-side store) ──► machine / line area
                               │                     │
                           Used (issue)        Bring back unused (area_close) ──► back to receiving → shelf
```

Every operation is one function in `services/stock.py` (`receive`, `putaway`, `transfer`, `to_area`, `area_take`,
`issue`…). They all end by calling `move()`. `move()`:

1. Checks that the source has enough stock (otherwise `InsufficientStock`); without a given lot the **oldest lot goes
   first** (FIFO), split over several lots if needed.
2. Checks that the target is one of the product's assigned shelves (otherwise `StockError`).
3. Writes one or more `Movement` rows. They all carry the same `op_id`; **Undo** cancels them all with counter-entries
   by that number.
4. Updates `StockBalance` in the same transaction.

The rules exist in the code as **guards**, not in the UI. Examples: one lot cannot be in two locations, addressed
stock cannot be addressed again, the source location never appears in the target list, no negative stock.

### Why stock never gets corrupted: six layers

| Layer | Where | What it does |
|---|---|---|
| Permissions | `authz.py` | every writing service function checks the role with `@authz.needs(...)` (even if the screen is bypassed). The role is bound to the session opened with `ctx.scope()`; system jobs without a role (background, setup, import) are free |
| Service checks | `stock.py` | insufficient stock, wrong shelf, double addressing, a lot-less / split package going to a shelf (`_giris_lot`: the path from receiving to ANY shelf) → nothing is written |
| Transaction integrity | `db.session_scope` | all movements of an operation are written together or not at all (`BEGIN IMMEDIATE`) |
| Database triggers | `db.install_guards` | movements and the audit log cannot be updated / deleted |
| Seal chains | `seal.py` | separate HMAC chains for the ledger and the audit log; outside changes / deletions / insertions are detected |
| Audit | `audit.py`, `verify_balances` | ledger vs current stock and both seal chains are compared; differences are reported. **Never silently fixed.** |

**How the tests force these layers:** `test_authz.py` (role × operation matrix + every writing stock function is
guarded), `test_invariants.py` (random operation sequences; long run: `WMS_FUZZ_SEEDS=150 WMS_FUZZ_STEPS=300 python -m
pytest tests/test_invariants.py`), `test_migrations.py` (upgrade from every old schema version), `test_e2e_flow.py`
(an operator's whole day, through the screens). The test environment turns an uncaught error in a signal handler into
that test's failure (instead of a silent crash).

**Reason codes:** undo requires a reason from a fixed list (`stock.CANCEL_REASONS`; the notification's Undo uses
`QUICK_UNDO`), usage asks "what for" from a fixed list (`config.USE_REASONS`). Report: Reports → Undo reasons.

---

## 5. Counting

`services/counting.py`. Only an administrator / engineer **opens** a count (OPEN). The operator counts **blind** (does
not see the system quantity) and submits it (COUNTED). Without a difference the count closes by itself. With a
difference the person who opened it approves; the approver cannot be the counter (two-person rule). If the stock
changed after the count, that line is not applied (STALE) and a recount opens by itself. So an old count can never
overwrite current stock.

---

## 6. How the UI is built

- **Menu:** `wms/navigation.py` → `NAV`: `(key, title, icon, required permission, module, class)` and `SECTIONS`
  (sidebar groups). `HOSTED` lists pages shown inside another page (Address transfer in Operations, Audit log in
  Users, Web server in Settings) when the user can open both; links to them open the host. The administrator chooses
  each user's pages (`pages_for`). Pages are loaded on first click (fast start-up).
- **Context** (`ui/base.py`): the signed-in user, permission queries such as `ctx.can("operate")`, a database session
  with `ctx.scope()`, the `ctx.data_changed` signal.
- **Live update:** after an operation is saved `ctx.data_changed.emit()` is called; open pages, side lists, drop-downs
  and the alert banner refresh themselves.
- **Page** base: every page has `title`, `subtitle`, `refresh()`; a hidden page is marked "dirty" and refreshed when
  shown (no useless queries). `Page.embed()` shows a page inside another one (no own title / margins).
- **Only valid options:** drop-downs are filled with allowed values from the services (e.g. `stock.allowed_targets` →
  only the product's assigned shelves). A wrong choice is impossible from the start.
- **No free text:** names (brand, supplier, technical values, people, places) come from shared lists (`PickCombo`,
  `picklists.canonical`).
- **Heavy jobs** (start-up check, consistency check) run in a separate thread with `worker.run_async`. Large tables use
  plain cells (an editor only while editing), never a widget per cell.
- **Theme:** `theme.py` keeps colours in one place under names like `@primary`, `@surface`; light / dark theme and the
  accent colour change there. `tools/web_meta.py` generates the web UI's colours, icons and page texts from it.
- **Field terminal** (`pages/terminal.py`): three modes for use at the machine — Give to area (`stock.to_area`),
  Used (from the area `area_take(consume=True)`, from a shelf `issue`), Bring back (`area_take(consume=False)`).
  Scan → check → quantity → save.

---

## 7. Two languages (Turkish / English)

Source texts are Turkish. When English is chosen, `i18n.install()` wraps Qt's text functions (setText, setToolTip,
titles, message boxes…) and translates the text from the `i18n_en_ui.py` dictionary. Page code knows nothing about the
language. Texts with variables are translated by pattern: `Lisansın süresi {} tarihinde doldu || The license expired on {}`.

`tests/test_i18n.py` opens the app in English and **visits every page**; if an untranslated text remains the test
fails. When you add a text, add a `Türkçe || English` line to the dictionary. Web texts live in `L.*` in
`wms/web/static/pages.js` and use the same dictionary.

---

## 8. Labels

- `label_content.py`: what goes on a label (product, lot, expiry, print date; equipment and location labels are the
  "simple" kinds) and **Code128** barcode encoding (code sets B / C, check digit). The layout is defined in one place.
- `ui/label_render.py`: draws the same layout on a Windows printer / the screen / PDF.
- `zpl.py`: turns the same layout into the Zebra printer language (ZPL `^BC`). Both outputs look the same.
- Operations run on the **lot barcode**; the QR carries the same code plus information.

---

## 9. Background, security, sessions

- When the window closes the session ends, but the app keeps running in the **notification area**: daily backup,
  backup copy (network / USB), email summary, critical stock notifications (`ui/background.py`).
- Passwords are never stored in plain text; a random-salted **scrypt** hash is kept (`security.py`); after 5 wrong
  attempts the account is locked for 5 minutes.
- On an unused computer the session ends after `session_idle_min` (default 30 min).
- One session per user (desktop or web); administrators are not limited (`services/sessions.py`).
- If the app is already open, a second start brings the open one to the front instead of a new copy.

---

## 10. Code protection and device lock

**Code protection** (`tools/protect_build.py` + `wms_loader.py`):
1. Every `wms/*.py` file is compiled with `-OO` (docstrings / asserts removed), local variable names are obfuscated.
2. Everything is packed into one archive, encrypted with **a random key unique to each build** and sealed with an HMAC
   → `app.bin`.
3. The package contains no `.py` / `.pyc`. On start `wms_loader` verifies the seal (it does not open if a single byte
   changed), does not run with a debugger attached, and decrypts the code only in memory.

**Device lock** (`wms/license.py`): the device code is derived from the Windows machine ID. Activation code = the
vendor's Ed25519 signature over (device code + customer name) (`WMS3-…`, the name is inside the code; old `WMS2-…`
codes still work); the app only contains the public key (`LICENSE_PUBKEY`), the private key stays with the vendor
(`..\wms_vendor\license_signing.key`). A code does not work on another computer, a copied app does not open. Old short
codes only work on the devices in the `LEGACY` list. Codes are generated with `tools\Cihaz Kodu.bat`. This check only
runs in the packaged build; it is off during development and in tests.

---

## 11. Run, test, build

Development environment: Python 3.13 (e.g. a conda environment: `<conda>\envs\<env>\python.exe`; `python` on PATH may
be a different one).

```powershell
# run the app from source (with the sample factory data)
python run.py --db sqlite:///C:/Users/<name>/.wms/sample_factory.db

# all tests (~4–5 min)
python -m pytest -q

# one file
python -m pytest -q tests/test_counting.py

# setup file (with the app closed!)
.\build.ps1
```

`build.ps1` runs in order: tests → code protection (`app.bin`) → PyInstaller → package self-test (`selftest`) → Inno
Setup. Output: `dist\WarehouseManagement\`, `dist\WarehouseManagement-Setup-<version>.exe` and `release\<version>\`.

---

## 12. When you add something

**A new stock operation:**
1. Write the function in `services/stock.py`; change stock only through `move()`.
2. Check the rules (allowed location, enough stock, lot) **in the service**; raise `StockError` on failure.
3. Write tests under `tests/`: the successful flow + every forbidden case + `verify_balances` clean afterwards.
4. Call the service from the UI, then `ctx.data_changed.emit()`.

**A new page:**
1. A class derived from `Page` in `wms/ui/pages/new.py` (`title`, `subtitle`, `refresh`).
2. Add it to `NAV` and `SECTIONS` in `wms/navigation.py` (4th field if a permission is needed).
3. Add the new texts to `i18n_en_ui.py`; `test_i18n` must pass. For the web, add the route in `pages.js` and run
   `tools/web_meta.py`.

**A schema change:** add the column in `models.py`; a simple column goes into `db._NEW_COLUMNS`, a data conversion
gets a new migration step; append it to `MIGRATIONS` (never renumber old steps). Never write to the movement ledger
outside the ORM (the seal chain breaks).

**Golden rules:**
- Never fix stock silently; show the difference, the user decides.
- Do not use `assert` for checks in app code (removed by `-OO` in the package); write `if … raise`.
- In lists show only the options that are valid for that operation.
- Code, comments, file names, log messages, commit messages and GitHub texts are in English; UI texts are Turkish with
  an English translation.

---

## 13. Common issues

| Symptom | Cause / fix |
|---|---|
| Sign-in says "wrong user name or password" | Another database may be open. Which file do the `WMS_DB` environment variable or `--db` point to? After changing it, quit the app **completely** (notification area → Exit). |
| Build fails with `PermissionError … dist\…` | The app is running from the `dist` folder; close it and build again. |
| `qt.gui.icc: fromIccProfile…` | A harmless colour profile warning; the app now hides this line. |
| Tests cannot load SQLAlchemy's `.pyd` | Windows Smart App Control blocks the unsigned module; `wms_loader.prefer_pure_sqlalchemy()` uses the pure-Python version. |
| Settings → consistency says "seal broken" | The database was changed outside the app; go back to the last good backup before the change. |
