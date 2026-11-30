# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Pictures of an Excel sheet and the cell each one belongs to (openpyxl's reader skips them): pictures placed in a cell
("rich values") and pictures floating over the sheet (the cell of their top left corner). Only the small XML parts are
read here; a picture's own bytes are read when it is needed."""
import posixpath
import re
import xml.etree.ElementTree as ET
from io import BytesIO
from zipfile import BadZipFile, ZipFile

MAX_XML = 80 * 1024 * 1024             # one XML part
MAX_PICTURE = 60 * 1024 * 1024         # one picture
REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
IMAGE_KEY = "_rvRel:LocalImageIdentifier"


def _name(e) -> str:
    return e.tag.rsplit("}", 1)[-1]


def _all(root, name: str) -> list:
    return [e for e in root.iter() if _name(e) == name]


def _column(letters: str) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


class Pictures:
    """with Pictures(data) as p: p.cells("Sheet") → {(row, column): [part, …]} (row from 1, column from 0)."""

    def __init__(self, source: bytes):
        self.zip = ZipFile(BytesIO(source))
        self.names = set(self.zip.namelist())

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.zip.close()

    def read(self, part: str) -> bytes:
        if self.zip.getinfo(part).file_size > MAX_PICTURE:
            raise ValueError("resim çok büyük")
        return self.zip.read(part)

    def _xml(self, part: str):
        if part not in self.names:
            return None
        if self.zip.getinfo(part).file_size > MAX_XML:
            raise ValueError("Excel'deki resimler okunamadı")
        return ET.fromstring(self.zip.read(part))

    def _rels(self, part: str) -> dict[str, tuple[str, str]]:
        """Relation id → (type, part) of the parts inside the file."""
        folder, name = posixpath.split(part)
        root = self._xml(f"{folder}/_rels/{name}.rels")
        out = {}
        for r in root if root is not None else ():
            if r.get("TargetMode") != "External":
                target = r.get("Target", "")
                full = target[1:] if target.startswith("/") else posixpath.normpath(posixpath.join(folder, target))
                out[r.get("Id")] = (r.get("Type", "").rsplit("/", 1)[-1], full)
        return out

    def cells(self, sheet: str) -> dict[tuple[int, int], list[str]]:
        book, rels = self._xml("xl/workbook.xml"), self._rels("xl/workbook.xml")
        sheets = _all(book, "sheet") if book is not None else []
        rid = next((x.get(REL_ID + "id") for x in sheets if x.get("name") == sheet), None)
        part = rels.get(rid, ("", ""))[1]
        if part not in self.names:
            return {}
        out: dict[tuple[int, int], list[str]] = {}
        values = self._in_cell()
        for c in _all(self._xml(part), "c") if values else ():
            pic = values.get(int(c.get("vm") or 0))
            m = re.fullmatch(r"([A-Z]+)(\d+)", c.get("r") or "")
            if pic and m:
                out.setdefault((int(m.group(2)), _column(m.group(1))), []).append(pic)
        for kind, drawing in self._rels(part).values():
            root = self._xml(drawing) if kind == "drawing" else None
            links = self._rels(drawing) if root is not None else {}
            for anchor in root if root is not None else ():
                start = next((e for e in anchor if _name(e) == "from"), None)
                if start is None:
                    continue
                at = {_name(e): int(e.text or 0) for e in start}
                for blip in _all(anchor, "blip"):
                    pic = links.get(blip.get(REL_ID + "embed"), ("", ""))[1]
                    if pic in self.names:
                        out.setdefault((at["row"] + 1, at["col"]), []).append(pic)
        return out

    def _in_cell(self) -> dict[int, str]:
        """A cell's "vm" number → picture part. The way there: value metadata → rich value → its picture relation."""
        meta, rich = self._xml("xl/metadata.xml"), self._xml("xl/richData/rdrichvalue.xml")
        shapes, order = self._xml("xl/richData/rdrichvaluestructure.xml"), self._xml("xl/richData/richValueRel.xml")
        if any(x is None for x in (meta, rich, shapes, order)):
            return {}
        links = self._rels("xl/richData/richValueRel.xml")
        parts = [links.get(x.get(REL_ID + "id"), ("", ""))[1] for x in _all(order, "rel")]
        keys = [[k.get("n") for k in _all(x, "k")] for x in _all(shapes, "s")]
        pictures = []                                         # rich value number → part ("" = not a picture)
        for rv in _all(rich, "rv"):
            names, vals = keys[int(rv.get("s") or 0)], [v.text for v in _all(rv, "v")]
            pictures.append(parts[int(vals[names.index(IMAGE_KEY)])] if IMAGE_KEY in names else "")
        types = [x.get("name") for x in _all(meta, "metadataType")]
        future = next((x for x in _all(meta, "futureMetadata") if x.get("name") == "XLRICHVALUE"), None)
        blocks = [next((int(x.get("i")) for x in _all(bk, "rvb")), None)
                  for bk in (future if future is not None else ()) if _name(bk) == "bk"]
        vm = next(iter(_all(meta, "valueMetadata")), None)
        out = {}
        for n, bk in enumerate([x for x in (vm if vm is not None else ()) if _name(x) == "bk"], 1):
            for rc in _all(bk, "rc"):
                if types[int(rc.get("t")) - 1] == "XLRICHVALUE":
                    i = blocks[int(rc.get("v"))]
                    if i is not None and pictures[i] in self.names:
                        out[n] = pictures[i]
        return out


def cells(source: bytes, sheet: str) -> dict[tuple[int, int], list[str]]:
    """The pictures of the sheet; a file whose picture data is damaged or unknown raises ValueError."""
    try:
        with Pictures(source) as p:
            return p.cells(sheet)
    except (BadZipFile, KeyError, IndexError, TypeError, ValueError, ET.ParseError, OSError) as e:
        raise ValueError("Excel'deki resimler okunamadı") from e
