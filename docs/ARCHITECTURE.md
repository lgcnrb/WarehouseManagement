# Architecture

## Layers

```
ui/            PyQt6 pages, dialogs, widgets — no business rules, they call the services
  base.Context   session (scope), permissions (can), notifications (ok / fail / warn), data_changed signal
services/      business rules — know nothing about Qt, only take an SQLAlchemy Session
  stock          movement ledger, lots, FIFO, transfers, machine area, undo, counting, balance table
  catalog        categories, products, stock code (SKU, given by the system), technical properties; the factory's IFS
                 code is separate (Product.ifs): optional, approved by the administrator (permission "ifs"), seen by everyone.
                 Without an approved code the administrator (nobody else) gets a banner and a critical warning on operations;
                 nothing is stopped. product_dict has
                 ifs_code / ifs_state (never "ifs": it goes back to save_product and would approve a waiting code)
  auth           users, permissions, audit log
  reports / report_builder   dashboard and maintenance reports (read only)
  labels / label_templates   QR content, label templates
  equipment      equipment register (information only, never stock)
  excel_setup    product definitions (no stock) and machines from Excel: check → confirm → save all or nothing; templates;
                 pictures are written first (stage_photos), then linked in the same transaction as the products
  excel_pictures which cell each picture of a sheet belongs to (in-cell "rich value" and floating pictures)
  full_load      the one-time load of shelves, products, photos, stock, limits and machines from one workbook; the same
                 workbook can be downloaded at any time. Password → rehearsal on a copy → full backup → one transaction →
                 file = balance = ledger and both seals are compared (otherwise everything is rolled back)
  snapshot       full backup (database + photos) as one verified zip in two places, the second outside the data folder
  reset          replaces the database with a separately prepared and verified one; restore with the password
  importer / belts / demo    exports; belt sample data; sample data
web/           built-in HTTPS server + static web UI (same services as the desktop)
models.py      tables
db.py          connection, schema migrations, database guards, backups, health check
errors.py      DomainError hierarchy
```

Rule: UI → services → models. Services never import the UI. Every user operation runs in one `session_scope`
(all or nothing).

## Invariants and where they are enforced

| Invariant | Service (`stock.move`) | Database (trigger) |
|---|---|---|
| The movement ledger is append-only; a correction = a counter-entry (REVERSE) | undo: `reverse_movement` | `trg_movement_no_update`, `trg_movement_no_delete` |
| Quantity > 0, a movement has a source or a target | validation | `trg_movement_qty_positive`, `trg_movement_has_side` |
| Stock never goes negative | insufficient-stock check | `trg_balance_*_non_negative` |
| Stock is loaded once, before any other movement; a load without stock closes nothing | `full_load.status` | `trg_movement_load_once`, `trg_audit_load_once`, `trg_audit_load_has_stock` |
| A lot code is in one location at a time | one-location rule, sub-lots | `trg_balance_lot_one_place_ins/_upd` |
| The movement type is known and matches its direction (receipt only in, issue only out, a move between two different locations) | one type per function | `trg_movement_type_known`, `trg_movement_direction` |
| Machine area rules (give to area → area only; bring back ← area only; no direct receipt into an area / in transit) | `to_area`, `close_area` | `trg_movement_area_kinds` |
| A product only goes onto its assigned shelves | `_check_address` (before writing) | `trg_movement_defined_address` |
| No stock moves in or out of a shelf while it is being counted | `stock.move`, `counting` | `trg_movement_counting_shelf` |
| An inactive shelf cannot be used; a shelf with stock cannot be deactivated | `stock.get_location`, `set_location_active` | `trg_movement_inactive_location`, `trg_location_deactivate` |
| Price history cannot be edited or deleted | `catalog.save_product` | `trg_price_change_no_update`, `trg_price_change_no_delete` |
| A big count difference is never applied without approval; the approver ≠ the counter; a stale count is not applied | `counting.submit / approve` | — |
| Reservations do not move stock | `reservations` (never writes the ledger / balances) | — |
| The audit log cannot be deleted / changed | — | `trg_audit_no_update`, `trg_audit_no_delete` |
| The current stock table = the ledger | `_record` in the same transaction | background watch (hourly), Settings → consistency check |

**Layers of stock safety**
1. UI: only valid options are listed; a summary before saving; the button is locked while saving; after a rejection the
   form reloads with current stock; a warning for a receipt within the last 30 minutes (so one delivery is not entered
   twice).
2. Service: every rule is checked before writing; operations with several movements are one database transaction (all
   or nothing).
3. Database: triggers (table above) — neither a code bug nor an outside edit can write wrong stock.
4. Watch: an hourly background check of ledger ↔ stock table and an error-level audit; problems are reported at once.
5. Tests: `test_stock_integrity.py` — random area-heavy flows + undoing random old operations, concurrent issues (no
   overselling), failures in the middle of an operation (no half-written record); `test_invariants.py`;
   `test_counting.py` — ledger = balance in random count / approve / reject / issue / undo flows.

The service layer stops early with a clear message; triggers are the last line of defence (a code bug or an outside
edit of the database). Trigger messages start with `WMS:`; `errors.guard_message` turns them into a user message, the
app does not close and nothing is saved.

The only exception: `rebuild_balances` suspends the stock table guards for its own transaction only, to mirror ledgers
left by old versions as they are (negative lot balances, a lot in two locations).

## Concurrency

SQLite WAL + `BEGIN IMMEDIATE` for every operation: no other computer can get in between the "is there enough stock?"
check and the write. The lock is waited for 15 s; if that is exceeded the operation is not saved and the user is told.
On a database in a network folder the classic rollback journal is used instead of WAL.

## Schema migrations

`db.MIGRATIONS` is an ordered list; the version is kept in `PRAGMA user_version` (currently 37).

- A new change = a new `(version, name, function)` step at the end of the list. Steps are written to be re-runnable.
- A new **table**: models.py (create_all creates it) + a migration step for old databases. A new **column**:
  models.py + `_NEW_COLUMNS` + a migration step calling `_add_missing_columns` (create_all does not add columns to an
  existing table).
- If one is forgotten `missing_columns()` finds the difference: the health check says "Schema does not match the
  model", and `test_schema_matches_models` fails.
- Old Usage & return records from before `op_id` are grouped on undo only by the same product + area + moment + user
  and an empty `op_id` (so no other operation is included); new records are always grouped by `op_id`.
- An undo (REVERSE) record cannot be undone (on purpose): an operation undone by mistake is entered again, both records
  stay as a trace.
- When there is data an automatic backup is taken before migrating (`~/.wms/backups/pre_migration`).
- If the database is at a **newer** schema than the app (different versions on a network), the app stops without
  writing anything: `SchemaVersionError`.

## Errors

- `DomainError` (StockError, CatalogError, AuthError, ImportError_, EquipmentError …): a business rule; the message is
  shown to the user.
- `DataGuardError`: a database guard.
- Everything else is an "unexpected error": the app stays open, details go to `error.log` and `logs/wms.log`.

## Start-up order

`make_engine` → `init_db` (tables, default warehouses, migrations, guards, settings such as the currency) →
`health_check` (file integrity, foreign keys, guards) → daily automatic backup → sign-in.

## Tests

`tests/test_architecture.py` checks the guards, migrations and the error hierarchy; `test_services.py` the business
rules; `test_reports_labels.py` reports and labels; `test_ui_smoke.py` the screens; `test_web.py` the web UI. The
whole suite also runs on GitHub Actions for every push.

## Protection layers (packaged build)

| Layer | Where | What it does |
|---|---|---|
| Encrypted code archive | `tools/protect_build.py`, `wms_loader.py` | -OO compile, local name obfuscation, encryption with a per-build key + HMAC seal; no source / plain .pyc in the package |
| Integrity + debugger | `wms_loader.install` | a changed archive or an attached debugger → the app does not start |
| Device lock | `wms/license.py`, `tools/activation_codes.py` | an activation code specific to the device code (MachineGuid), signed with the vendor's Ed25519 key (only the public key is in the app); does not open without a code / on another PC; no trial, expiry or edition; enforced only in the package |
| Ledger seal | `wms/seal.py` | every movement carries an HMAC linked to the previous one; outside changes / deletions / insertions are detected |
| Session timeout | `ui/background.py` | the session ends when the computer is not used (written to the audit log) |

Tests: `test_protection.py` (the archive runs without the source, tampering is rejected), `test_license.py` (RFC 8032
vector), `test_seal.py`, `test_session_idle.py`. Long read-only checks run in the background via `ui/worker.run_async`.
