---
name: schema-migration
description: Add a database column/table or a data migration the project's way (model + _NEW_COLUMNS + MIGRATIONS + test). Use whenever a change needs a new field in the database.
---

# Schema change

1. **Model** (`wms/models.py`): `Mapped[...] = mapped_column(..., default=..., server_default=...)` — text columns
   `String(n)` with `default="", server_default=""`; JSON as `Text` + a property (see `Product.specs`, `Machine.plate`).
2. **Old databases** (`wms/db.py`):
   - add `("table", "column", "SQL DDL with NOT NULL DEFAULT …")` to `_NEW_COLUMNS`;
   - new table: `Base.metadata.tables["name"].create(e, checkfirst=True)` in the step;
   - append the step **after the last one**, next number, English description:
     `MIGRATIONS.append((N, "Short English description", lambda e: _add_missing_columns(e)))`
     (`SCHEMA_VERSION = MIGRATIONS[-1][0]` stays last).
   - data migration: a function `_name(engine)` that first calls `_add_missing_columns(engine)`, works with plain SQL
     on `engine.begin()`, and is safe to run on a database that already has the change.
3. **Services / UI / web**: read and write the field through the service layer only; the web gets it via
   `web_pages.py` / `web_views.py`. Cost-like fields never go to the web.
4. **Test** (`tests/`): the new field saves and reads back; for data migrations build the old state with
   `UPDATE … SET` on a fresh DB and call the migration function directly (example:
   `tests/test_machine_plate_consumable.py::test_legacy_nameplate_columns_migrated`).
5. Run the `test` skill. Mention "veritabanı N. sürüme yükselir, ilk açılışta kendiliğinden" in the report.

Never edit or renumber existing steps: installed databases have already run them.
