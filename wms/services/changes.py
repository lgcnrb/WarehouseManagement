# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Change detection so every screen stays in sync.

A dedicated read-only SQLite connection watches `PRAGMA data_version`: it changes whenever ANY other connection
commits — the desktop's own sessions, the built-in web server, or another computer using the same network database.
That alone would also fire on heartbeats and the web access log (the web page then redrew itself every few seconds),
so a change only counts when the data revision (`db.DATA_REV`, raised only by business writes) moved too.
`Watcher.poll()` returns a counter that goes up on every real change; the desktop polls it every few seconds and
refreshes the badges / banners / visible lists, the web client asks the server for it (GET /api/version)."""
import sqlite3
import threading


class Watcher:
    def __init__(self, engine):
        self._lock = threading.Lock()
        self._conn = None
        self._last = None
        self._rev = None
        self.counter = 0
        db = engine.url.database if engine.url.get_backend_name() == "sqlite" else None
        if db and db != ":memory:":
            try:
                self._conn = sqlite3.connect(db, check_same_thread=False, timeout=2)
                self._conn.execute("PRAGMA query_only = 1")
            except sqlite3.Error:
                self._conn = None

    def poll(self) -> int:
        """The change counter (goes up by one each time the database was changed since the last poll)."""
        if self._conn is None:
            return self.counter
        with self._lock:
            try:
                v = self._conn.execute("PRAGMA data_version").fetchone()[0]
                if v == self._last:
                    return self.counter              # nothing was written at all
                from ..db import data_revision
                rev = data_revision(self._conn)
            except sqlite3.Error:
                return self.counter
            if self._last is not None and (rev is None or rev != self._rev):
                self.counter += 1                    # business data changed (or an old database without the counter)
            self._last, self._rev = v, rev
            return self.counter

    def close(self):
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                except sqlite3.Error:
                    pass
                self._conn = None
