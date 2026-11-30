# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Lists the user-visible Turkish texts in the source code (for maintaining the English dictionary).

Usage:  python tools/i18n_extract.py            → prints the ones missing from the dictionary
        python tools/i18n_extract.py --all      → prints all
f-strings come out as templates with {} placeholders (e.g. "{} items awaiting putaway" in Turkish).
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import wms_loader  # noqa: E402
wms_loader.prefer_pure_sqlalchemy()

SKIP_FILES = {"factory_demo.py", "demo.py", "log.py", "i18n.py", "i18n_en.py", "i18n_en_ui.py", "belts.py", "selftest.py",
              "autostart.py", "zpl.py", "rawprint.py"}
SKIP_CALLS = {"debug", "exception", "execute", "text", "getLogger", "setValue", "setObjectName",
              "setProperty", "property", "startswith", "endswith", "split", "replace", "strftime", "strptime",
              "join", "format", "setStyleSheet", "QSettings", "QColor", "getattr", "hasattr", "setattr", "Path", "open", "joinpath", "with_suffix", "mkdir", "glob", "rglob", "re", "compile",
              "match", "search", "sub", "fullmatch", "connect", "emit", "icon", "Signal", "pyqtSignal"}
LOG_NAMES = {"log", "logger", "_log", "applog", "LOG"}
TR = re.compile(r"[A-Za-zçğıöşüÇĞİÖŞÜ]")
TR_CHARS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")
SQL = re.compile(r"\b(SELECT|WHEN|BEGIN|VARCHAR|INTEGER|ALTER TABLE|NOT EXISTS|NEW\.|OLD\.|PRAGMA)\b")


def _template(node: ast.JoinedStr) -> str:
    out = []
    for v in node.values:
        if isinstance(v, ast.Constant):
            out.append(str(v.value))
        else:
            out.append("{}")
    return "".join(out)


def _visible(s: str) -> bool:
    t = s.strip()
    if len(t) < 2 or not TR.search(t) or SQL.search(t):
        return False
    if re.fullmatch(r"[a-z_][a-z0-9_.\-]*", t):              # key / identifier
        return False
    if re.fullmatch(r"[A-Z_][A-Z0-9_:\-]*", t) and not TR_CHARS.search(t):   # CONSTANT
        return False
    if re.fullmatch(r"[A-Z][a-z]+(?:[A-Z][a-z]*)+", t):     # SinifAdi
        return False
    if t.startswith(("QWidget", "Q", "#", "%", "http", "<", "background", "font-", "border", "color:",
                     "padding", "*.", "Software\\")) and not TR_CHARS.search(t):
        return False
    if "{" in t and ":" in t and ";" in t:                    # style sheet
        return False
    if "|" in t and re.search(r"\|(sayı|metin|seçim)\|", t):  # category field definition
        return False
    return bool(TR_CHARS.search(t) or " " in t or t[0].isupper())


def collect(path: Path):
    src = path.read_text(encoding="utf-8-sig")
    tree = ast.parse(src)
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):   # docstring
            b = getattr(node, "body", [])
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant):
                skip.add(id(b[0].value))
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            owner = f.value if isinstance(f, ast.Attribute) else None
            owner_name = getattr(owner, "id", "") or getattr(owner, "attr", "")
            is_log = owner_name in LOG_NAMES or (isinstance(owner, ast.Call)
                                                 and getattr(owner.func, "attr", "") in {"get", "getLogger"})
            if name in SKIP_CALLS or is_log:
                for a in [*node.args, *[k.value for k in node.keywords]]:
                    for sub in ast.walk(a):
                        skip.add(id(sub))
        if isinstance(node, ast.Subscript):                  # d["anahtar"]
            for sub in ast.walk(node.slice):
                skip.add(id(sub))
        if isinstance(node, ast.Compare):                    # x == "DEGER", "a" in x
            for sub in [node.left, *node.comparators]:
                for s2 in ast.walk(sub):
                    if isinstance(s2, ast.Constant):
                        skip.add(id(s2))
    found = []
    for node in ast.walk(tree):
        if id(node) in skip:
            continue
        if isinstance(node, ast.JoinedStr):
            for v in node.values:
                skip.add(id(v))
            s = _template(node)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            s = node.value
        else:
            continue
        for part in s.split("\n"):
            if _visible(part):
                found.append((part.strip(), node.lineno))
    return found


def main():
    show_all = "--all" in sys.argv
    from wms import i18n_en, i18n_en_ui
    known = {line.split(" || ", 1)[0].strip() for d in (i18n_en.DATA, i18n_en_ui.DATA)
             for line in d.splitlines() if " || " in line}
    seen = {}
    for p in sorted((ROOT / "wms").rglob("*.py")):
        if p.name in SKIP_FILES:
            continue
        for s, line in collect(p):
            seen.setdefault(s, f"{p.relative_to(ROOT)}:{line}")
    out = [(s, w) for s, w in seen.items() if show_all or s not in known]
    for s, w in out:
        print(f"{w}\t{s}")
    print(f"# {len(out)} / {len(seen)}", file=sys.stderr)


if __name__ == "__main__":
    main()
