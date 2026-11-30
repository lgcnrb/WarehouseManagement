# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""TLS for the built-in web server (HTTPS: phone browsers open the camera only on a secure page). Pure standard
library — no extra package in the installer: RSA-2048 keys (Miller–Rabin primes from `secrets`), X.509 v3
certificates DER-encoded by hand, signed with RSA PKCS#1 v1.5 / SHA-256.

A local certificate authority of this installation ("Depo Yönetimi yerel CA", 10 years) signs the server certificate
(800 days, host name + LAN IP addresses in subjectAltName, regenerated when those change). A device trusts the
web UI after installing the CA once (/ca page: iPhone profile, Android / Windows / Mac file; desktop: "Bu bilgisayara
güven") — no "not private" warning any more, also after an IP change. The CA carries critical name constraints: it
can sign only private-network addresses (10/8, 172.16/12, 192.168/16, loopback, link-local) and this computer's
names, so its key could never be used to impersonate internet sites. Keys never leave the data folder
(~/.wms/web/)."""
import datetime as _dt
import hashlib
import ipaddress
import json
import secrets
import socket
from base64 import b64encode
from pathlib import Path

E = 65537
_SMALL_PRIMES = [p for p in range(3, 2000, 2) if all(p % q for q in range(3, int(p ** 0.5) + 1, 2))]


# ---------------------------------------------------------------- RSA
def _probable_prime(n: int, rounds: int = 40) -> bool:
    if n < 2:
        return False
    for p in _SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for _ in range(rounds):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _prime(bits: int) -> int:
    while True:
        c = secrets.randbits(bits) | (1 << (bits - 1)) | (1 << (bits - 2)) | 1   # top two bits set: n has full length
        if (c - 1) % E and _probable_prime(c):
            return c


def rsa_key(bits: int = 2048) -> dict:
    while True:
        p, q = _prime(bits // 2), _prime(bits // 2)
        if p == q:
            continue
        n, phi = p * q, (p - 1) * (q - 1)
        if n.bit_length() != bits:
            continue
        d = pow(E, -1, phi)
        return {"n": n, "e": E, "d": d, "p": p, "q": q, "dp": d % (p - 1), "dq": d % (q - 1), "qi": pow(q, -1, p)}


def _sign(key: dict, data: bytes) -> bytes:
    """RSASSA-PKCS1-v1_5 with SHA-256."""
    k = (key["n"].bit_length() + 7) // 8
    digest_info = bytes.fromhex("3031300d060960864801650304020105000420") + hashlib.sha256(data).digest()
    em = b"\x00\x01" + b"\xff" * (k - len(digest_info) - 3) + b"\x00" + digest_info
    m = int.from_bytes(em, "big")
    s1, s2 = pow(m, key["dp"], key["p"]), pow(m, key["dq"], key["q"])        # CRT
    h = (key["qi"] * (s1 - s2)) % key["p"]
    sig = s2 + h * key["q"]
    assert pow(sig, key["e"], key["n"]) == m                                  # self-check before use
    return sig.to_bytes(k, "big")


# ---------------------------------------------------------------- DER
def _len(n: int) -> bytes:
    if n < 0x80:
        return bytes([n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(b)]) + b


def _tlv(tag: int, body: bytes) -> bytes:
    return bytes([tag]) + _len(len(body)) + body


def _int(v: int) -> bytes:
    b = v.to_bytes(max(1, (v.bit_length() + 8) // 8), "big")              # leading 0 keeps it positive
    return _tlv(0x02, b)


def _seq(*parts: bytes) -> bytes:
    return _tlv(0x30, b"".join(parts))


def _oid(dotted: str) -> bytes:
    nums = [int(x) for x in dotted.split(".")]
    out = bytearray([40 * nums[0] + nums[1]])
    for n in nums[2:]:
        chunk = [n & 0x7F]
        n >>= 7
        while n:
            chunk.append(0x80 | (n & 0x7F))
            n >>= 7
        out += bytes(reversed(chunk))
    return _tlv(0x06, bytes(out))


def _utf8(s: str) -> bytes:
    return _tlv(0x0C, s.encode("utf-8"))


def _time(t: _dt.datetime) -> bytes:
    if t.year < 2050:
        return _tlv(0x17, t.strftime("%y%m%d%H%M%SZ").encode())             # UTCTime
    return _tlv(0x18, t.strftime("%Y%m%d%H%M%SZ").encode())                 # GeneralizedTime


def _name(cn: str) -> bytes:
    return _seq(_tlv(0x31, _seq(_oid("2.5.4.3"), _utf8(cn))),
                _tlv(0x31, _seq(_oid("2.5.4.10"), _utf8("WarehouseManagement"))))


def _ext(oid: str, value: bytes, critical: bool = False) -> bytes:
    return _seq(_oid(oid), *([_tlv(0x01, b"\xff")] if critical else []), _tlv(0x04, value))


SHA256_RSA = _seq(_oid("1.2.840.113549.1.1.11"), b"\x05\x00")


DAYS = 800                    # iOS refuses server certificates valid for more than 825 days (even self-signed ones)


CA_DAYS = 3650
PRIVATE_NETS = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "169.254.0.0/16")


def _spki(key: dict) -> bytes:
    return _seq(_seq(_oid("1.2.840.113549.1.1.1"), b"\x05\x00"),
                _tlv(0x03, b"\x00" + _seq(_int(key["n"]), _int(key["e"]))))


def _ski(key: dict) -> bytes:
    return hashlib.sha1(_seq(_int(key["n"]), _int(key["e"]))).digest()


def _validity(days: int) -> bytes:
    now = _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0)
    return _seq(_time(now - _dt.timedelta(days=1)), _time(now + _dt.timedelta(days=days)))


def _ascii(names: list[str]) -> list[str]:
    return [d for d in names if d and d.isascii()]


def ca_certificate(key: dict, cn: str, dns: list[str], days: int = CA_DAYS) -> bytes:
    """DER X.509 v3 root of this installation, name-constrained to private networks + this computer's names."""
    subtrees = [_seq(_tlv(0x87, n.network_address.packed + n.netmask.packed))
                for n in map(ipaddress.ip_network, PRIVATE_NETS)]
    subtrees += [_seq(_tlv(0x82, d.encode("ascii"))) for d in _ascii(dns)]
    exts = _tlv(0xA3, _seq(
        _ext("2.5.29.19", _seq(_tlv(0x01, b"\xff"), _int(0)), critical=True),       # basicConstraints: CA, pathlen 0
        _ext("2.5.29.15", _tlv(0x03, b"\x01\x06"), critical=True),                 # keyUsage: keyCertSign, cRLSign
        _ext("2.5.29.14", _tlv(0x04, _ski(key))),                                 # subjectKeyIdentifier
        _ext("2.5.29.30", _seq(_tlv(0xA0, b"".join(subtrees))), critical=True),   # nameConstraints: permitted only
    ))
    tbs = _seq(_tlv(0xA0, _int(2)), _int(secrets.randbits(63) | 1), SHA256_RSA, _name(cn), _validity(days),
               _name(cn), _spki(key), exts)
    return _seq(tbs, SHA256_RSA, _tlv(0x03, b"\x00" + _sign(key, tbs)))


def certificate(key: dict, cn: str, dns: list[str], ips: list[str], days: int = DAYS,
                ca_key: dict | None = None, ca_cn: str | None = None) -> bytes:
    """DER X.509 v3 server certificate, signed by the CA (ca_key / ca_cn) or self-signed when no CA is given."""
    signer, issuer = (ca_key, ca_cn) if ca_key else (key, cn)
    san = b"".join([_tlv(0x82, d.encode("ascii")) for d in _ascii(dns)] +
                   [_tlv(0x87, ipaddress.ip_address(i).packed) for i in ips])
    exts = [
        _ext("2.5.29.19", _seq(), critical=True),                                   # basicConstraints: not a CA
        _ext("2.5.29.15", _tlv(0x03, b"\x05\xa0"), critical=True),                 # keyUsage: digitalSig, keyEnc
        _ext("2.5.29.37", _seq(_oid("1.3.6.1.5.5.7.3.1"))),                       # extKeyUsage: serverAuth
        _ext("2.5.29.17", _seq(san)),                                             # subjectAltName
        _ext("2.5.29.14", _tlv(0x04, _ski(key))),                                 # subjectKeyIdentifier
    ]
    if ca_key:
        exts.append(_ext("2.5.29.35", _seq(_tlv(0x80, _ski(ca_key)))))           # authorityKeyIdentifier
    tbs = _seq(_tlv(0xA0, _int(2)), _int(secrets.randbits(63) | 1), SHA256_RSA, _name(issuer), _validity(days),
               _name(cn), _spki(key), _tlv(0xA3, _seq(*exts)))
    return _seq(tbs, SHA256_RSA, _tlv(0x03, b"\x00" + _sign(signer, tbs)))


def _read_key(pem: str) -> dict:
    """PKCS#1 RSAPrivateKey PEM written by this module → key dict."""
    from base64 import b64decode
    der = b64decode("".join(x for x in pem.splitlines() if x and not x.startswith("-----")))

    def tl(pos):
        n = der[pos + 1]
        if n < 0x80:
            return pos + 2, n
        k = n & 0x7F
        return pos + 2 + k, int.from_bytes(der[pos + 2:pos + 2 + k], "big")
    i, _ = tl(0)                                          # into the outer SEQUENCE
    vals = []
    while i < len(der):
        start, n = tl(i)
        vals.append(int.from_bytes(der[start:start + n], "big"))
        i = start + n
    _v, n, e, d, p, q, dp, dq, qi = vals
    return {"n": n, "e": e, "d": d, "p": p, "q": q, "dp": dp, "dq": dq, "qi": qi}


def private_key_der(key: dict) -> bytes:
    """PKCS#1 RSAPrivateKey."""
    return _seq(*(_int(v) for v in (0, key["n"], key["e"], key["d"], key["p"], key["q"], key["dp"], key["dq"],
                                    key["qi"])))


def _pem(kind: str, der: bytes) -> str:
    b = b64encode(der).decode()
    return f"-----BEGIN {kind}-----\n" + "\n".join(b[i:i + 64] for i in range(0, len(b), 64)) + f"\n-----END {kind}-----\n"


# ---------------------------------------------------------------- this computer
def local_names() -> tuple[str, list[str], list[str]]:
    """(host name, DNS names, IPv4 addresses) of this computer for subjectAltName and the address shown to users."""
    host = socket.gethostname()
    dns = sorted({host, host.lower(), "localhost"})
    ips = {"127.0.0.1"}
    try:
        for info in socket.getaddrinfo(host, None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    try:                                                 # the address used to reach the LAN (no packet is sent)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
            u.connect(("10.255.255.255", 1))
            ips.add(u.getsockname()[0])
    except OSError:
        pass
    def rank(a: str) -> int:                             # the address to show first: the LAN one
        ip = ipaddress.ip_address(a)
        return 3 if ip.is_loopback else 2 if ip.is_link_local else 0 if ip.is_private else 1
    return host, dns, sorted(ips, key=lambda a: (rank(a), a))


def lan_address() -> str:
    """The IPv4 address of the network card Windows uses to leave this computer ("" if there is no network). Virtual
    cards (WSL / Hyper-V, VMware, Docker…) have private addresses too, but a phone cannot reach those. No packet is
    sent: a UDP connect only asks the routing table. Without a default route (an isolated factory network) the
    private ranges are tried."""
    for target in ("192.0.2.1", "192.168.255.254", "10.255.255.254", "172.31.255.254"):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as u:
                u.connect((target, 1))
                ip = ipaddress.ip_address(u.getsockname()[0])
        except OSError:
            continue
        if not (ip.is_loopback or ip.is_link_local or ip.is_unspecified):
            return str(ip)
    return ""


def _load_json(f: Path):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _soon(until: str, days: int) -> bool:
    return not until or until <= (_dt.date.today() + _dt.timedelta(days=days)).isoformat()


def ensure_ca(folder: Path, host: str, dns: list[str]) -> tuple[dict, str, str]:
    """The installation's CA (ca.pem, ca_key.pem, ca.json): made once, renewed only when it nears expiry or this
    computer's names are no longer inside its name constraints (devices then install it again).
    Returns (key, common name, SHA-256 of the DER)."""
    ca, ca_keyf, meta = folder / "ca.pem", folder / "ca_key.pem", folder / "ca.json"
    have = _load_json(meta)
    if not (ca.exists() and ca_keyf.exists() and have and set(_ascii(dns)) <= set(have.get("dns", []))
            and not _soon(have.get("until", ""), 60)):
        key = rsa_key()
        cn = f"Depo Yönetimi yerel CA · {host}"[:64]
        der = ca_certificate(key, cn, dns)
        ca_keyf.write_text(_pem("RSA PRIVATE KEY", private_key_der(key)), encoding="ascii")
        ca.write_text(_pem("CERTIFICATE", der), encoding="ascii")
        until = (_dt.date.today() + _dt.timedelta(days=CA_DAYS)).isoformat()
        meta.write_text(json.dumps({"cn": cn, "dns": _ascii(dns), "sha256": hashlib.sha256(der).hexdigest(),
                                    "until": until}, ensure_ascii=False), encoding="utf-8")
        have = _load_json(meta)
    return _read_key(ca_keyf.read_text(encoding="ascii")), have["cn"], have["sha256"]


def ensure(folder: Path) -> tuple[Path, Path, str]:
    """cert.pem (server certificate + CA) + key.pem in `folder` for this computer's current names; the server
    certificate is regenerated when names change, it nears expiry or the CA changed. Returns (cert, key, SHA-256)."""
    folder.mkdir(parents=True, exist_ok=True)
    cert, keyf, meta = folder / "cert.pem", folder / "key.pem", folder / "cert.json"
    host, dns, ips = local_names()
    ca_key, ca_cn, ca_sha = ensure_ca(folder, host, dns)
    want = {"dns": dns, "ips": ips}
    have = _load_json(meta)
    if not (cert.exists() and keyf.exists() and have and have.get("names") == want and have.get("ca") == ca_sha
            and not _soon(have.get("until", ""), 30)):
        key = rsa_key()
        der = certificate(key, host, dns, ips, ca_key=ca_key, ca_cn=ca_cn)
        keyf.write_text(_pem("RSA PRIVATE KEY", private_key_der(key)), encoding="ascii")
        cert.write_text(_pem("CERTIFICATE", der) + (folder / "ca.pem").read_text(encoding="ascii"), encoding="ascii")
        until = (_dt.date.today() + _dt.timedelta(days=DAYS)).isoformat()
        meta.write_text(json.dumps({"names": want, "sha256": hashlib.sha256(der).hexdigest(), "until": until,
                                    "ca": ca_sha}), encoding="utf-8")
        have = _load_json(meta)
    return cert, keyf, have["sha256"]


def ca_der(folder: Path) -> bytes:
    """The CA certificate (DER) for devices to install."""
    from base64 import b64decode
    pem = (folder / "ca.pem").read_text(encoding="ascii")
    return b64decode("".join(x for x in pem.splitlines() if x and not x.startswith("-----")))


def ca_info(folder: Path) -> dict:
    """{cn, sha256, until} of the CA ({} before the server first started)."""
    return _load_json(folder / "ca.json") or {}


def mobileconfig(folder: Path) -> bytes:
    """iPhone / iPad configuration profile with the CA (Settings → Profile Downloaded → Install, then
    General → About → Certificate Trust Settings → on)."""
    import uuid
    from xml.sax.saxutils import escape
    info, der = ca_info(folder), ca_der(folder)
    u1 = str(uuid.uuid5(uuid.NAMESPACE_URL, "wms-ca:" + info.get("sha256", ""))).upper()
    u2 = str(uuid.uuid5(uuid.NAMESPACE_URL, "wms-profile:" + info.get("sha256", ""))).upper()
    cn = escape(info.get("cn", "Depo Yönetimi yerel CA"))
    return ("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>PayloadContent</key><array><dict>
<key>PayloadCertificateFileName</key><string>depo-yonetimi-ca.cer</string>
<key>PayloadContent</key><data>""" + b64encode(der).decode() + """</data>
<key>PayloadDescription</key><string>Depo Yönetimi web arayüzü (yalnız yerel ağ adresleri)</string>
<key>PayloadDisplayName</key><string>""" + cn + """</string>
<key>PayloadIdentifier</key><string>com.warehousemanagement.ca.""" + u1 + """</string>
<key>PayloadType</key><string>com.apple.security.root</string>
<key>PayloadUUID</key><string>""" + u1 + """</string>
<key>PayloadVersion</key><integer>1</integer>
</dict></array>
<key>PayloadDisplayName</key><string>Depo Yönetimi — yerel sertifika</string>
<key>PayloadIdentifier</key><string>com.warehousemanagement.profile.""" + u2 + """</string>
<key>PayloadOrganization</key><string>WarehouseManagement</string>
<key>PayloadType</key><string>Configuration</string>
<key>PayloadUUID</key><string>""" + u2 + """</string>
<key>PayloadVersion</key><integer>1</integer>
</dict></plist>
""").encode("utf-8")


def valid_until(folder: Path) -> str:
    """Last day the current certificate is valid (ISO date, '' if unknown)."""
    try:
        return json.loads((folder / "cert.json").read_text(encoding="utf-8")).get("until", "")
    except (OSError, ValueError):
        return ""
