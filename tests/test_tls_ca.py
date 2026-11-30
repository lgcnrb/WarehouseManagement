"""Local CA of the web server: devices that install it trust the server certificate (OpenSSL verification, name
constraints honoured); a certificate for an internet address signed by the same CA is rejected."""
import socket
import ssl
import threading
from pathlib import Path

import pytest

from wms.web import tls


def _handshake(tmp: Path, cert_pem: str, key_pem: str, ca_pem: Path, name: str) -> None:
    """TLS handshake with a throw-away server presenting cert_pem; raises ssl.SSLCertVerificationError if refused."""
    (tmp / "c.pem").write_text(cert_pem, encoding="ascii")
    (tmp / "k.pem").write_text(key_pem, encoding="ascii")
    sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    sctx.load_cert_chain(tmp / "c.pem", tmp / "k.pem")
    lsock = socket.socket()
    lsock.bind(("127.0.0.1", 0))
    lsock.listen(1)

    def serve():
        conn, _ = lsock.accept()
        try:
            with sctx.wrap_socket(conn, server_side=True):
                pass
        except (ssl.SSLError, OSError):
            pass
    th = threading.Thread(target=serve, daemon=True)
    th.start()
    cctx = ssl.create_default_context(cafile=str(ca_pem))
    try:
        with socket.create_connection(lsock.getsockname(), timeout=10) as raw:
            with cctx.wrap_socket(raw, server_hostname=name):
                pass
    finally:
        lsock.close()
        th.join(5)


@pytest.fixture(scope="module")
def web(tmp_path_factory):
    folder = tmp_path_factory.mktemp("web")
    cert, key, fp = tls.ensure(folder)
    return folder, cert, key, fp


def test_server_certificate_trusted_through_the_ca(web, tmp_path):
    folder, cert, key, _fp = web
    _handshake(tmp_path, cert.read_text(encoding="ascii"), key.read_text(encoding="ascii"), folder / "ca.pem",
               "127.0.0.1")                                     # IP in subjectAltName, chain to the installed CA


def test_name_constraints_block_internet_names(web, tmp_path):
    folder, *_ = web
    ca_key = tls._read_key((folder / "ca_key.pem").read_text(encoding="ascii"))
    info = tls.ca_info(folder)
    leaf_key = tls.rsa_key()
    evil = tls.certificate(leaf_key, "evil", ["example.com"], ["8.8.8.8"], ca_key=ca_key, ca_cn=info["cn"])
    pem = tls._pem("CERTIFICATE", evil) + (folder / "ca.pem").read_text(encoding="ascii")
    with pytest.raises(ssl.SSLCertVerificationError):
        _handshake(tmp_path, pem, tls._pem("RSA PRIVATE KEY", tls.private_key_der(leaf_key)), folder / "ca.pem",
                   "example.com")


def test_ca_is_kept_and_profile_is_valid(web):
    folder, _cert, _key, fp = web
    sha = tls.ca_info(folder)["sha256"]
    assert tls.ensure(folder)[2] == fp and tls.ca_info(folder)["sha256"] == sha    # nothing regenerated
    prof = tls.mobileconfig(folder).decode()
    assert "com.apple.security.root" in prof and prof.count("<data>") == 1
    import plistlib
    assert plistlib.loads(tls.mobileconfig(folder))["PayloadContent"][0]["PayloadContent"] == tls.ca_der(folder)


def test_web_server_serves_ca_downloads_without_sign_in(tmp_path):
    """A client that trusts only the CA connects with full verification; /ca, /ca.crt, /ca.mobileconfig need no login."""
    import urllib.request
    from wms.db import init_db, make_engine
    from wms.web.server import WebServer
    eng = make_engine(f"sqlite:///{(tmp_path / 'w.db').as_posix()}")
    init_db(eng)
    srv = WebServer(eng, tmp_path / "data", port=0, host="127.0.0.1")
    srv.start()
    try:
        ctx = ssl.create_default_context(cafile=str(tmp_path / "data" / "web" / "ca.pem"))   # hostname checked too
        get = lambda p: urllib.request.urlopen(f"https://127.0.0.1:{srv.port}{p}", context=ctx, timeout=15)
        with get("/ca.crt") as r:
            assert r.headers["Content-Type"] == "application/x-x509-ca-cert"
            assert r.read() == tls.ca_der(tmp_path / "data" / "web")
        with get("/ca.mobileconfig") as r:
            assert r.headers["Content-Type"] == "application/x-apple-aspen-config" and b"com.apple.security.root" in r.read()
        with get("/ca") as r:
            assert "ca.mobileconfig" in r.read().decode()
    finally:
        srv.stop()
