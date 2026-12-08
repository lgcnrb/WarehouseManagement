# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Shared lists: brands, suppliers and technical values. Nobody types these names freely — they are picked from one
list, so "SKF / Skf / S.K.F." or "24V / 24 v" never become two different things.

- `canonical()` turns any spelling into the one in the list (letter case, Turkish letters, spaces, dots and dashes do not
  count), so every way in (product form, Excel import, web) stores the same spelling.
- New values are added only with the catalog permission and are checked for look-alikes first.
- Similar names already in the data can be merged into one spelling (`similar_groups` / `merge`)."""
import difflib
import re
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import authz
from ..errors import DomainError
from ..models import PickValue, Product, Supplier
from . import spec_presets

BRAND, SUPPLIER, CONSUMABLE = "brand", "supplier", "consumable"
PLATE_PROP = "plateprop"             # nameplate property names (services/nameplate); values: "plate:<property>"
EQ_TYPE, PERSON, EQ_PLACE = "eqtype", "person", "eqplace"    # equipment register (services/equipment)
EQUIPMENT_KINDS = (EQ_TYPE, PERSON, EQ_PLACE)
KIND_LABELS = {BRAND: "Marka", SUPPLIER: "Tedarikçi", CONSUMABLE: "Sarf malzeme türü",
               PLATE_PROP: "Makine etiketi özelliği", EQ_TYPE: "Ekipman türü", PERSON: "Kişi", EQ_PLACE: "Ekipman yeri"}
EQUIPMENT_TYPES = ("Ölçü aleti", "El aleti", "Alet seti", "Elektrikli el aleti", "Kaldırma / taşıma", "Kaynak / kesme",
                   "İş güvenliği", "Bilgisayar / terminal", "Temizlik ekipmanı")
EQUIPMENT_PLACES = ("Ana depo", "Küçük depo", "Bakım atölyesi", "Alet arabası")
# sarf (consumable) types offered from the start; more can be added on the Lists page
CONSUMABLE_TYPES = ("Kayış / bant", "Bağlama / sıkıştırma plastiği", "Conta / O-ring", "Filtre", "Yağ / gres",
                    "Kimyasal", "Elektronik sarf", "Kesici / aşındırıcı", "Temizlik / bakım sarfı")
SIMILAR = 0.86                       # look-alike ratio (e.g. "Festo" / "Fexto"); identical keys are always duplicates
UNITS = {u.lower(): u for fields in spec_presets.PRESETS.values() for us in fields.values() for u in us}


class PickListError(DomainError):
    pass


class SimilarExists(PickListError):
    """A look-alike value exists; `similar` lists them (the user may confirm and add anyway)."""

    def __init__(self, msg: str, similar: list[str]):
        super().__init__(msg)
        self.similar = similar


def key(text: str) -> str:
    """Comparison key: lower case, Turkish letters as plain letters, only letters and digits ("S.K.F." → "skf")."""
    t = (text or "").translate(str.maketrans("ıİşŞğĞüÜöÖçÇâÂîÎûÛ", "iissgguuoocciaiiuu")).lower()
    return re.sub(r"[^0-9a-z]+", "", t)


def tidy(text: str) -> str:
    """Display spelling of a new value: single spaces, no spaces at the ends."""
    return " ".join((text or "").split())


def _builtin(kind: str) -> tuple | None:
    """Built-in choices of a list (kept first, in their logical order); None = list without built-in choices."""
    if kind == CONSUMABLE:
        return CONSUMABLE_TYPES
    if kind == EQ_TYPE:
        return EQUIPMENT_TYPES
    if kind == EQ_PLACE:
        return EQUIPMENT_PLACES
    if kind == PERSON:
        return ()
    if kind.startswith("spec:"):
        return spec_presets.CHOICES.get(kind[5:], ())
    if kind == PLATE_PROP or kind.startswith("plate:"):
        from . import nameplate
        return tuple(p for p, _ in nameplate.PROPS) if kind == PLATE_PROP else nameplate.CHOICES.get(kind[6:], ())
    return None


def _dynamic(s: Session, kind: str) -> tuple:
    """Choices that come from other records: people = the app's users (by name), places = lines and machines."""
    if kind == PERSON:
        from ..models import User
        return tuple(dict.fromkeys(u.full_name or u.username for u in s.scalars(select(User).where(User.active.is_(True))
                                                                               .order_by(User.full_name))))
    if kind == EQ_PLACE:
        from ..models import Machine
        ms = list(s.scalars(select(Machine).where(Machine.active.is_(True)).order_by(Machine.line, Machine.name)))
        return tuple(dict.fromkeys([m.line for m in ms if m.line] + [m.name for m in ms]))
    return ()


def _equipment(s: Session):
    from ..models import Equipment
    return list(s.scalars(select(Equipment)))


EQ_FIELD = {EQ_TYPE: "type", PERSON: "person", EQ_PLACE: "place"}


def _machines(s: Session):
    from ..models import Machine
    return list(s.scalars(select(Machine)))


def spec_kind(prop: str) -> str:
    return f"spec:{prop}"


# ---------------------------------------------------------------- reading
def values(s: Session, kind: str, with_inactive: bool = False) -> list[str]:
    """The list's names (A→Z, Turkish order). Technical values also include the built-in choices."""
    if kind == SUPPLIER:
        q = select(Supplier.name)
        if not with_inactive:
            q = q.where(Supplier.active.is_(True))
        names = list(s.scalars(q))
    else:
        q = select(PickValue.value).where(PickValue.kind == kind)
        if not with_inactive:
            q = q.where(PickValue.active.is_(True))
        names = list(s.scalars(q))
        builtin = _builtin(kind)
        if builtin is not None:
            if kind in EQUIPMENT_KINDS:                    # built-in, then from records (users / machines), then added
                dyn = _dynamic(s, kind)
                added = sorted((n for n in names if key(n) not in {key(x) for x in (*builtin, *dyn)}), key=key)
                return list(dict.fromkeys([*builtin, *dyn, *added]))
            names = list(dict.fromkeys([*builtin, *names]))
            return names                                   # built-in choices keep their logical order
    return sorted(names, key=lambda n: key(n))


def rows(s: Session, kind: str) -> list[dict]:
    """List page rows: id, name, active, how many products use it."""
    use = usage(s, kind)
    if kind == SUPPLIER:
        items = [(x.id, x.name, x.active) for x in s.scalars(select(Supplier))]
    else:
        items = [(x.id, x.value, x.active) for x in s.scalars(select(PickValue).where(PickValue.kind == kind))]
        builtin = _builtin(kind)
        if builtin is not None:
            have = {key(v) for _, v, _ in items}
            extra = (*builtin, *_dynamic(s, kind)) if kind in EQUIPMENT_KINDS else builtin
            items += [(None, c, True) for c in dict.fromkeys(extra) if key(c) not in have]
    return sorted(({"id": i, "name": n, "active": bool(a), "uses": use.get(n, 0), "builtin": i is None}
                   for i, n, a in items), key=lambda r: key(r["name"]))


def spec_props(s: Session) -> list[str]:
    """Technical properties whose value is text (picked from a list): presets + category text fields + stored ones."""
    from ..models import Category
    import json
    props = {k for fields in spec_presets.PRESETS.values() for k, u in fields.items() if not u}
    for c in s.scalars(select(Category)):
        props |= {f["key"] for f in json.loads(c.fields_json or "[]") if f.get("type") != "number"}
    props |= {k[5:] for k in s.scalars(select(PickValue.kind).where(PickValue.kind.like("spec:%")).distinct())}
    return sorted(props, key=key)


def usage(s: Session, kind: str) -> dict[str, int]:
    """{name: product count}."""
    out: dict[str, int] = {}
    if kind == BRAND:
        for b in s.scalars(select(Product.brand)):
            if b:
                out[b] = out.get(b, 0) + 1
    elif kind == SUPPLIER:
        for name in s.scalars(select(Supplier.name).join(Product, Product.supplier_id == Supplier.id)):
            out[name] = out.get(name, 0) + 1
    elif kind == CONSUMABLE:
        for c in s.scalars(select(Product.consumable)):
            if c:
                out[c] = out.get(c, 0) + 1
    elif kind in EQUIPMENT_KINDS:                                  # equipment records, not products
        f = EQ_FIELD[kind]
        for e in _equipment(s):
            v = getattr(e, f)
            if v:
                out[v] = out.get(v, 0) + 1
    elif kind == PLATE_PROP or kind.startswith("plate:"):          # machines, not products
        for m in _machines(s):
            plate = m.plate
            for v in (plate if kind == PLATE_PROP else [plate.get(kind[6:])]):
                if v:
                    out[v] = out.get(v, 0) + 1
    else:
        prop = kind[5:]
        for p in s.scalars(select(Product)):
            v = p.specs.get(prop)
            if isinstance(v, str) and v:
                out[v] = out.get(v, 0) + 1
    return out


def products_using(s: Session, kind: str, name: str) -> list[dict]:
    """The products that use this name (Lists page: shown under the selected value)."""
    if kind == BRAND:
        prods = s.scalars(select(Product).where(Product.brand == name))
    elif kind == SUPPLIER:
        prods = s.scalars(select(Product).join(Supplier, Product.supplier_id == Supplier.id).where(Supplier.name == name))
    elif kind == CONSUMABLE:
        prods = s.scalars(select(Product).where(Product.consumable == name))
    elif kind in EQUIPMENT_KINDS:                                  # equipment (same columns: code, brand, model, name)
        es = [e for e in _equipment(s) if getattr(e, EQ_FIELD[kind]) == name]
        return [{"id": e.id, "sku": e.code, "brand": e.brand or "", "code": e.model or "", "name": e.name,
                 "active": e.status != "HURDA", "equipment": True} for e in sorted(es, key=lambda e: e.code)]
    elif kind == PLATE_PROP or kind.startswith("plate:"):          # machines (Lists page shows them in the same table)
        ms = [m for m in _machines(s) if (name in m.plate if kind == PLATE_PROP else m.plate.get(kind[6:]) == name)]
        return [{"id": m.id, "sku": m.line or "", "brand": m.maker or "", "code": m.model or "", "name": m.name,
                 "active": m.active, "machine": True} for m in sorted(ms, key=lambda m: m.name)]
    else:
        prop = kind[5:]
        prods = [p for p in s.scalars(select(Product)) if p.specs.get(prop) == name]
    return sorted(({"id": p.id, "sku": p.sku or "", "brand": p.brand, "code": p.code, "name": p.title,
                    "active": p.active} for p in prods), key=lambda d: d["sku"])


def find(s: Session, kind: str, text: str) -> str | None:
    """The list's spelling of `text` (same key), or None."""
    k = key(text)
    if not k:
        return None
    return next((n for n in values(s, kind, with_inactive=True) if key(n) == k), None)


def similar_brand(text: str, names) -> list[str]:
    wanted = key(text)
    hits = []
    for name in names:
        candidate = key(name)
        if not candidate or candidate == wanted or min(len(candidate), len(wanted)) < 2:
            continue
        edits = [op for op in difflib.SequenceMatcher(None, wanted, candidate, autojunk=False).get_opcodes()
                 if op[0] != "equal"]
        single_edit = len(edits) == 1 and max(edits[0][2] - edits[0][1], edits[0][4] - edits[0][3]) == 1
        adjacent_swap = (len(wanted) == len(candidate) and len(edits) == 2
                         and any(wanted[:i] + wanted[i:i + 2][::-1] + wanted[i + 2:] == candidate
                                 for i in range(len(wanted) - 1)))
        if single_edit or adjacent_swap:
            hits.append(name)
    return hits


def similar(s: Session, kind: str, text: str) -> list[str]:
    """Look-alike names in the list (not the identical key)."""
    k = key(text)
    out = []
    for n in values(s, kind, with_inactive=True):
        nk = key(n)
        if nk and nk != k and (difflib.SequenceMatcher(None, k, nk).ratio() >= SIMILAR
                               or (len(k) >= 3 and len(nk) >= 3 and (k.startswith(nk) or nk.startswith(k)))):
            out.append(n)
    return out


# ---------------------------------------------------------------- the guard used by every save
def canonical(s: Session, kind: str, text: str) -> str:
    """The stored spelling: the list's spelling if the value is already known (any letter case / punctuation), else the
    tidied text, registered in the list (so the next person picks it). Empty stays empty."""
    t = tidy(text)
    if not t:
        return ""
    hit = find(s, kind, t)
    if hit:
        return hit
    if kind == BRAND:
        hits = similar_brand(t, values(s, kind, with_inactive=True))
        if hits:
            raise SimilarExists(f"Benzer marka var: {', '.join(hits)}. Mevcut markayı seçin.", hits)
    _insert(s, kind, t, "")
    return t


def canonical_specs(s: Session, specs: dict) -> dict:
    """Text values of technical properties in the list's spelling (numbers stay numbers; "24 V" style values with a unit
    get one spelling: number + space + unit)."""
    out = {}
    for prop, v in specs.items():
        prop = tidy(str(prop))
        if isinstance(v, str):
            v = tidy(v)
            m = re.fullmatch(r"([+-]?\d+(?:[.,]\d+)?)\s*(\S+)", v)
            if m and m.group(2).lower() in UNITS:       # a measured value: number + the unit's one spelling ("24v" → "24 V")
                v = f"{m.group(1)} {UNITS[m.group(2).lower()]}"
            elif v:
                v = canonical(s, spec_kind(prop), v)
        out[prop] = v
    return out


def _insert(s: Session, kind: str, name: str, actor: str):
    if kind == SUPPLIER:
        s.add(Supplier(name=name))
    else:
        s.add(PickValue(kind=kind, value=name, created_by=actor, created_at=datetime.now()))
    s.flush()


# ---------------------------------------------------------------- managing the lists (catalog permission)
@authz.needs("catalog", PickListError)
def add(s: Session, kind: str, text: str, actor: str = "", confirm_similar: bool = False) -> str:
    """Adds a new name. The same name in another spelling → error (pick that one); a look-alike → SimilarExists
    unless confirmed."""
    t = tidy(text)
    if not key(t):
        raise PickListError("Ad boş olamaz")
    hit = find(s, kind, t)
    if hit:
        raise PickListError(f"'{hit}' zaten listede — onu seçin")
    sim = similar(s, kind, t)
    if kind == BRAND:
        sim = list(dict.fromkeys([*sim, *similar_brand(t, values(s, kind, with_inactive=True))]))
    if sim and (not confirm_similar or (kind == BRAND and authz.actor() and authz.actor()[0] != "ADMIN")):
        raise SimilarExists(f"Benzer kayıt var: {', '.join(sim)}. Aynı şeyse onu seçin.", sim)
    _insert(s, kind, t, actor)
    _audit(s, actor, f"{_label(kind)} eklendi: {t}")
    return t


@authz.needs("catalog", PickListError)
def rename(s: Session, kind: str, old: str, new: str, actor: str = "") -> str:
    """Corrects a name; every product using it shows the new spelling."""
    new = tidy(new)
    if not key(new):
        raise PickListError("Ad boş olamaz")
    other = find(s, kind, new)
    if other and other != old and key(other) != key(old):
        raise PickListError(f"'{other}' zaten listede — ikisini birleştirmek için Benzer adlar sekmesini kullanın")
    _apply(s, kind, old, new)
    if kind == SUPPLIER:
        sup = s.scalar(select(Supplier).where(Supplier.name == old))
        if sup:
            sup.name = new
    else:
        pv = s.scalar(select(PickValue).where(PickValue.kind == kind, PickValue.value == old))
        if pv:
            pv.value = new
        else:                                           # a built-in choice cannot be renamed, only used
            raise PickListError("Hazır seçenekler değiştirilemez")
    s.flush()
    _audit(s, actor, f"{_label(kind)} düzeltildi: {old} → {new}")
    return new


@authz.needs("catalog", PickListError)
def set_active(s: Session, kind: str, name: str, active: bool, actor: str = ""):
    """Inactive: no longer offered for new choices; products already using it keep it."""
    row = (s.scalar(select(Supplier).where(Supplier.name == name)) if kind == SUPPLIER else
           s.scalar(select(PickValue).where(PickValue.kind == kind, PickValue.value == name)))
    if row is None:
        raise PickListError("Hazır seçenekler pasif yapılamaz")
    row.active = bool(active)
    _audit(s, actor, f"{_label(kind)} {'aktif' if active else 'pasif'}: {name}")


def similar_groups(s: Session, kind: str) -> list[list[dict]]:
    """Groups of look-alike names (same key or close spelling) with their product counts, the most used first."""
    rs = [r for r in rows(s, kind)]
    seen, groups = set(), []
    for i, r in enumerate(rs):
        if r["name"] in seen:
            continue
        g = [r]
        for o in rs[i + 1:]:
            if o["name"] in seen:
                continue
            a, b = key(r["name"]), key(o["name"])
            if a == b or difflib.SequenceMatcher(None, a, b).ratio() >= SIMILAR or \
                    (len(a) >= 3 and len(b) >= 3 and (a.startswith(b) or b.startswith(a))):
                g.append(o)
        if len(g) > 1:
            seen |= {x["name"] for x in g}
            groups.append(sorted(g, key=lambda x: -x["uses"]))
    return groups


@authz.needs("catalog", PickListError)
def merge(s: Session, kind: str, keep: str, others: list[str], actor: str = "") -> int:
    """Products using `others` get `keep`; the other names leave the list. Returns the number of products changed."""
    others = [o for o in others if o != keep]
    if not others:
        raise PickListError("Birleştirilecek başka ad seçin")
    if kind == BRAND:                                   # brand + maker code must stay unique
        codes = {p.code for p in s.scalars(select(Product).where(Product.brand == keep))}
        clash = [f"{p.brand} {p.code}" for p in s.scalars(select(Product).where(Product.brand.in_(others)))
                 if p.code in codes]
        if clash:
            raise PickListError("Aynı üretici kodlu ürün iki markada da var, önce birini düzeltin: " + ", ".join(clash[:5]))
    n = 0
    for o in others:
        n += _apply(s, kind, o, keep)
        if kind == SUPPLIER:
            sup = s.scalar(select(Supplier).where(Supplier.name == o))
            if sup:
                s.delete(sup)
        else:
            pv = s.scalar(select(PickValue).where(PickValue.kind == kind, PickValue.value == o))
            if pv:
                s.delete(pv)
    if kind != SUPPLIER and not s.scalar(select(PickValue).where(PickValue.kind == kind, PickValue.value == keep)) \
            and keep not in spec_presets.CHOICES.get(kind[5:], ()) and keep not in (_builtin(kind) or ()) \
            and (kind not in EQUIPMENT_KINDS or keep not in _dynamic(s, kind)):
        _insert(s, kind, keep, actor)
    s.flush()
    _audit(s, actor, f"{_label(kind)} birleştirildi: {', '.join(others)} → {keep} ({n} ürün)")
    return n


def _apply(s: Session, kind: str, old: str, new: str) -> int:
    """Writes `new` into every product using `old`; returns the count."""
    n = 0
    if kind == BRAND:
        for p in s.scalars(select(Product).where(Product.brand == old)):
            p.brand = new
            n += 1
    elif kind == SUPPLIER:
        target = s.scalar(select(Supplier).where(Supplier.name == new))
        src = s.scalar(select(Supplier).where(Supplier.name == old))
        if target and src and target.id != src.id:
            for p in s.scalars(select(Product).where(Product.supplier_id == src.id)):
                p.supplier_id = target.id
                n += 1
        elif src:
            n = len(list(s.scalars(select(Product.id).where(Product.supplier_id == src.id))))
    elif kind == CONSUMABLE:
        for p in s.scalars(select(Product).where(Product.consumable == old)):
            p.consumable = new
            n += 1
    elif kind in EQUIPMENT_KINDS:
        f = EQ_FIELD[kind]
        for e in _equipment(s):
            if getattr(e, f) == old:
                setattr(e, f, new)
                n += 1
    elif kind == PLATE_PROP or kind.startswith("plate:"):
        for m in _machines(s):
            plate = m.plate
            if kind == PLATE_PROP and old in plate:                  # rename the property, keep the row order
                m.plate = {(new if k == old else k): v for k, v in plate.items() if not (k == new and k != old)}
                n += 1
            elif kind != PLATE_PROP and plate.get(kind[6:]) == old:
                plate[kind[6:]] = new
                m.plate = plate
                n += 1
    else:
        prop = kind[5:]
        for p in s.scalars(select(Product)):
            sp = p.specs
            if sp.get(prop) == old:
                sp[prop] = new
                p.specs = sp
                n += 1
    s.flush()
    return n


def _label(kind: str) -> str:
    if kind.startswith("plate:"):
        return f"Makine etiketi ({kind[6:]})"
    return KIND_LABELS.get(kind) or f"Teknik değer ({kind[5:]})"


def _audit(s: Session, actor: str, text: str):
    from . import auth
    auth.audit(s, actor, "PICKLIST", text)
