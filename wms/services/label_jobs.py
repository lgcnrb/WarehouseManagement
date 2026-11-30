# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Depo Yönetimi (WarehouseManagement): https://github.com/lgcnrb — see LICENSE.
# SPDX-License-Identifier: MIT
"""Label print history: every print (printer / ZPL / PDF) is stored with its content and can be reprinted as is."""
import json
from collections import Counter

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import LabelJob

KEEP = 1000                       # this many most recent jobs are kept
OUTPUTS = {"PRINT": "Yazıcı", "ZPL": "Etiket yazıcısı (ZPL)", "PDF": "PDF"}
_FIELDS = ("kind", "payload", "sku", "name", "batch", "qty_text", "maker", "title", "location", "expiry",
           "category", "specs", "shelf", "warehouse", "products", "cal")


def _key(it: dict) -> str:
    if it.get("kind") in ("location", "equipment"):
        return it.get("title", "")
    return it.get("sku", "") + (f" · {it['batch']}" if it.get("batch") else "")


def summarize(items: list[dict], limit: int = 6) -> str:
    c = Counter(_key(it) for it in items)
    parts = [f"{k} ×{n}" if n > 1 else k for k, n in list(c.items())[:limit]]
    more = len(c) - limit
    return (", ".join(parts) + (f" +{more} çeşit" if more > 0 else ""))[:300]


def record(s: Session, user: str, template: str, output: str, items: list[dict]) -> LabelJob:
    # batch: None = product label without lot (no line), "" = unlotted stock (prints "no lot") — stored separately
    clean = [{k: it[k] for k in _FIELDS if it.get(k) is not None} for it in items]
    job = LabelJob(username=user, template=template, output=output, count=len(items),
                   summary=summarize(items), items_json=json.dumps(clean, ensure_ascii=False))
    s.add(job)
    s.flush()
    old = s.scalars(select(LabelJob.id).order_by(LabelJob.id.desc()).offset(KEEP)).all()
    if old:
        s.execute(delete(LabelJob).where(LabelJob.id.in_(old)))
    return job


def recent(s: Session, limit: int = 100, text: str = "") -> list[dict]:
    q = select(LabelJob).order_by(LabelJob.id.desc())
    if text:
        q = q.where(LabelJob.summary.ilike(f"%{text}%") | LabelJob.items_json.ilike(f"%{text}%"))
    return [dict(id=j.id, ts=j.ts, user=j.username, template=j.template, output=j.output,
                 output_text=OUTPUTS.get(j.output, j.output), count=j.count, summary=j.summary)
            for j in s.scalars(q.limit(limit))]


def job_items(s: Session, job_id: int) -> tuple[str, list[dict]]:
    """(template name, label data) — for reprinting."""
    j = s.get(LabelJob, job_id)
    if j is None:
        return "", []
    items = json.loads(j.items_json or "[]")
    for it in items:
        it.setdefault("batch", None)
        it.setdefault("qty_text", "")
    return j.template, items
