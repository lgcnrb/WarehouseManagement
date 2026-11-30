# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Screenshots of the built-in web UI with headless Microsoft Edge (DevTools protocol, standard library only).

Works on a COPY of a database (default ~/.wms/demo_factory.db) in a temporary data folder: nothing real is touched.
    python tools/web_screens.py                         # every page of the user: desktop 1440×900 + phone 390×844
    python tools/web_screens.py stock machines --phone  # some pages, phone only
    python tools/web_screens.py --db C:/x/y.db --user muhendis --out shots --full
Per page it prints the file and any problem: JS exceptions / console errors, failed requests, error messages on the
page, or the login screen (session refused). Exit code 1 if a page has a problem."""
import argparse
import base64
import json
import os
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
SIZES = {"desktop": (1440, 900, False), "phone": (390, 844, True)}


class _WS:
    """Minimal WebSocket client (text frames): enough for the DevTools protocol."""

    def __init__(self, url: str, timeout: float = 60):
        hostport, path = url[len("ws://"):].split("/", 1)
        host, port = hostport.rsplit(":", 1)
        self.s = socket.create_connection((host, int(port)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET /{path} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.s.recv(4096)
            if not chunk:
                raise ConnectionError("DevTools handshake failed")
            buf += chunk
        head, self.rest = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise ConnectionError(head[:200].decode(errors="replace"))

    def _read(self, n: int) -> bytes:
        while len(self.rest) < n:
            chunk = self.s.recv(max(65536, n - len(self.rest)))
            if not chunk:
                raise ConnectionError("DevTools connection closed")
            self.rest += chunk
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def send(self, text: str):
        data, mask = text.encode(), os.urandom(4)
        n = len(data)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n)
                                if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n))
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self) -> str:
        parts = []
        while True:
            b1, b2 = self._read(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            data = self._read(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            op = b1 & 0x0F
            if op == 0x8:
                raise ConnectionError("closed by the browser")
            if op in (0x9, 0xA):
                continue
            parts.append(data)
            if b1 & 0x80:
                return b"".join(parts).decode()

    def close(self):
        self.s.close()


class _Tab:
    def __init__(self, ws_url: str):
        self.ws, self.n, self.problems = _WS(ws_url), 0, []

    def cdp(self, method: str, **params):
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})
            self._event(msg)

    def _event(self, msg):
        m, p = msg.get("method"), msg.get("params", {})
        if m == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails", {})
            self.problems.append("JS: " + (d.get("exception", {}).get("description") or d.get("text", "")).split("\n")[0])
        elif m == "Runtime.consoleAPICalled" and p.get("type") == "error":
            self.problems.append("console: " + " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", [])))
        elif m == "Log.entryAdded" and p.get("entry", {}).get("level") == "error":
            self.problems.append("log: " + p["entry"].get("text", "")[:200])

    def js(self, expr: str):
        return self.cdp("Runtime.evaluate", expression=expr, returnByValue=True).get("result", {}).get("value")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pages", nargs="*", help="page keys, or server paths starting with / (default: every menu page)")
    ap.add_argument("--db", default=str(Path.home() / ".wms" / "demo_factory.db"))
    ap.add_argument("--user", default="admin")
    ap.add_argument("--out", default="web_screens")
    ap.add_argument("--phone", action="store_true", help="phone size only")
    ap.add_argument("--desktop", action="store_true", help="desktop size only")
    ap.add_argument("--wait", type=float, default=2.5, help="seconds to let a page load")
    ap.add_argument("--full", action="store_true", help="the whole page, not only the visible screen")
    a = ap.parse_args()
    src = Path(a.db)
    if not src.is_file():
        sys.exit(f"{src} yok — örnek veri: python tools/factory_sample.py --gun 120")
    edge = next((p for p in EDGE if Path(p).exists()), None)
    if not edge:
        sys.exit("Microsoft Edge bulunamadı")
    home = Path(tempfile.mkdtemp(prefix="wms_screens_"))
    os.environ["WMS_HOME"] = str(home)                   # before importing wms: logs / photos / certificate go here
    sys.path.insert(0, str(ROOT))
    from wms.db import init_db, make_engine, session_scope
    from wms.models import User
    from wms.services import web_views
    from wms.web.server import COOKIE, WebServer

    with sqlite3.connect(src) as s_src, sqlite3.connect(home / "t.db") as s_dst:
        s_src.backup(s_dst)                             # consistent copy even while the app has the database open
    if (src.parent / "foto").is_dir():
        shutil.copytree(src.parent / "foto", home / "foto")
    eng = make_engine(f"sqlite:///{(home / 't.db').as_posix()}")
    init_db(eng)
    with session_scope(eng) as s:
        u = s.query(User).filter_by(username=a.user).one_or_none()
        if u is None:
            sys.exit(f"kullanıcı yok: {a.user}")
        u.web_access, u.must_change = True, False         # only in the copy
        user = {"id": u.id, "username": u.username, "role": u.role, "full_name": u.full_name}
        pages = a.pages or [n["key"] for n in web_views.nav(u.role)]
    srv = WebServer(eng, home / "data", port=0, host="127.0.0.1")
    srv.start()
    token = srv.new_session(user, "127.0.0.1", "web_screens")
    port = _free_port()
    proc = subprocess.Popen([edge, "--headless=new", f"--remote-debugging-port={port}", f"--user-data-dir={home / 'edge'}",
                             "--ignore-certificate-errors", "--no-first-run", "--hide-scrollbars", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sizes = ["phone"] if a.phone else ["desktop"] if a.desktop else ["desktop", "phone"]
    base, failed = f"https://127.0.0.1:{srv.port}/", 0
    try:
        for _ in range(100):
            try:
                tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2).read())
                ws_url = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page")
                break
            except Exception:  # noqa: BLE001 — Edge is still starting
                time.sleep(0.2)
        else:
            sys.exit("Edge DevTools açılmadı")

        def open_tab(size):
            w, h, mobile = SIZES[size]
            tab = _Tab(ws_url)
            for m in ("Network.enable", "Runtime.enable", "Page.enable", "Log.enable"):
                tab.cdp(m)
            tab.cdp("Network.setCookie", name=COOKIE, value=token, domain="127.0.0.1", path="/", secure=True, httpOnly=True)
            tab.cdp("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=1, mobile=mobile)
            return tab

        for size in sizes:
            tab = open_tab(size)
            for pg in pages:
                name = f"{pg.replace('/', '_')}{'_phone' if size == 'phone' else ''}.png"
                for attempt in (1, 2):
                    try:
                        tab.problems = []
                        tab.cdp("Page.navigate", url=base + (pg[1:] if pg.startswith("/") else "#/" + pg))
                        time.sleep(a.wait)
                        if tab.js("!!document.querySelector('input[type=password]')"):
                            tab.problems.append("giriş ekranı açıldı (oturum kabul edilmedi)")
                        msgs = tab.js("[...document.querySelectorAll('.msg.err')].map(e => e.textContent.trim()).filter(Boolean).slice(0, 3)") or []
                        tab.problems += [f"sayfada hata: {m}" for m in msgs]
                        shot = tab.cdp("Page.captureScreenshot", format="png", fromSurface=True, optimizeForSpeed=True,
                                       captureBeyondViewport=a.full)
                        (out / name).write_bytes(base64.b64decode(shot["data"]))
                        break
                    except (TimeoutError, socket.timeout, ConnectionError) as e:   # a stalled capture: new connection
                        tab.ws.close()
                        tab = open_tab(size)
                        if attempt == 2:
                            tab.problems = [f"ekran görüntüsü alınamadı: {e}"]
                print(f"{size:7} {pg:15} -> {out / name}" + ("" if not tab.problems else "\n    ! " + "\n    ! ".join(tab.problems)))
                failed += bool(tab.problems)
            tab.ws.close()
    finally:
        proc.terminate()
        srv.stop()
        shutil.rmtree(home, ignore_errors=True)
    print(f"{len(pages) * len(sizes)} görüntü, {failed} sorunlu → {out.resolve()}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
