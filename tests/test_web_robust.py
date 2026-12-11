# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Web UI robustness: a client that goes away is not a server error; null is never printed on a page."""
import re
import shutil
import subprocess
from types import SimpleNamespace
from urllib.parse import urlparse

import pytest

from wms.web import server


def test_web_version_checks_do_not_overlap_and_report_connection_loss():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is needed for the browser synchronization regression")
    script = r"""
const assert = require("node:assert/strict");
const source = require("node:fs").readFileSync(process.argv[1], "utf8");
const sync = source.slice(source.indexOf("let LIVE"), source.indexOf("const t ="));
const transport = source.slice(source.indexOf("const AI_PREVIEW_ENDPOINTS"), source.indexOf("const rd ="));
let busy = false, checkout, calls = 0, reloads = 0;
const status = { hidden: true }, root = { isConnected: true };
const document = { hidden: false, querySelector: () => busy };
const t = key => key, $ = id => id === "app" ? root : status, refreshShell = () => {};
const showLogin = () => {};
const fetch = () => { calls++; return new Promise((resolve, reject) => { checkout = { resolve, reject }; }); };
const { checkVersion, api, live } = new Function("document", "$", "t", "fetch", "refreshShell", "showLogin", "owner",
  "let ME = owner; " + sync + transport + "return {checkVersion, api, live};")(
    document, $, t, fetch, refreshShell, showLogin, {});
const respond = (v, pending = checkout) => pending.resolve(new Response(JSON.stringify({ v })));
live(() => { reloads++; });
(async () => {
  const first = checkVersion();
  await checkVersion();
  assert.equal(calls, 1);
  respond(1);
  await first;
  const offline = checkVersion();
  checkout.reject(new TypeError("disconnected"));
  await offline;
  assert.equal(status.hidden, false);
  busy = true;
  const editing = checkVersion();
  respond(1);
  await editing;
  assert.equal(reloads, 0);
  assert.equal(status.hidden, true);
  busy = false;
  const recovered = checkVersion();
  respond(1);
  await recovered;
  assert.equal(reloads, 1);
  const unavailable = api("version");
  checkout.resolve(new Response("<html>Unavailable</html>", { status: 503 }));
  await assert.rejects(unavailable, { status: 503 });
  const interruptedWrite = api("op", {});
  checkout.reject(new TypeError("disconnected"));
  await assert.rejects(interruptedWrite, { kind: "network", message: "unconfirmedSave" });
  assert.equal(calls, 6);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    subprocess.run([node, "-e", script, str(server.static_dir() / "app.js")], check=True, timeout=15)


@pytest.mark.parametrize("error", [ConnectionAbortedError(10053, "aborted"), ConnectionResetError(), BrokenPipeError()])
def test_client_that_goes_away_is_not_a_server_error(error, monkeypatch):
    def gone(*_a):
        raise error

    logged, closed = [], []
    monkeypatch.setattr(server._log, "exception", lambda *a: logged.append(a))
    handler = SimpleNamespace(_static=gone, _send_json=lambda *a, **k: pytest.fail("nobody is there to answer"),
                              _detail="", close_connection=False)
    server._Handler._route(handler, "GET", urlparse("/index.html"))          # while a request is being answered
    assert handler.close_connection and not logged

    conn = SimpleNamespace(close=lambda: closed.append(True))                # while waiting for the next request
    srv = SimpleNamespace(ssl_ctx=SimpleNamespace(wrap_socket=lambda *a, **k: conn), RequestHandlerClass=gone)
    server._TLSServer.finish_request(srv, SimpleNamespace(settimeout=lambda _s: None), ("10.0.0.5", 5000))
    assert closed == [True]


def _calls(text: str):
    """(position, arguments) of every replaceChildren / append / prepend call; strings and nested brackets respected."""
    for m in re.finditer(r"\.(?:replaceChildren|append|prepend)\(", text):
        i = start = m.end()
        depth, quote, args = 1, "", []
        while depth and i < len(text):
            c = text[i]
            if quote:
                if c == "\\":
                    i += 1
                elif c == quote:
                    quote = ""
            elif c in "\"'`":
                quote = c
            elif c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
                if not depth:
                    args.append(text[start:i])
            elif c == "," and depth == 1:
                args.append(text[start:i])
                start = i + 1
            i += 1
        yield m.start(), args


def test_null_is_never_printed_on_a_page():
    """The DOM's own replaceChildren / append write a null argument as the word "null" — use put() or h()."""
    bad = []
    for f in sorted(server.static_dir().glob("*.js")):
        text = f.read_text(encoding="utf-8")
        bad += [f"{f.name}:{text.count(chr(10), 0, pos) + 1}" for pos, args in _calls(text)
                for a in args if re.search(r":\s*null\s*$", a)]
    assert bad == []


def _fake_udp(routes: dict):
    """A socket whose connect() only looks up the route: {target: local address}; unknown target = no route."""
    class Udp:
        def __init__(self, *_a):
            self.ip = ""

        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

        def connect(self, addr):
            if addr[0] not in routes:
                raise OSError("no route")
            self.ip = routes[addr[0]]

        def getsockname(self):
            return self.ip, 1
    return Udp


def test_lan_address_is_the_card_with_the_route(monkeypatch):
    from wms.web import tls
    monkeypatch.setattr(tls.socket, "socket", _fake_udp({"192.0.2.1": "192.168.50.20", "172.31.255.254": "172.27.58.1"}))
    assert tls.lan_address() == "192.168.50.20"
    monkeypatch.setattr(tls.socket, "socket", _fake_udp({"192.0.2.1": "169.254.3.4", "10.255.255.254": "10.0.0.7"}))
    assert tls.lan_address() == "10.0.0.7"                  # isolated network: a private range is used
    monkeypatch.setattr(tls.socket, "socket", _fake_udp({}))
    assert tls.lan_address() == ""


@pytest.mark.parametrize("main, urls, other", [
    ("192.168.50.20", ["192.168.50.20", "PC"], ["172.27.58.1", "192.168.89.1"]),     # QR = the reachable address
    ("", ["172.27.58.1", "192.168.50.20", "192.168.89.1", "PC"], []),               # unknown: all of them
])
def test_phone_address_comes_first(tmp_path, monkeypatch, main, urls, other):
    from wms.db import init_db, make_engine
    from wms.web import tls
    engine = make_engine(f"sqlite:///{tmp_path / 'a.db'}")
    init_db(engine)
    cards = ["172.27.58.1", "192.168.50.20", "192.168.89.1", "169.254.9.9", "127.0.0.1"]
    monkeypatch.setattr(tls, "local_names", lambda: ("PC", ["PC", "localhost", "pc"], cards))
    monkeypatch.setattr(tls, "lan_address", lambda: main)
    srv = server.WebServer(engine, tmp_path, port=0, host="127.0.0.1")
    srv.start()
    try:
        assert srv.urls == [f"https://{x}:{srv.port}" for x in urls]
        assert srv.other_urls == [f"https://{x}:{srv.port}" for x in other]
    finally:
        srv.stop()
        engine.dispose()


def test_web_uses_the_application_icon():
    from wms.ui.app_icon import SVG
    assert (server.static_dir() / "icon.svg").read_text(encoding="utf-8").strip() == SVG.strip()


def test_kicked_sessions_are_pruned_and_bounded(tmp_path, monkeypatch):
    from wms.db import init_db, make_engine
    engine = make_engine(f"sqlite:///{tmp_path / 'k.db'}")
    init_db(engine)
    srv = server.WebServer(engine, tmp_path, port=0, host="127.0.0.1")
    monkeypatch.setattr(server, "MAX_KICKED", 3)
    srv.kicked["old"] = ("expired", 1.0)
    for i in range(5):
        srv.record_kicked(f"tok-{i}", f"reason-{i}")
    assert "old" not in srv.kicked
    assert len(srv.kicked) <= 3
    assert srv.pop_kicked("tok-4") == "reason-4"
    assert srv.pop_kicked("tok-4") is None
    engine.dispose()


def test_login_rate_limit_blocks_excessive_failures_and_resets(tmp_path):
    import json as _json
    import ssl as _ssl
    import urllib.error
    import urllib.request
    from wms.db import init_db, make_engine, session_scope
    from wms.services import auth
    engine = make_engine(f"sqlite:///{tmp_path / 'rl.db'}")
    init_db(engine)
    with session_scope(engine) as s:
        auth.create_user(s, "webuser", "Web User", "OPERATOR", "Pass1234", web_access=True)
    srv = server.WebServer(engine, tmp_path, port=0, host="127.0.0.1")
    srv.login_max_fails = 3
    srv.start()
    ctx = _ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = _ssl.CERT_NONE

    def post_login(username, password):
        body = _json.dumps({"username": username, "password": password}).encode("utf-8")
        req = urllib.request.Request(f"https://127.0.0.1:{srv.port}/api/login", data=body,
                                     headers={"Content-Type": "application/json", "X-WMS": "1"})
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
                return r.status, _json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, _json.loads(e.read().decode("utf-8"))

    try:
        for _ in range(3):
            code, _ = post_login("nobody", "wrongpass1")
            assert code == 400
        code, payload = post_login("webuser", "Pass1234")
        assert code == 429 and "denemesi" in payload["error"]
        srv.clear_login_failures("127.0.0.1")
        code, payload = post_login("webuser", "Pass1234")
        assert code == 200 and payload["username"] == "webuser"
    finally:
        srv.stop()
        engine.dispose()


def test_tls_server_rejects_when_connection_limit_is_reached():
    import threading
    closed = []
    sem = threading.BoundedSemaphore(1)
    assert sem.acquire(blocking=False)
    srv = SimpleNamespace(_conn_sem=sem, ssl_ctx=SimpleNamespace(wrap_socket=lambda *a, **k: pytest.fail("should not wrap")),
                          RequestHandlerClass=lambda *a: pytest.fail("should not handle"))
    req = SimpleNamespace(close=lambda: closed.append(True), settimeout=lambda _s: None)
    server._TLSServer.finish_request(srv, req, ("10.0.0.9", 5000))
    assert closed == [True]
    sem.release()
