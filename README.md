# Warehouse Management — PyQt6

[![Tests](https://github.com/lgcnrb/WarehouseManagement/actions/workflows/tests.yml/badge.svg)](https://github.com/lgcnrb/WarehouseManagement/actions/workflows/tests.yml)

Stock management for a **maintenance / spare-parts store**: main warehouse + line-side store, shelf locations,
lot tracking, usage per machine, blind cycle counts, an equipment register, labels and reports. A Windows
desktop app with a built-in web UI for phones and tablets. The user interface is available in **Turkish and English**
(Settings → General → Language).

> Released under the **MIT License** — Copyright (c) 2026 Selim Birincioğlu (see [LICENSE](LICENSE)). It covers this
> project's own code; third-party components keep their own licences (PyQt6: GPL v3).

**Version 2.5.0.** See the [release notes](docs/RELEASE_NOTES.en.md) and [Windows build instructions](docs/BUILD.md).

## Highlights

- **Stock accuracy first:** stock is never stored, it is computed from an append-only movement ledger; wrong entries
  are undone with counter-entries. Database-level guards, an HMAC seal chain on the ledger and the audit log, and an
  hourly consistency check in the background.
- **Lots:** every goods receipt record gets a 14-digit lot code and a label; putaway, moves, usage and counts
  run by scanning that label — **scan first**: the scanned lot's place opens the right step by itself. A product only
  goes onto its assigned shelves.
- **The flow in plain words:** 1 · Goods arrived → 2 · Put on shelf → 3 · Send to line-side store → 4 · Machine
  (Give to area → Used → Bring back unused); reservations for planned maintenance; address transfer for whole shelves.
- **No free text in operations:** only quantities are typed; names (brands, suppliers, technical values, people,
  places) come from shared lists with look-alike checks.
- **Counting:** shelves are opened for counting by an engineer, counted blind by an operator, approved by a second
  person; a stale count can never overwrite newer stock.
- **Equipment register (information only):** who has what, what is where — measuring instruments, tools, sets;
  label codes, calibration dates with reminders, photos, history, small equipment labels.
- **Machines:** nameplate data and photo, fitting parts, planned replacement intervals with notifications.
- **Reports & labels:** usage, replacement frequency, shortages, expiry, undo reasons (Excel / PDF / print);
  A4 sheets or thermal roll printers (driver or direct ZPL). Costs (with a currency setting: ₺ / $ / €) only for
  administrators and engineers, desktop only.
- **Label design:** separate controls for paper, QR and barcode, appearance, and printing. Show the company name
  on a dedicated line above the part name. Lot barcodes encode the lot code.
- **Web UI:** a built-in HTTPS server (standard library, local certificate authority installed once per device) serves
  the same pages to phones / tablets / browsers on the LAN — the same services and rules as the desktop, a per-user web
  permission, one session per user.
- **Users:** roles (Administrator / Engineer / Operator / Viewer), the pages each user sees are chosen by the
  administrator, a short "Today's work" start screen for operators.
- **Operations:** single instance, background tasks in the notification area (daily backup + backup copy, email
  summary, alerts), signed network updates, field-terminal mode for tablets / handhelds.
- **Protection (packaged build):** encrypted code archive bound to the package files and runtime guard.

## Run from source

```powershell
python -m pip install -r requirements.txt
python run.py --demo        # demo data on an empty database (admin / admin1234)
python run.py               # empty database; the administrator account is created on first start
python run.py --db sqlite:///path/to/warehouse.db
python run.py --selftest    # installation check (does not touch real data)
python tools/factory_sample.py --gun 120   # a larger sample database (invented data)
```

Data folder: `%USERPROFILE%\.wms` (override with `WMS_HOME`). Demo accounts: `admin/admin1234`,
`muhendis/muhendis123`, `operator/operator123`, `izleyici/izleyici123`.

## Tests

```powershell
python -m pip install -r requirements-dev.txt
python -m ruff check
$env:QT_QPA_PLATFORM = "offscreen"
python -m pytest -q          # ~500 tests, a few minutes
```

The suite also runs on GitHub Actions (Windows, Python 3.13) for every push, pull request and version tag.

## Build (Windows installer)

```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

Produces `dist\WarehouseManagement-Setup-<version>.exe` (Inno Setup), its update signature and a portable zip. The build
needs the vendor key files, which are **not** part of this repository: see [docs/BUILD.md](docs/BUILD.md) for the full
build, signing, licensing and support guide.

## Repository layout

| Path | Contents |
|---|---|
| `wms/` | application package — `services/` (business rules), `ui/` (PyQt6 screens), `web/` (HTTPS server + web UI), `models.py`, `db.py`, `navigation.py` |
| `tests/` | pytest suite (stock integrity fuzzing, migrations, UI smoke tests, web, protection, licensing) |
| `tools/` | build & vendor tools (code protection, update signing, activation codes, guide / flowchart / screenshot generators, i18n checks) |
| `docs/` | user guides (TR / EN, Markdown + single-file HTML + screenshots), build, architecture and developer notes, changelog |
| `installer/` | Inno Setup script |
| `.github/workflows/` | CI: the test suite on every push |
| `assets/` | application icon |
| `run.py`, `wms_loader.py`, `wms.spec`, `build.ps1` | launcher, protected loader, PyInstaller spec, build script |

## Documentation

| Document | Language | For |
|---|---|---|
| [docs/USER_GUIDE.en.md](docs/USER_GUIDE.en.md) | English | users (illustrated guide, step-by-step training) |
| [docs/USER_GUIDE.tr.md](docs/USER_GUIDE.tr.md) | Turkish | users (illustrated guide, step-by-step training) |
| [docs/BUILD.md](docs/BUILD.md) | English | build, installation, licensing, support |
| [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md) | English | developers |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | English | architecture overview |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | English | release notes |

Source code, comments, log messages, commit messages and documentation are in English; user-facing texts are Turkish
source strings with an English dictionary (`wms/i18n_en*.py`). Data keys stored in databases and settings (location
codes such as `ANA:GIRIS`, status values, spec keys) stay as they are.

## Keys and secrets

No private key is stored in this repository. The packaged app contains only public keys (license and update
signatures). The private signing keys and the ledger seal keys live on the build computer
(one folder next to the project, `..\wms_vendor\` — see `tools/vendor_paths.py`) and must be backed up separately — without
the seal keys a new build would report every existing customer database as tampered (the build refuses to run).
