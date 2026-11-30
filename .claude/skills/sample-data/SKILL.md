---
name: sample-data
description: Create or refresh sample databases (small demo, large invented factory) for testing, and explain how to open them. Use when the user says "örnek veri", "veriler yok", or a sample DB looks empty.
---

# Sample data

Sets (all movements go through the real services, so guards and ledger = balance apply):
- **fabrika** — `wms/services/factory_demo.py`: ~500 items, ~70 machines, 14 users, 12 months.
- **demo** — `wms/services/demo.py`: small.

Create into a NEW file (the tool refuses to overwrite an existing one — keep it that way):
```bash
/c/Users/selim/miniconda3/envs/cv/python.exe tools/factory_sample.py C:/Users/selim/.wms/x.db
```
It prints counts, "defter = bakiye: TUTARLI" and the health check — report those.

Open: `python .\run.py --db sqlite:///C:/Users/selim/.wms/demo_factory.db` — users `admin/admin1234`,
`muhendis/muhendis123`, `operator/operator123`.
`run.py` `--fabrika` / `--demo` seed only a database **with no users**; a DB where the first-setup screen
already created a user stays empty → create a new file instead (never delete the user's file without asking).

