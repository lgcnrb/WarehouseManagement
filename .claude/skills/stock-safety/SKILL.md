---
name: stock-safety
description: Checklist for any change that touches stock movements, locations, lots, counting or the operation screens - keeps stock accurate (guards, ledger = balance, integrity tests). Use before and after editing wms/services/stock.py, counting.py, reservations.py, operation pages or web operations.
---

# Stock safety checklist

Stock accuracy is the top priority of this app. For every flow change:

**Rules that must hold**
- Every quantity change is a `Movement` in the ledger via `wms/services/stock.py`; the balance table mirrors the ledger
  (`stock.verify_balances(s) == []`). Never write balances directly.
- Guards exist twice: service checks **and** DB triggers (`install_guards` in `wms/db.py`). A new rule gets both.
- A product goes only to its **defined locations**; putaway from receiving only **with the lot and the whole lot**;
  lot = package from the receipt (14-digit code, last 4 = package no; old dashed codes stay valid — use stock helpers).
- Flow: receiving → main store → line-side (KUCUK) → area → consumed / returned. Issue to area only from KUCUK.
- Addressed stock cannot be addressed again (lot level); a source is never offered as a target in pick lists.
- Operators type only quantities; everything else is picked from lists (desktop and web the same).
- Cancel = reverse movements (`reverse_movement`), never delete.
- Desktop and web call the same service functions and show the same warnings (`services/op_warnings.py`).

**Tests to add / run**
- A unit test for the new rule (allowed case + refused case with the Turkish error).
- An integrity test: run the flow (incl. partial quantities, lot split, cancel) and assert
  `stock.verify_balances(s) == []` and no negative balance; `tests/test_invariants.py` and the other integrity tests
  (20 test files call `verify_balances`) must stay green.
- Web: the same operation through `web_pages` gives the same result and error.
- Then the full suite (`test` skill).

Report explicitly: "defter = bakiye tutarlı" with the test names that prove it.
