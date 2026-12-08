# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Immutability seal: movement ledger and audit log.

When a record is added, the previous record's seal + all fields of this record are sealed with HMAC-SHA256:
    seal[n] = HMAC(K, seal[n-1] | field1 | field2 | ...)
If the database is opened from outside (DB Browser etc., with the guards removed) and a record is changed, deleted or
inserted, the chain breaks at that point; verify() finds the first broken record.

The keys are NOT in the source code (so the repository can be shared). They live on the build computer in
<project>\\..\\wms_vendor\\seal.key (JSON: movement / audit, hex) — or WMS_SEAL_KEY_FILE — and are compiled
into the encrypted archive of the packaged app as wms._seal_keys (tools/protect_build.py; the build stops if the file
is missing). Someone with access to the database file cannot produce a valid seal without the keys.
Lookup order: wms._seal_keys (packaged app) → key file (running from source) → development keys (KEY_SOURCE = "dev";
a database sealed with the real keys then does NOT verify — only for development on machines without real data).
The key values must never change: every installed database is sealed with them.

There are two separate chains (each with its own key):
  movement   — movement ledger (stock)
  audit_log  — audit log (sign-in, permission / user changes, settings, undo…)

The seal is added by SQLAlchemy's 'before_insert' event: every write path in the app is covered. For records added
one after another in the same transaction the last seal is kept on the connection; it is forgotten when the
transaction ends (commit / rollback) — records added by another computer are read from the database in the next
transaction (writes are serialised by BEGIN IMMEDIATE)."""
import hashlib
import hmac
import json
import os
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import event, text
from sqlalchemy.engine import Engine

def _key_file() -> Path:
    """Vendor folder next to the project (wms_vendor/seal.key, see tools/vendor_paths.py); the old place if the file is
    only there. Development / build only: the packaged app carries the keys in app.bin and has no source file."""
    if os.environ.get("WMS_SEAL_KEY_FILE"):
        return Path(os.environ["WMS_SEAL_KEY_FILE"])
    old = Path.home() / ".depo_yonetimi_imza" / "muhur.key"
    src = globals().get("__file__")
    vendor = os.environ.get("WMS_VENDOR_DIR") or (Path(src).resolve().parents[2] / "wms_vendor" if src else None)
    if vendor:
        new = Path(vendor) / "seal.key"
        if new.exists() or not old.exists():
            return new
    return old


KEY_FILE = _key_file()


def read_key_file(path: Path | None = None) -> tuple[bytes, bytes]:
    """(movement key, audit key) from the key file (default KEY_FILE). OSError / ValueError if missing or malformed."""
    d = json.loads(Path(path or KEY_FILE).read_text(encoding="ascii"))
    keys = bytes.fromhex(d["movement"]), bytes.fromhex(d["audit"])
    if any(len(k) != 32 for k in keys):
        raise ValueError("seal keys must be 32 bytes")
    return keys


def _load_keys() -> tuple[bytes, bytes, str]:
    try:
        from . import _seal_keys                    # only inside the packaged app (added by tools/protect_build.py)
        return bytes.fromhex(_seal_keys.MOVEMENT), bytes.fromhex(_seal_keys.AUDIT), "build"
    except ImportError:
        pass
    try:
        return (*read_key_file(), "file")
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return (hashlib.sha256(b"wms-dev-only|movement").digest(), hashlib.sha256(b"wms-dev-only|audit").digest(), "dev")


_MOVEMENT_KEY, _AUDIT_KEY, KEY_SOURCE = _load_keys()


@dataclass(frozen=True)
class Chain:
    table: str
    fields: tuple[str, ...]
    key: bytes
    num_fields: tuple[str, ...] = ()               # numeric fields: 3 and 3.0 give the same seal

    @property
    def tail_key(self) -> str:
        return f"wms_seal_tail_{self.table}"


MOVEMENT = Chain("movement",
                 ("ts", "type", "product_id", "qty", "from_loc_id", "to_loc_id", "batch", "op_id", "ref", "user",
                  "note", "receiver", "work_order", "order_no", "expiry"),
                 _MOVEMENT_KEY,
                 ("qty",))
AUDIT = Chain("audit_log", ("ts", "username", "action", "detail"), _AUDIT_KEY)
CHAINS = {c.table: c for c in (MOVEMENT, AUDIT)}

# backward compatibility (old names)
FIELDS = MOVEMENT.fields
_KEY = MOVEMENT.key


def _fmt(v) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M:%S.%f")
    if isinstance(v, date):
        return v.isoformat()
    if isinstance(v, float):
        return repr(round(v, 6))
    return str(v)


def compute(prev: str, row, chain: Chain = MOVEMENT) -> str:
    """row: model object or a row with fields of the same names."""
    vals = []
    for f in chain.fields:
        v = getattr(row, f, None)
        vals.append(f"{float(v):.6f}" if f in chain.num_fields and v is not None else _fmt(v))
    if chain is MOVEMENT and getattr(row, "machine_line", None) is not None:
        vals.extend(_usage_fields(row.machine_id, row.machine_line, row.unit_cost, row.cost_currency, row.usage_unit))
    msg = "\x1f".join([prev or ""] + vals)
    return hmac.new(chain.key, msg.encode("utf-8"), hashlib.sha256).hexdigest()


def _tail(conn, chain: Chain) -> str:
    if chain.tail_key in conn.info:
        return conn.info[chain.tail_key]
    return conn.execute(text(f"SELECT seal FROM {chain.table} ORDER BY id DESC LIMIT 1")).scalar() or ""


_FORGET_INSTALLED = False


def install(model_cls, chain: Chain | None = None):
    """Attaches the event that computes the seal when a model is inserted (once)."""
    global _FORGET_INSTALLED
    chain = chain or CHAINS[model_cls.__tablename__]
    if getattr(model_cls, "_seal_installed", False):
        return
    model_cls._seal_installed = True

    @event.listens_for(model_cls, "before_insert")
    def _before_insert(_mapper, conn, target):
        if target.ts is None:
            target.ts = datetime.now()
        target.ts = target.ts.replace(tzinfo=None)
        target.seal = compute(_tail(conn, chain), target, chain)
        conn.info[chain.tail_key] = target.seal

    if not _FORGET_INSTALLED:
        _FORGET_INSTALLED = True

        def _forget(conn, *_):
            for c in CHAINS.values():
                conn.info.pop(c.tail_key, None)
        event.listen(Engine, "commit", _forget)
        event.listen(Engine, "rollback", _forget)
        # when a savepoint is rolled back the records added inside it vanish: the kept last seal is no longer the chain tip.
        # It is forgotten; the next record reads the tip from the database within the transaction (incl. those before the savepoint).
        event.listen(Engine, "rollback_savepoint", _forget)


def _usage_fields(machine_id, line, price, currency, unit):
    return ["usage-v1", _fmt(machine_id), line, "" if price is None else float(price).hex(), currency or "", unit or ""]


def _read_fields(chain):
    # Old rows have a NULL line and keep their original seal.
    return chain.fields + (("machine_id", "machine_line", "unit_cost", "cost_currency", "usage_unit") if chain is MOVEMENT else ())


def _raw_msg(prev: str, vals, chain: Chain = MOVEMENT) -> bytes:
    """The exact same message as compute(), from raw values read from the database (SQLite text / number)."""
    out = [prev or ""]
    for f, v in zip(chain.fields, vals):
        if v is None:
            out.append("")
        elif f in chain.num_fields:
            out.append(f"{float(v):.6f}")
        elif f == "ts":
            v = str(v).replace("T", " ")
            out.append(v if len(v) > 19 else v + ".000000")
        else:
            out.append(str(v))
    if chain is MOVEMENT and len(vals) > len(chain.fields):
        machine_id, line, price, currency, unit = vals[len(chain.fields):]
        if line is not None:
            out.extend(_usage_fields(machine_id, line, price, currency, unit))
    return "\x1f".join(out).encode("utf-8")


def verify(s, chain: Chain = MOVEMENT) -> dict:
    """Recomputes the whole chain (with raw SQLite rows, fast). {ok, checked, first_bad (id | None), unsealed}"""
    sql = "SELECT id, seal, " + ", ".join(f'"{f}"' for f in _read_fields(chain)) + f" FROM {chain.table} ORDER BY id"
    prev, n = "", 0
    key, new, cmp = chain.key, hmac.new, hmac.compare_digest
    for row in s.connection().exec_driver_sql(sql):
        n += 1
        mid, seal = row[0], row[1]
        expected = new(key, _raw_msg(prev, row[2:], chain), hashlib.sha256).hexdigest()
        if not seal or not cmp(seal, expected):
            return {"ok": False, "checked": n, "first_bad": mid, "unsealed": int(not seal)}
        prev = seal
    return {"ok": True, "checked": n, "first_bad": None, "unsealed": 0}


def seal_all(conn, chain: Chain = MOVEMENT) -> int:
    """Migration: seals an unsealed (old) chain from start to end. Only during schema migration, while guards are
    temporarily removed."""
    sql = "SELECT id, " + ", ".join(f'"{f}"' for f in _read_fields(chain)) + f" FROM {chain.table} ORDER BY id"
    prev, updates = "", []
    for row in conn.exec_driver_sql(sql).fetchall():
        prev = hmac.new(chain.key, _raw_msg(prev, row[1:], chain), hashlib.sha256).hexdigest()
        updates.append({"s": prev, "i": row[0]})
    for i in range(0, len(updates), 5000):
        conn.execute(text(f"UPDATE {chain.table} SET seal = :s WHERE id = :i"), updates[i:i + 5000])
    return len(updates)
