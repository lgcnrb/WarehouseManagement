# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
import sqlite3
import sys
import threading
import tempfile
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from unicodedata import combining, normalize

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session

from .config import DATA_DIR, DEFAULT_DB_URL, EMPTY_LOAD, LOAD_ACTION, LOAD_REF
from .models import Base, Location, Setting, Warehouse
from .paths import PRE_MIGRATION, PRE_RESTORE

SMALL_STOCK = "KUCUK:STOK"


def message_search_key(value: str | None) -> str:
    text = normalize("NFKD", (value or "").casefold().replace("ı", "i"))
    return "".join(c for c in text if not combining(c))


DEFAULT_WAREHOUSES = [("ANA", "Ana depo"), ("KUCUK", "Küçük depo"), ("YOLDA", "Yolda (transit)"),
                      ("EKIPMAN", "Ekipman alanı")]
VIRTUAL_LOCATIONS = [("ANA", "GIRIS", "GIRIS"), ("KUCUK", "STOK", "NORMAL"),
                     ("ANA", "KARANTINA", "KARANTINA"), ("YOLDA", "TRANSIT", "TRANSIT"),
                     ("YOLDA", "IADE", "TRANSIT"), ("EKIPMAN", "ALAN", "ALAN")]


def is_network_path(path: str) -> bool:
    """A database on another computer: UNC path (\\\\server\\share\\…) or a mapped network drive (Z:)."""
    if not path or path == ":memory:":
        return False
    p = path.replace("/", "\\")
    if p.startswith("\\\\"):
        return True
    if sys.platform == "win32" and len(p) >= 2 and p[1] == ":":
        import ctypes
        return ctypes.windll.kernel32.GetDriveTypeW(p[:2] + "\\") == 4      # DRIVE_REMOTE
    return False


def make_engine(url: str | None = None):
    from . import paths
    url = paths.resolve_db(url) if url else DEFAULT_DB_URL      # --db with an old folder / file name still works
    if url.startswith("sqlite:///") and ":memory:" not in url:
        Path(url.replace("sqlite:///", "", 1)).parent.mkdir(parents=True, exist_ok=True)
    is_sqlite = url.startswith("sqlite")
    engine = create_engine(url, connect_args={"timeout": 15} if is_sqlite else {})
    if is_sqlite:
        # WAL needs shared memory on one machine: on a network folder (several computers, one database) it can lose
        # writes or corrupt the file. There the classic rollback journal (DELETE) is used, which works with file locks.
        journal = "DELETE" if is_network_path(url.replace("sqlite:///", "", 1)) else "WAL"

        @event.listens_for(engine, "connect")
        def _pragmas(conn, _):  # noqa: ANN001
            conn.isolation_level = None      # BEGIN is written by the event below, not by the sqlite3 driver
            cur = conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            conn.create_function("wms_message_search", 1, message_search_key, deterministic=True)
            cur.execute(f"PRAGMA journal_mode={journal}")
            cur.close()

        open_tx = threading.local()

        @event.listens_for(engine, "begin")
        def _begin(conn):  # noqa: ANN001
            # Nested-transaction check: while a write transaction is open on the same thread, a second one cannot get BEGIN
            # IMMEDIATE; it would wait 15 s and fail with "database is locked". That is a code bug; report it at once and clearly.
            live = [c for c in getattr(open_tx, "conns", []) if c is not conn and not c.closed and c.in_transaction()]
            if live:
                raise NestedTransactionError("İç içe veritabanı işlemi: açık bir işlem sürerken aynı yerde ikincisi "
                                             "açıldı (kilitlenirdi). Dış işlem bitince çalıştırılmalı.")
            open_tx.conns = [conn]
            # The write lock is taken at the start of the transaction: between the "is there enough stock?" check and writing
            # the movement no other app instance can get in (two computers using the same database).
            conn.exec_driver_sql("BEGIN IMMEDIATE")
    return engine


class NestedTransactionError(RuntimeError):
    """Nested write transaction on the same thread (a code bug; leads to a deadlock)."""


# SCHEMA CHANGE RULE (think of it as a single place):
#   - New TABLE   → add to models.py; create_all builds it. Add a step to MIGRATIONS for old databases.
#   - New COLUMN  → add to models.py + a row in _NEW_COLUMNS below + a MIGRATIONS step calling `_add_missing_columns`
#                   (create_all does not add columns to an existing table).
#   - If forgotten: `missing_columns()` finds the difference; the health check reports it, the test (test_schema_matches_models) fails.
_NEW_COLUMNS = [
    ("supplier", "active", "BOOLEAN NOT NULL DEFAULT 1"),
    ("movement", "unit_cost", "REAL"),
    ("movement", "usage_unit", "VARCHAR(30)"),
    ("movement", "cost_currency", "VARCHAR(3)"),
    ("movement", "machine_id", "INTEGER"),
    ("movement", "machine_line", "VARCHAR(60)"),
    ("product", "photo2", "VARCHAR(200) NOT NULL DEFAULT ''"),
    ("product", "photo3", "VARCHAR(200) NOT NULL DEFAULT ''"),
    ("machine_part", "interval_days", "INTEGER"),
    ("machine", "year", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("machine", "asset_no", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("machine", "power", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("machine", "voltage", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("machine", "current", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("machine", "frequency", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("machine", "air", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("machine", "weight", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("machine", "photo", "VARCHAR(200) NOT NULL DEFAULT ''"),
    ("machine", "plate_json", "TEXT NOT NULL DEFAULT '{}'"),
    ("app_user", "pages_json", "TEXT"),
    ("product", "consumable", "VARCHAR(60) NOT NULL DEFAULT ''"),
    ("product", "inactive_reason", "VARCHAR(240) NOT NULL DEFAULT ''"),
    ("category", "prefix", "VARCHAR(6) NOT NULL DEFAULT ''"),
    ("category", "family", "VARCHAR(80) NOT NULL DEFAULT ''"),
    ("product", "sku", "VARCHAR(20)"),
    ("movement", "batch", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("movement", "op_id", "VARCHAR(32) NOT NULL DEFAULT ''"),
    ("movement", "receiver", "VARCHAR(60) NOT NULL DEFAULT ''"),
    ("movement", "work_order", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("movement", "order_no", "VARCHAR(30) NOT NULL DEFAULT ''"),
    ("product", "photo", "VARCHAR(200) NOT NULL DEFAULT ''"),
    ("product", "shelf_life_months", "INTEGER NOT NULL DEFAULT 0"),
    ("product", "has_expiry", "BOOLEAN"),
    ("stock_count", "status", "VARCHAR(10) NOT NULL DEFAULT 'CLOSED'"),     # old counts are considered closed
    ("stock_count", "opened_by", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("stock_count", "counted_at", "DATETIME"),
    ("stock_count", "closed_by", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("stock_count", "closed_at", "DATETIME"),
    ("movement", "expiry", "DATE"),
    ("movement", "seal", "VARCHAR(64) NOT NULL DEFAULT ''"),
    ("app_user", "web_access", "BOOLEAN NOT NULL DEFAULT 0"),            # web UI permission (off for everyone)
    ("audit_log", "seal", "VARCHAR(64) NOT NULL DEFAULT ''"),
    ("machine", "station", "VARCHAR(60) NOT NULL DEFAULT ''"),
    ("machine", "maker", "VARCHAR(60) NOT NULL DEFAULT ''"),
    ("machine", "model", "VARCHAR(80) NOT NULL DEFAULT ''"),
    ("machine", "serial", "VARCHAR(60) NOT NULL DEFAULT ''"),
    ("product", "ifs", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("product", "ifs_request", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("product", "ifs_request_by", "VARCHAR(40) NOT NULL DEFAULT ''"),
    ("product", "ifs_request_at", "DATETIME"),
    ("product_barcode", "legacy", "BOOLEAN NOT NULL DEFAULT 0"),
    ("location", "active", "BOOLEAN NOT NULL DEFAULT 1"),
    ("user_message", "reply_to", "INTEGER REFERENCES user_message(id) ON DELETE SET NULL"),
    ("app_user", "general_chat_seen", "INTEGER NOT NULL DEFAULT 0"),
]


def missing_columns(engine) -> list[str]:
    """Tables / columns in the model but not in the database ("table.column"). Empty list = schema matches the model."""
    if engine.url.get_backend_name() != "sqlite":
        return []
    out = []
    with engine.connect() as c:
        for name, table in Base.metadata.tables.items():
            have = {r[1] for r in c.exec_driver_sql(f"PRAGMA table_info({name})")}
            if not have:
                out.append(f"{name} (tablo)")
                continue
            out += [f"{name}.{col.name}" for col in table.columns if col.name not in have]
    return out


def _add_missing_columns(engine, *, backup: bool = True):
    """Adds missing columns. If something must be added, takes an automatic backup into the data folder first."""
    if engine.url.get_backend_name() != "sqlite":
        return
    with engine.connect() as c:
        missing = [(t, col, ddl) for t, col, ddl in _NEW_COLUMNS
                   if col not in {r[1] for r in c.exec_driver_sql(f"PRAGMA table_info({t})")}]
    if missing and backup and engine.url.database and engine.url.database != ":memory:":
        _kept_backup(engine, PRE_MIGRATION)
    with engine.begin() as c:
        for table, col, ddl in missing:
            c.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")
        c.exec_driver_sql("CREATE UNIQUE INDEX IF NOT EXISTS ux_product_sku ON product(sku)")
        c.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_movement_batch ON movement(batch)")
        c.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_movement_op_id ON movement(op_id)")
        # for report / last movement / cancellation-check queries on a large ledger
        c.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_movement_product_ts ON movement(product_id, ts)")
        c.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_movement_type_ts ON movement(type, ts)")
        c.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_movement_user_ts ON movement(user, ts)")
        c.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_movement_ref ON movement(ref)")
        # only the few records with an expiry date: the alerts look for them after every save
        c.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_movement_expiry ON movement(batch, expiry, product_id) "
                          "WHERE expiry IS NOT NULL")


# ---------------- database-level guards ----------------
# Even with a bug in the application code, or an attempt to change the database from outside (DB Browser etc.),
# the basis of the stock count must not break: the movement ledger is append-only, quantities are positive, current
# stock never goes negative, the audit log cannot be deleted. Messages start with "WMS:" (shown via errors.guard_message).
GUARDS = {
    "trg_price_change_no_update": """
        CREATE TRIGGER IF NOT EXISTS trg_price_change_no_update BEFORE UPDATE ON price_change
        BEGIN SELECT RAISE(ABORT, 'WMS: Fiyat geçmişi değiştirilemez'); END""",
    "trg_price_change_no_delete": """
        CREATE TRIGGER IF NOT EXISTS trg_price_change_no_delete BEFORE DELETE ON price_change
        BEGIN SELECT RAISE(ABORT, 'WMS: Fiyat geçmişi silinemez'); END""",
    # a shelf that is out of use: nothing goes in or out (undo included)
    "trg_movement_inactive_location": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_inactive_location BEFORE INSERT ON movement
        WHEN EXISTS (SELECT 1 FROM location WHERE id IN (NEW.from_loc_id, NEW.to_loc_id) AND active = 0)
        BEGIN SELECT RAISE(ABORT, 'WMS: Bu adres kullanımdan kaldırılmış; işlem yapılamaz'); END""",
    "trg_location_deactivate": """
        CREATE TRIGGER IF NOT EXISTS trg_location_deactivate BEFORE UPDATE OF active ON location
        WHEN NEW.active = 0 AND EXISTS (SELECT 1 FROM stock_balance WHERE location_id = NEW.id AND qty <> 0)
        BEGIN SELECT RAISE(ABORT, 'WMS: Stoğu olan adres kullanımdan kaldırılamaz'); END""",
    "trg_movement_no_update": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_no_update BEFORE UPDATE ON movement
        BEGIN SELECT RAISE(ABORT, 'WMS: Hareket defteri değiştirilemez; yanlış kayıt iptal (ters kayıt) ile düzeltilir'); END""",
    "trg_movement_no_delete": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_no_delete BEFORE DELETE ON movement
        BEGIN SELECT RAISE(ABORT, 'WMS: Hareket defterinden kayıt silinemez'); END""",
    "trg_movement_qty_positive": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_qty_positive BEFORE INSERT ON movement
        WHEN NEW.qty IS NULL OR NEW.qty <= 0
        BEGIN SELECT RAISE(ABORT, 'WMS: Hareket miktarı 0''dan büyük olmalı'); END""",
    "trg_movement_has_side": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_has_side BEFORE INSERT ON movement
        WHEN NEW.from_loc_id IS NULL AND NEW.to_loc_id IS NULL
        BEGIN SELECT RAISE(ABORT, 'WMS: Hareketin kaynağı veya hedefi olmalı'); END""",
    # (only stock.rebuild_balances writes and deletes the '_guard_rebuild' setting inside the same transaction, to mirror
    #  negative balances of an old ledger as they are; this key never exists during live operations)
    "trg_balance_ins_non_negative": """
        CREATE TRIGGER IF NOT EXISTS trg_balance_ins_non_negative BEFORE INSERT ON stock_balance
        WHEN NEW.qty < -0.0005 AND NOT EXISTS (SELECT 1 FROM setting WHERE key = '_guard_rebuild')
        BEGIN SELECT RAISE(ABORT, 'WMS: Stok eksiye düşemez'); END""",
    "trg_balance_upd_non_negative": """
        CREATE TRIGGER IF NOT EXISTS trg_balance_upd_non_negative BEFORE UPDATE ON stock_balance
        WHEN NEW.qty < -0.0005 AND NEW.qty < OLD.qty
             AND NOT EXISTS (SELECT 1 FROM setting WHERE key = '_guard_rebuild')
        BEGIN SELECT RAISE(ABORT, 'WMS: Stok eksiye düşemez'); END""",
    # --- a movement's type must match its direction / location type (a code bug cannot write wrong stock) ---
    "trg_movement_type_known": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_type_known BEFORE INSERT ON movement
        WHEN NEW.type NOT IN ('RECEIVE','PUTAWAY','ISSUE','TRANSFER_OUT','TRANSFER_IN','RETURN_OUT','RETURN_IN',
                              'RETURN_USE','ADJUST','REVERSE','AREA_OUT','AREA_RETURN','BATCH_ASSIGN','BATCH_SPLIT',
                              'TRANSIT_SPLIT')
        BEGIN SELECT RAISE(ABORT, 'WMS: Bilinmeyen hareket türü'); END""",
    "trg_movement_direction": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_direction BEFORE INSERT ON movement
        WHEN (NEW.type IN ('RECEIVE','RETURN_USE') AND (NEW.from_loc_id IS NOT NULL OR NEW.to_loc_id IS NULL))
          OR (NEW.type = 'ISSUE' AND (NEW.from_loc_id IS NULL OR NEW.to_loc_id IS NOT NULL))
          OR (NEW.type IN ('PUTAWAY','TRANSFER_OUT','TRANSFER_IN','RETURN_OUT','RETURN_IN','AREA_OUT','AREA_RETURN',
                           'TRANSIT_SPLIT')
              AND (NEW.from_loc_id IS NULL OR NEW.to_loc_id IS NULL OR NEW.from_loc_id = NEW.to_loc_id))
          OR (NEW.type IN ('BATCH_SPLIT','BATCH_ASSIGN') AND NEW.from_loc_id IS NOT NULL AND NEW.to_loc_id IS NOT NULL)
        BEGIN SELECT RAISE(ABORT, 'WMS: Hareketin yönü türüyle uyuşmuyor (giriş / çıkış / taşıma)'); END""",
    "trg_movement_area_kinds": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_area_kinds BEFORE INSERT ON movement
        WHEN (NEW.type = 'AREA_OUT' AND ((SELECT kind FROM location WHERE id = NEW.to_loc_id) <> 'ALAN'
                                         OR (SELECT kind FROM location WHERE id = NEW.from_loc_id) IN ('ALAN','TRANSIT')))
          OR (NEW.type = 'AREA_RETURN' AND ((SELECT kind FROM location WHERE id = NEW.from_loc_id) <> 'ALAN'
                                            OR (SELECT kind FROM location WHERE id = NEW.to_loc_id) IN ('ALAN','TRANSIT')))
          OR (NEW.type IN ('RECEIVE','RETURN_USE') AND (SELECT kind FROM location WHERE id = NEW.to_loc_id) IN ('ALAN','TRANSIT'))
          OR (NEW.type = 'ISSUE' AND (SELECT kind FROM location WHERE id = NEW.from_loc_id) = 'TRANSIT')
        BEGIN SELECT RAISE(ABORT, 'WMS: Bu hareket bu adres türünde yapılamaz (alan / yol kuralları)'); END""",
    # --- assigned location: if the product has an assignment in the warehouse it only goes to that shelf (the service
    #     creates the assignment at the first putaway; except undo / lot split in the same place) ---
    "trg_movement_defined_address": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_defined_address BEFORE INSERT ON movement
        WHEN NEW.to_loc_id IS NOT NULL
         AND NEW.type NOT IN ('REVERSE','BATCH_SPLIT','BATCH_ASSIGN','TRANSIT_SPLIT')
         AND (NEW.from_loc_id IS NULL OR NEW.from_loc_id <> NEW.to_loc_id)
         AND (SELECT kind FROM location WHERE id = NEW.to_loc_id) = 'NORMAL'
         AND NOT EXISTS (SELECT 1 FROM setting WHERE key = '_guard_rebuild')
         AND EXISTS (SELECT 1 FROM product_location pl JOIN location l ON l.id = pl.location_id
                     WHERE pl.product_id = NEW.product_id
                       AND l.warehouse_id = (SELECT warehouse_id FROM location WHERE id = NEW.to_loc_id))
         AND NOT EXISTS (SELECT 1 FROM product_location
                         WHERE product_id = NEW.product_id AND location_id = NEW.to_loc_id)
        BEGIN SELECT RAISE(ABORT, 'WMS: Ürün bu rafa tanımlı değil (tanımlı adres kuralı)'); END""",
    # --- a shelf being counted: nothing goes in or out, except the approval of that very count (ADJUST, ref SAYIM-<id>) ---
    "trg_movement_counting_shelf": """
        CREATE TRIGGER IF NOT EXISTS trg_movement_counting_shelf BEFORE INSERT ON movement
        WHEN NOT EXISTS (SELECT 1 FROM setting WHERE key = '_guard_rebuild')
         AND EXISTS (SELECT 1 FROM stock_count c WHERE c.status IN ('OPEN','COUNTED')
                     AND c.location_id IN (NEW.from_loc_id, NEW.to_loc_id)
                     AND NOT (NEW.type = 'ADJUST' AND NEW.ref = 'SAYIM-' || c.id))
        BEGIN SELECT RAISE(ABORT, 'WMS: Bu rafta açık sayım var; sayım bitene ya da kapatılana kadar stok girip çıkamaz'); END""",
    # --- a lot code is in only one location at a time (except unlotted ''); decreasing updates are free ---
    "trg_balance_lot_one_place_ins": """
        CREATE TRIGGER IF NOT EXISTS trg_balance_lot_one_place_ins BEFORE INSERT ON stock_balance
        WHEN NEW.batch <> '' AND NEW.qty > 0.0005
             AND NOT EXISTS (SELECT 1 FROM setting WHERE key = '_guard_rebuild')
             AND EXISTS (SELECT 1 FROM stock_balance b WHERE b.product_id = NEW.product_id AND b.batch = NEW.batch
                         AND b.location_id <> NEW.location_id AND b.qty > 0.0005)
        BEGIN SELECT RAISE(ABORT, 'WMS: Aynı parti aynı anda iki adreste olamaz'); END""",
    "trg_balance_lot_one_place_upd": """
        CREATE TRIGGER IF NOT EXISTS trg_balance_lot_one_place_upd BEFORE UPDATE ON stock_balance
        WHEN NEW.batch <> '' AND NEW.qty > OLD.qty AND NEW.qty > 0.0005
             AND NOT EXISTS (SELECT 1 FROM setting WHERE key = '_guard_rebuild')
             AND EXISTS (SELECT 1 FROM stock_balance b WHERE b.product_id = NEW.product_id AND b.batch = NEW.batch
                         AND b.location_id <> NEW.location_id AND b.qty > 0.0005)
        BEGIN SELECT RAISE(ABORT, 'WMS: Aynı parti aynı anda iki adreste olamaz'); END""",
    # --- the stock is loaded once: the audit record of the load (which nobody can delete) closes it. The stock is
    #     written before that record, in the same transaction. A load without stock closes nothing ---
    "trg_movement_load_once": f"""
        CREATE TRIGGER IF NOT EXISTS trg_movement_load_once BEFORE INSERT ON movement
        WHEN NEW.ref = '{LOAD_REF}' AND NEW.type = 'RECEIVE'
         AND EXISTS (SELECT 1 FROM audit_log WHERE action = '{LOAD_ACTION}' AND detail NOT LIKE '{EMPTY_LOAD}%')
        BEGIN SELECT RAISE(ABORT, 'WMS: İlk yükleme yalnız bir kez yapılabilir'); END""",
    "trg_audit_load_once": f"""
        CREATE TRIGGER IF NOT EXISTS trg_audit_load_once BEFORE INSERT ON audit_log
        WHEN NEW.action = '{LOAD_ACTION}'
         AND (EXISTS (SELECT 1 FROM audit_log WHERE action = '{LOAD_ACTION}' AND detail NOT LIKE '{EMPTY_LOAD}%')
              OR EXISTS (SELECT 1 FROM movement WHERE ref <> '{LOAD_REF}' OR type <> 'RECEIVE'))
        BEGIN SELECT RAISE(ABORT, 'WMS: İlk yükleme yalnız hiç stok hareketi yokken, bir kez yapılabilir'); END""",
    "trg_audit_load_has_stock": f"""
        CREATE TRIGGER IF NOT EXISTS trg_audit_load_has_stock BEFORE INSERT ON audit_log
        WHEN NEW.action = '{LOAD_ACTION}'
         AND (NEW.detail LIKE '{EMPTY_LOAD}%' OR NOT EXISTS (SELECT 1 FROM movement))
        BEGIN SELECT RAISE(ABORT, 'WMS: Stok yüklenmeden ilk yükleme yapılmış sayılamaz'); END""",
    "trg_audit_no_update": """
        CREATE TRIGGER IF NOT EXISTS trg_audit_no_update BEFORE UPDATE ON audit_log
        BEGIN SELECT RAISE(ABORT, 'WMS: Denetim kaydı değiştirilemez'); END""",
    "trg_audit_no_delete": """
        CREATE TRIGGER IF NOT EXISTS trg_audit_no_delete BEFORE DELETE ON audit_log
        BEGIN SELECT RAISE(ABORT, 'WMS: Denetim kaydı silinemez'); END""",
}


def install_guards(engine):
    if engine.url.get_backend_name() != "sqlite":
        return
    with engine.begin() as c:
        for ddl in GUARDS.values():
            c.exec_driver_sql(ddl)


# ---------------- versioned schema migrations ----------------
# Every step runs once; the version is kept in PRAGMA user_version. A new change = a new step in the list.
# Steps are written to be re-runnable (for databases coming from old versions).
def _m_columns(engine):
    _add_missing_columns(engine)


def _m_transit_split(engine):
    from .services.stock import migrate_transit_split
    with session_scope(engine) as s:
        if get_setting(s, "transit_split_v1") != "1":
            migrate_transit_split(s)
            set_setting(s, "transit_split_v1", "1")


def _m_balance(engine):
    from .services.stock import rebuild_balances
    with session_scope(engine) as s:
        empty = s.connection().exec_driver_sql(
            "SELECT NOT EXISTS(SELECT 1 FROM stock_balance) AND EXISTS(SELECT 1 FROM movement)").scalar()
        if get_setting(s, "balance_v1") != "1" or empty:   # first time, or the table was emptied: build from the ledger
            rebuild_balances(s)
            set_setting(s, "balance_v1", "1")


def _m_product_locations(engine):
    """Product assigned locations: table + initial assignments from the current shelf stock (whichever shelves the product
    is on now)."""
    Base.metadata.tables["product_location"].create(engine, checkfirst=True)
    with engine.begin() as c:
        c.exec_driver_sql(
            "INSERT OR IGNORE INTO product_location (product_id, location_id, created_at) "
            "SELECT DISTINCT b.product_id, b.location_id, CURRENT_TIMESTAMP FROM stock_balance b "
            "JOIN location l ON l.id = b.location_id WHERE b.qty > 0 AND l.kind = 'NORMAL'")


def _m_maintenance(engine):
    """Maintenance module: new columns (receiver, work order, order, photo) + new tables; machine list from past machine
    names and machine–part links from the usage history."""
    Base.metadata.create_all(engine)
    _add_missing_columns(engine)
    with engine.begin() as c:
        c.exec_driver_sql("CREATE INDEX IF NOT EXISTS ix_movement_order_no ON movement(order_no)")
        c.exec_driver_sql(
            "INSERT OR IGNORE INTO machine (name, line, note, active, created_at) "
            "SELECT DISTINCT TRIM(ref), '', 'geçmiş kayıtlardan', 1, CURRENT_TIMESTAMP FROM movement "
            "WHERE type IN ('ISSUE','AREA_OUT') AND TRIM(COALESCE(ref,'')) <> '' AND ref NOT LIKE 'STORNO-%'")
        c.exec_driver_sql(
            "INSERT OR IGNORE INTO machine_part (machine_id, product_id, source, created_at) "
            "SELECT DISTINCT m.id, mv.product_id, 'kullanım', CURRENT_TIMESTAMP FROM movement mv "
            "JOIN machine m ON m.name = TRIM(mv.ref) WHERE mv.type IN ('ISSUE','AREA_OUT')")


def _m_v8(engine):
    Base.metadata.create_all(engine)
    _add_missing_columns(engine)
    with engine.begin() as c:
        c.exec_driver_sql("UPDATE app_user SET role = 'ENGINEER' WHERE role = 'MANAGER'")


def _m_v9(engine):
    """Count-order columns. If there is an old count row pending approval, the count is set to 'awaiting approval' (so
    it is not lost)."""
    _add_missing_columns(engine)
    with engine.begin() as c:
        c.exec_driver_sql("UPDATE stock_count SET status = 'COUNTED' WHERE id IN "
                          "(SELECT count_id FROM stock_count_line WHERE status = 'PENDING')")
        c.exec_driver_sql("UPDATE stock_count SET opened_by = user WHERE opened_by = ''")


def _m_v11(engine):
    """Seal column + sealing the existing ledger once (the update guard is removed for the duration of this step)."""
    _add_missing_columns(engine)
    from .seal import seal_all
    with engine.begin() as c:
        c.exec_driver_sql("DROP TRIGGER IF EXISTS trg_movement_no_update")
        seal_all(c)
    install_guards(engine)


def _m_v12(engine):
    """Audit-log seal: column + sealing the existing records once (the update guard is lifted temporarily)."""
    _add_missing_columns(engine)
    from .seal import AUDIT, seal_all
    with engine.begin() as c:
        c.exec_driver_sql("DROP TRIGGER IF EXISTS trg_audit_no_update")
        seal_all(c, AUDIT)
    install_guards(engine)


def _m_v17(engine):
    """Pick lists: table + supplier.active; the brands and text technical values already used by products go into the
    lists (measured values like "24 V" are not list values). Look-alikes are merged on the Lists page."""
    import json
    import re
    Base.metadata.tables["pick_value"].create(engine, checkfirst=True)
    _add_missing_columns(engine)
    measured = re.compile(r"^[+-]?\d+(?:[.,]\d+)?\s*\S*$")
    with engine.begin() as c:
        have = {(k, v) for k, v in c.exec_driver_sql("SELECT kind, value FROM pick_value")}
        new = {("brand", b) for (b,) in c.exec_driver_sql("SELECT DISTINCT brand FROM product WHERE brand <> ''")}
        for (raw,) in c.exec_driver_sql("SELECT specs_json FROM product"):
            try:
                specs = json.loads(raw or "{}")
            except ValueError:
                continue
            new |= {(f"spec:{k}", v.strip()) for k, v in specs.items()
                    if isinstance(v, str) and v.strip() and not measured.match(v.strip())}
        now = datetime.now().isoformat(sep=" ")
        for k, v in sorted(new - have):
            c.exec_driver_sql("INSERT INTO pick_value (kind, value, active, created_by, created_at) VALUES (?, ?, 1, '', ?)",
                              (k[:80], v[:120], now))


MIGRATIONS = [
    (1, "New columns and indexes", _m_columns),
    (2, "Returns in transit moved to a separate return path", _m_transit_split),
    (3, "Current stock table rebuilt from the ledger", _m_balance),
    (4, "Database guards (triggers)", install_guards),
    (5, "Label print history", lambda e: Base.metadata.tables["label_job"].create(e, checkfirst=True)),
    (6, "Defined locations per product", _m_product_locations),
    (7, "Maintenance: machines, machine–part, equivalents, orders, receiver, photo", _m_maintenance),
    (8, "Count / approval, barcode, reservation, shelf life; roles (store keeper → engineer)", lambda e: _m_v8(e)),
    (9, "Count orders (open → count → approve)", _m_v9),
    (10, "Manufacturer expiry date (goods receipt → lot)", lambda e: _add_missing_columns(e)),
    (11, "Movement ledger seal (tamper-evident chain)", lambda e: _m_v11(e)),
    (12, "Audit log seal (tamper-evident chain)", lambda e: _m_v12(e)),
    (13, "Machine data: station, maker, model, serial no", lambda e: _add_missing_columns(e)),
    (14, "Web UI permission per user", lambda e: _add_missing_columns(e)),
    (15, "Web access log", lambda e: Base.metadata.tables["web_access_log"].create(e, checkfirst=True)),
    (16, "Duplicate prevention for field operations", lambda e: Base.metadata.tables["field_operation_receipt"].create(e, checkfirst=True)),
]
MIGRATIONS.append((17, "Shared lists: brand, supplier, technical value (no free text)", lambda e: _m_v17(e)))
MIGRATIONS.append((18, "Unit cost on movements (price at the time of entry)", lambda e: _add_missing_columns(e)))
MIGRATIONS.append((19, "Second product photo", lambda e: _add_missing_columns(e)))
MIGRATIONS.append((20, "Expiry tracking per product", lambda e: _add_missing_columns(e)))
MIGRATIONS.append((21, "Planned replacement interval per machine part", lambda e: _add_missing_columns(e)))
MIGRATIONS.append((22, "Machine nameplate data, consumable type, deactivation reason", lambda e: _add_missing_columns(e)))
MIGRATIONS.append((23, "Machine nameplate photo", lambda e: _add_missing_columns(e)))


def _plate_from_columns(engine):
    """Schema 24: the fixed nameplate columns (schema 22) become rows of the flexible nameplate."""
    import json
    _add_missing_columns(engine)
    if engine.url.get_backend_name() != "sqlite":
        return
    legacy = (("year", "Üretim yılı"), ("asset_no", "Demirbaş no"), ("power", "Nominal güç"),
              ("voltage", "Gerilim (AC)"), ("current", "Akım"), ("frequency", "Frekans"), ("air", "Hava basıncı"),
              ("weight", "Ağırlık"))
    with engine.begin() as c:
        cols = {r[1] for r in c.exec_driver_sql("PRAGMA table_info(machine)")}
        have = [(k, lb) for k, lb in legacy if k in cols]
        if not have:
            return
        for row in c.exec_driver_sql(f"SELECT id, plate_json, {', '.join(k for k, _ in have)} FROM machine").all():
            plate = json.loads(row[1] or "{}")
            for (_k, lb), v in zip(have, row[2:]):
                if v and lb not in plate:
                    plate[lb] = v
            c.exec_driver_sql("UPDATE machine SET plate_json = ? WHERE id = ?", (json.dumps(plate, ensure_ascii=False), row[0]))


MIGRATIONS.append((24, "Flexible machine nameplate (property list)", _plate_from_columns))
MIGRATIONS.append((25, "Signed-in sessions (one platform at a time per user)",
                   lambda e: Base.metadata.tables["user_session"].create(e, checkfirst=True)))
MIGRATIONS.append((26, "Pages per user (chosen by the administrator)", lambda e: _add_missing_columns(e)))
MIGRATIONS.append((27, "Equipment register (information only) and its history",
                   lambda e: [Base.metadata.tables[t].create(e, checkfirst=True) for t in ("equipment", "equipment_log")]))


def _ifs_separate(engine):
    """Schema 28: the IFS code leaves the stock code. Products whose stock code is an IFS code get their own code back
    (the earlier KNV-0001 style code if their labels used one, otherwise the next free number of the category); the IFS
    code moves to its own column. Every earlier stock code keeps opening the product (hidden barcode). Stock and
    movements point to the product's id, so nothing in the ledger changes."""
    import re
    _add_missing_columns(engine)
    if engine.url.get_backend_name() != "sqlite":
        return
    from .services.catalog import GENERAL_PREFIX, IFS_RE, SKU_RE, make_prefix
    now = datetime.now().isoformat(sep=" ")
    with engine.begin() as c:
        own = re.compile(SKU_RE)
        alias: dict[int, list[str]] = {}
        for bid, code, pid in c.exec_driver_sql("SELECT id, code, product_id FROM product_barcode ORDER BY id").all():
            if own.match(code):
                alias.setdefault(pid, []).append(code)
                c.exec_driver_sql("UPDATE product_barcode SET legacy = 1 WHERE id = ?", (bid,))
        prefixes = dict(c.exec_driver_sql("SELECT id, prefix FROM category").all())
        names = dict(c.exec_driver_sql("SELECT id, name FROM category").all())
        for cid in sorted(k for k, v in prefixes.items() if not v):
            prefixes[cid] = make_prefix(names[cid], {x for x in prefixes.values() if x} | {GENERAL_PREFIX})
            c.exec_driver_sql("UPDATE category SET prefix = ? WHERE id = ?", (prefixes[cid], cid))
        used = {x for (x,) in c.exec_driver_sql("SELECT sku FROM product WHERE sku IS NOT NULL")}
        used |= {x for (x,) in c.exec_driver_sql("SELECT code FROM product_barcode")}
        last: dict[str, int] = {}
        for x in used:
            m = own.match(x)
            if m:
                last[m.group(1)] = max(last.get(m.group(1), 0), int(m.group(2)))
        for pid, sku, cid in c.exec_driver_sql("SELECT id, sku, category_id FROM product ORDER BY id").all():
            if not sku or not IFS_RE.match(sku):
                continue
            if alias.get(pid):                                   # the code of its older labels comes back
                new = alias[pid][0]
                c.exec_driver_sql("DELETE FROM product_barcode WHERE code = ? AND product_id = ?", (new, pid))
            else:
                prefix = prefixes.get(cid) or GENERAL_PREFIX
                last[prefix] = last.get(prefix, 0) + 1
                new = f"{prefix}-{last[prefix]:04d}"
            c.exec_driver_sql("UPDATE product SET sku = ?, ifs = ? WHERE id = ?", (new, sku, pid))
            owner = c.exec_driver_sql("SELECT product_id FROM product_barcode WHERE code = ?", (sku,)).scalar()
            if owner is None:
                c.exec_driver_sql("INSERT INTO product_barcode (code, product_id, legacy, created_at) VALUES (?, ?, 1, ?)",
                                  (sku, pid, now))
            else:
                c.exec_driver_sql("UPDATE product_barcode SET legacy = 1 WHERE code = ?", (sku,))
        c.exec_driver_sql("CREATE UNIQUE INDEX IF NOT EXISTS ux_product_ifs ON product(ifs) WHERE ifs <> ''")


MIGRATIONS.append((28, "IFS code separate from the stock code (optional, approved by the administrator)", _ifs_separate))
MIGRATIONS.append((29, "Shelves can be taken out of use", lambda e: [_add_missing_columns(e), install_guards(e)]))
MIGRATIONS.append((30, "Third product photo", lambda e: _add_missing_columns(e)))


def _load_guards_by_stock(engine):
    """The guards of step 31 also closed the load after a workbook without quantities: they are made again."""
    if engine.url.get_backend_name() == "sqlite":
        with engine.begin() as c:
            for name in ("trg_movement_load_once", "trg_audit_load_once"):
                c.exec_driver_sql(f"DROP TRIGGER IF EXISTS {name}")
    install_guards(engine)


MIGRATIONS.append((31, "The first load can be done only once (guards)", lambda e: install_guards(e)))
MIGRATIONS.append((32, "A load without stock does not use up the first load (guards)", _load_guards_by_stock))
MIGRATIONS.append((33, "Index for the records with an expiry date", lambda e: _add_missing_columns(e)))
MIGRATIONS.append((34, "No stock moves in or out of a shelf being counted (guard)", lambda e: install_guards(e)))
MIGRATIONS.append((35, "Preserve the machine and line at usage", _add_missing_columns))
MIGRATIONS.append((36, "Product price history", lambda e: Base.metadata.create_all(e)))
def _consolidate_small_warehouse(engine):
    from .services.stock import consolidate_small_warehouse
    with session_scope(engine) as s:
        consolidate_small_warehouse(s)


MIGRATIONS.append((37, "Consolidate the line-side warehouse", _consolidate_small_warehouse))
MIGRATIONS.append((38, "Private team messages and replies", _add_missing_columns))
MIGRATIONS.append((39, "General team chat", lambda e: Base.metadata.create_all(e)))
MIGRATIONS.append((40, "Shared team chat notes and tasks", lambda e: Base.metadata.create_all(e)))
MIGRATIONS.append((41, "Chat attachments and general conversation read position", _add_missing_columns))
SCHEMA_VERSION = MIGRATIONS[-1][0]


def schema_version(engine) -> int:
    if engine.url.get_backend_name() != "sqlite":
        return SCHEMA_VERSION
    with engine.connect() as c:
        return int(c.exec_driver_sql("PRAGMA user_version").scalar() or 0)


def _set_schema_version(engine, v: int):
    if engine.url.get_backend_name() == "sqlite":
        with engine.begin() as c:
            c.exec_driver_sql(f"PRAGMA user_version = {int(v)}")


def migrate(engine, *, backup: bool = True) -> list[str]:
    """Applies pending migrations in order; returns the names of those that ran. Stops if the database of a newer app
    version is opened (an old version must not break a new schema — important for a shared network database)."""
    from .errors import SchemaVersionError
    cur = schema_version(engine)
    if cur > SCHEMA_VERSION:
        raise SchemaVersionError(f"Bu veritabanı daha yeni bir uygulama sürümüyle güncellenmiş (şema {cur}, bu "
                                 f"sürüm {SCHEMA_VERSION}). Uygulamayı güncelleyin.")
    pending = [m for m in MIGRATIONS if m[0] > cur]
    if not pending:
        return []
    from . import log as applog
    log = applog.get("db")
    has_data = False
    if engine.url.database and engine.url.database != ":memory:":
        with engine.connect() as c:
            has_data = bool(c.exec_driver_sql("SELECT EXISTS(SELECT 1 FROM movement)").scalar())
    if has_data and backup:                                      # schema changes while there is data: backup first
        b = _kept_backup(engine, PRE_MIGRATION)
        log.info("PRE-MIGRATION BACKUP | %s", b)
    done = []
    for v, name, step in pending:
        step(engine)
        _set_schema_version(engine, v)
        log.info("SCHEMA MIGRATION | %s → %s", v, name)
        done.append(name)
    return done


def health_check(engine) -> list[str]:
    """Start-up check: file integrity, foreign keys, guards. Empty list if there is no problem."""
    if engine.url.get_backend_name() != "sqlite":
        return []
    problems = []
    with engine.connect() as c:
        res = [r[0] for r in c.exec_driver_sql("PRAGMA quick_check")]
        if res != ["ok"]:
            problems.append("Veritabanı dosyasında bozulma: " + "; ".join(res[:3]))
        fk = list(c.exec_driver_sql("PRAGMA foreign_key_check"))
        if fk:
            problems.append(f"{len(fk)} kayıtta kopuk bağlantı (yabancı anahtar)")
        have = {r[0] for r in c.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='trigger'")}
        missing = set(GUARDS) - have
        if missing:
            problems.append("Veritabanı korumaları eksik: " + ", ".join(sorted(missing)))
    cols = missing_columns(engine)
    if cols:
        problems.append("Şema modelle uyumsuz, eksik: " + ", ".join(cols[:6]))
    return problems


# ---- data revision: a counter that only business writes raise (screens refresh on it, not on every write)
DATA_REV = "data_rev"
# written all the time without changing what the screens show: heartbeats, the web access log, sign-in times, the
# duplicate guard of field operations
NOISE_TABLES = frozenset({"user_session", "web_access_log", "app_user", "field_operation_receipt"})


def _bump_revision(session, _flush_context, _instances):
    """Before a flush: if it writes business data, raise the data revision once in this transaction."""
    if session.info.get("rev_bumped"):
        return
    for obj in (*session.new, *session.deleted, *session.dirty):
        table = getattr(obj, "__tablename__", None)
        if table is None or table in NOISE_TABLES:
            continue
        if obj in session.dirty and not session.is_modified(obj):
            continue
        from sqlalchemy import text
        session.execute(text("UPDATE setting SET value = CAST(CAST(value AS INTEGER) + 1 AS TEXT) WHERE key = :k"),
                        {"k": DATA_REV})
        session.info["rev_bumped"] = True
        return


def _forget_revision(session, *_a):
    session.info.pop("rev_bumped", None)


event.listen(Session, "before_flush", _bump_revision)
event.listen(Session, "after_commit", _forget_revision)
event.listen(Session, "after_rollback", _forget_revision)


def data_revision(conn) -> str | None:
    """The current data revision (a DB-API or SQLAlchemy connection); None if the row is missing."""
    row = conn.execute("SELECT value FROM setting WHERE key = ?", (DATA_REV,)).fetchone()
    return row[0] if row else None


def init_db(engine, *, restore_trial: bool = False):
    """Creates the tables, default warehouses / virtual locations and applies schema migrations (re-runnable)."""
    version = schema_version(engine)
    if version > SCHEMA_VERSION:
        migrate(engine)  # raises before any schema changes
    if version < SCHEMA_VERSION and not restore_trial:
        from sqlalchemy import inspect
        if inspect(engine).has_table("movement") and engine.url.database not in (None, ":memory:"):
            _kept_backup(engine, PRE_MIGRATION)
    Base.metadata.create_all(engine)
    _add_missing_columns(engine, backup=version == SCHEMA_VERSION and not restore_trial)  # first: the queries below already name every column of the model
    with Session(engine) as s:                     # warehouses / virtual locations needed by the migrations
        for code, name in DEFAULT_WAREHOUSES:
            if not s.scalar(select(Warehouse).where(Warehouse.code == code)):
                s.add(Warehouse(code=code, name=name))
        s.flush()
        for wh_code, loc_code, kind in VIRTUAL_LOCATIONS:
            wh = s.scalar(select(Warehouse).where(Warehouse.code == wh_code))
            if not s.scalar(select(Location).where(Location.warehouse_id == wh.id, Location.code == loc_code)):
                s.add(Location(warehouse_id=wh.id, code=loc_code, kind=kind))
        s.commit()
    migrate(engine, backup=False)
    install_guards(engine)                 # rebuilt if deleted
    from .services.catalog import ensure_codes
    with session_scope(engine) as s:
        ensure_codes(s)   # no category without a prefix / product without a stock code left
        from . import money
        if not restore_trial:
            money.load(s)     # the currency of costs (a setting)
        if s.get(Setting, DATA_REV) is None:
            s.add(Setting(key=DATA_REV, value="0"))


@contextmanager
def session_scope(engine):
    from sqlalchemy.exc import IntegrityError
    from .errors import DataGuardError, guard_message
    with Session(engine) as s:
        try:
            yield s
            s.commit()
        except IntegrityError as e:
            s.rollback()
            msg = guard_message(e)
            if msg:                      # database guard: handle it like a business-rule error
                from . import log as applog
                applog.get("db").error("DATA GUARD | %s", msg)
                raise DataGuardError(msg) from e
            raise
        except Exception:
            s.rollback()
            raise


def get_setting(s: Session, key: str, default: str = "") -> str:
    row = s.get(Setting, key)
    return row.value if row else default


def set_setting(s: Session, key: str, value: str):
    row = s.get(Setting, key)
    if row:
        row.value = value
    else:
        s.add(Setting(key=key, value=value))


def backup_database(engine, dest_dir: str | Path) -> Path:
    """Takes a consistent backup of the SQLite database."""
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    src = engine.url.database
    if not src or src == ":memory:":
        raise RuntimeError("Yedekleme yalnızca dosya tabanlı SQLite için destekleniyor")
    from . import paths
    with tempfile.NamedTemporaryFile(dir=dest_dir, suffix=".partial", delete=False) as f:
        staged = Path(f.name)
    dest = dest_dir / f"{paths.BACKUP_PREFIX}{datetime.now():%Y%m%d_%H%M%S_%f}_{staged.stem}.db"
    try:
        with closing(sqlite3.connect(src)) as a, closing(sqlite3.connect(staged)) as b:
            a.backup(b)
        with closing(sqlite3.connect(staged)) as b:
            if b.execute("PRAGMA quick_check").fetchone() != ("ok",):
                raise ValueError("Yedek bütünlük kontrolünden geçemedi")
        staged.replace(dest)
    finally:
        staged.unlink(missing_ok=True)
    return dest


def inspect_backup(path: str | Path) -> dict:
    """Verifies a backup file before opening it: is it SQLite, intact, this app's database, a compatible schema.
    Returns a summary; ValueError if unsuitable."""
    path = Path(path)
    if not path.is_file():
        raise ValueError("Dosya bulunamadı")
    with open(path, "rb") as f:
        if f.read(16) != b"SQLite format 3\x00":
            raise ValueError("Bu bir SQLite veritabanı dosyası değil")
    try:
        resolved = path.resolve()
        uri = resolved.as_uri()
        if resolved.as_posix().startswith("//"):
            # SQLite treats file://server as a URI authority; keep the UNC server inside the path.
            uri = uri.replace("file://", "file:////", 1)
        with closing(sqlite3.connect(f"{uri}?mode=ro", uri=True)) as c:
            if c.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("Yedek dosyası bozuk (bütünlük kontrolü geçmedi)")
            tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {"product", "movement", "app_user"} <= tables:
                raise ValueError("Bu dosya depo uygulamasının veritabanı değil")
            ver = c.execute("PRAGMA user_version").fetchone()[0]
            if ver > SCHEMA_VERSION:
                raise ValueError(f"Yedek daha yeni bir uygulama sürümüne ait (şema {ver}); önce uygulamayı güncelleyin")
            return dict(version=ver,
                        products=c.execute("SELECT COUNT(*) FROM product").fetchone()[0],
                        movements=c.execute("SELECT COUNT(*) FROM movement").fetchone()[0],
                        users=c.execute("SELECT COUNT(*) FROM app_user").fetchone()[0],
                        last=c.execute("SELECT MAX(ts) FROM movement").fetchone()[0] or "")
    except sqlite3.DatabaseError as e:
        raise ValueError(f"Dosya okunamadı: {e}") from e


REPLACE_TIMEOUT = 10.0


def replace_content(engine, src: str | Path):
    """Replaces the live database's content with `src` as ONE transaction: if it fails, the live content is unchanged.
    sqlite3's backup() waits for a lock without any limit (its own timeout does not apply), so it is limited here."""
    import time
    end = time.monotonic() + REPLACE_TIMEOUT

    def step(status, _remaining, _total):
        if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED) and time.monotonic() > end:
            raise RuntimeError("Veritabanı başka bir program tarafından kullanılıyor; hiçbir şey değişmedi")
    engine.dispose()                                   # release open connections
    with closing(sqlite3.connect(str(src))) as a, closing(sqlite3.connect(engine.url.database, timeout=1)) as b:
        a.backup(b, progress=step)                     # consistent copy including WAL
    engine.dispose()


@contextmanager
def verified_backup(src: str | Path):
    """Yield a checked, migrated copy. The source is opened only for backup."""
    inspect_backup(src)
    from . import seal
    from .services.stock import verify_balances
    with tempfile.TemporaryDirectory(prefix="wms_restore_") as folder:
        staged = Path(folder) / "restore.db"
        trial = make_engine(f"sqlite:///{staged.as_posix()}")
        try:
            replace_content(trial, src)
            init_db(trial, restore_trial=True)
            problems = health_check(trial)
            with Session(trial) as s:
                if verify_balances(s):
                    problems.append("Stok bakiyeleri hareketlerle uyuşmuyor")
                for chain in (seal.MOVEMENT, seal.AUDIT):
                    result = seal.verify(s, chain)
                    if not result["ok"]:
                        problems.append(f"{chain.table}: kayıt mührü geçersiz (#{result['first_bad']})")
            if problems:
                raise ValueError("Yedek geri yüklenemiyor: " + " · ".join(problems))
            yield staged
        finally:
            trial.dispose()


def restore_database(engine, src: str | Path) -> Path:
    """Puts the backup in place of the live database. First takes a safety backup of the current state (to go back),
    then schema migrations and guards are applied. Returns the path of the safety backup."""
    dst = engine.url.database
    if not dst or dst == ":memory:":
        raise RuntimeError("Geri yükleme yalnızca dosya tabanlı SQLite için destekleniyor")
    if Path(src).resolve() == Path(dst).resolve():
        raise ValueError("Seçilen dosya zaten kullanılan veritabanı")
    from . import money
    with verified_backup(src) as staged:
        safety = _kept_backup(engine, PRE_RESTORE)
        replace_content(engine, staged)
    with Session(engine) as s:
        money.load(s)
    from . import log as applog
    applog.get("db").warning("RESTORE | %s → %s (previous state: %s)", src, dst, safety)
    return safety


MIRROR_KEEP, MIRROR_MONTHS = 30, 12
PHOTO_DIR = DATA_DIR / "foto"                 # = maintenance.PHOTO_DIR (this layer does not import the services)


def mirror_backup(engine, target: str | Path, keep: int = MIRROR_KEEP) -> Path:
    """Copies the backup to a second place (network folder, USB…): a backup on the same disk is lost with the disk.
    A 'WarehouseManagement_backups' folder is created at the target. The newest `keep` backups stay, and the last one of
    each of the latest months. The ledger only grows: a backup with more records than the newest one means that data was
    lost, so the fullest one stays too and empty backups cannot push out every good one. The photos are copied as well.
    Raises OSError on failure."""
    target = Path(target)
    if not target.exists():
        raise OSError(f"Yedek kopyası klasörüne ulaşılamıyor: {target}")
    from . import paths
    folder = target / paths.MIRROR_FOLDER
    dest = backup_database(engine, folder)
    files = paths.backup_files(folder)
    monthly = {paths._stamp(f)[:6]: f for f in files}              # oldest first: the last one of each month stays here
    stay = {*files[-keep:], *(monthly[m] for m in sorted(monthly)[-MIRROR_MONTHS:])}
    extra = [f for f in files if f not in stay]
    if extra:
        fullest = max(extra, key=lambda f: (_backup_content(f), paths._stamp(f)))
        if _backup_content(fullest) > _backup_content(dest):
            stay.add(fullest)
    for old in extra:
        if old not in stay:
            old.unlink(missing_ok=True)
    _mirror_photos(folder / "foto")
    return dest


def _backup_content(path: Path) -> tuple[int, int]:
    """(movements, products) of a backup; (-1, -1) if it cannot be read."""
    try:
        info = inspect_backup(path)
    except (OSError, ValueError, sqlite3.Error):
        return -1, -1
    return info["movements"], info["products"]


def _mirror_photos(folder: Path) -> int:
    """Copies the photos that are not in the second place yet. A copied photo is never replaced or deleted there (names
    are unique), so a damaged or lost photo here cannot destroy the good copy. Returns the number copied."""
    import os
    import shutil
    if not PHOTO_DIR.is_dir():
        return 0
    folder.mkdir(parents=True, exist_ok=True)
    have, n = {f.name for f in folder.iterdir()}, 0
    for src in PHOTO_DIR.iterdir():
        if not src.is_file() or src.name in have or not src.stat().st_size:
            continue
        part = folder / (src.name + ".part")
        try:
            shutil.copyfile(src, part)
            os.replace(part, folder / src.name)              # whole or not at all
        finally:
            part.unlink(missing_ok=True)
        n += 1
    return n


def auto_mirror(engine, force: bool = False) -> tuple[bool | None, str]:
    """Backup copy once a day if configured. (None, '') = not configured / already done today; (True, path); (False,
    error). The result is written to the settings (shown in Settings and the start-up notification)."""
    with session_scope(engine) as s:
        target = get_setting(s, "backup_mirror_dir", "")
        last = get_setting(s, "backup_mirror_last", "")
    if not target or (not force and last.startswith(datetime.now().strftime("%Y-%m-%d"))):
        return None, ""
    try:
        dest = mirror_backup(engine, target)
        ok, msg = True, str(dest)
    except OSError as e:
        ok, msg = False, str(e)
    with session_scope(engine) as s:
        if ok:
            set_setting(s, "backup_mirror_last", datetime.now().strftime("%Y-%m-%d %H:%M"))
        set_setting(s, "backup_mirror_error", "" if ok else msg)
    from . import log as applog
    (applog.get("db").info if ok else applog.get("db").error)("YEDEK KOPYASI | %s | %s", "tamam" if ok else "HATA", msg)
    return ok, msg


def _kept_backup(engine, sub: str, keep: int = 5) -> Path:
    """Automatic safety backup (before a schema migration / restore): under backups/<sub>/, the newest `keep` are kept —
    so they do not pile up without limit and fill the disk. Manual backups are never touched."""
    from . import paths
    folder = DATA_DIR / paths.BACKUPS / sub
    dest = backup_database(engine, folder)
    for old in paths.backup_files(folder)[:-keep]:
        old.unlink(missing_ok=True)
    return dest


def auto_backup(engine, keep: int = 14) -> Path | None:
    """Automatic backup once a day (at app start); the newest `keep` automatic backups are kept.
    If no backup can be taken it does not stop the app; returns None."""
    src = engine.url.database
    if not src or src == ":memory:":
        return None
    from . import paths
    folder = DATA_DIR / paths.BACKUPS / paths.AUTO
    today = f"{datetime.now():%Y%m%d}"
    try:
        if any(paths._stamp(p).startswith(today) for p in paths.backup_files(folder)):
            return None
        dest = backup_database(engine, folder)
        for old in paths.backup_files(folder)[:-keep]:
            old.unlink(missing_ok=True)
        return dest
    except OSError:
        return None
