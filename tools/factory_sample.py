# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Pre-builds the large factory sample database (so the app does not wait for it at start-up).

    python tools/factory_sample.py [target.db] [--gun 365]
Leaves a non-empty target untouched. Then:  WarehouseManagement.exe --db sqlite:///<target.db>"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wms_loader  # noqa: E402
wms_loader.prefer_pure_sqlalchemy()

if __name__ == "__main__":
    from wms.config import DATA_DIR
    ap = argparse.ArgumentParser()
    ap.add_argument("db", nargs="?")
    ap.add_argument("--gun", type=int)
    a = ap.parse_args()
    a.gun = a.gun or 365
    target = Path(a.db or DATA_DIR / "demo_factory.db")
    if target.exists() and target.stat().st_size > 0:
        sys.exit(f"{target} zaten var — dokunulmadı.")
    target.parent.mkdir(parents=True, exist_ok=True)
    from wms.db import health_check, init_db, make_engine, session_scope
    from wms.services import stock
    from wms.services.factory_demo import seed_factory
    engine = make_engine(f"sqlite:///{target.as_posix()}")
    init_db(engine)
    t = time.time()

    def prog(d, n):
        if d % 30 == 0 or d == n:
            print(f"  gün {d}/{n}  ({time.time() - t:.0f} sn)", flush=True)

    with session_scope(engine) as s:
        res = seed_factory(s, days=a.gun, progress=prog)
    with session_scope(engine) as s:
        diff = stock.verify_balances(s)
    print(res)
    print("defter = bakiye:", "TUTARLI" if not diff else f"{len(diff)} FARK!")
    print("sağlık kontrolü:", health_check(engine) or "sorunsuz")
    print(f"süre {time.time() - t:.0f} sn → {target}")
