---
name: test
description: Run the test suite correctly (right Python, offscreen Qt, UTF-8), interpret failures and rerun only what failed. Use after code changes, before commits/builds, or when the user says "test et".
---

# Tests

```bash
PY=/c/Users/selim/miniconda3/envs/cv/python.exe
$PY tools/web_meta.py >/dev/null      # web meta must be fresh, a test checks it
QT_QPA_PLATFORM=offscreen PYTHONIOENCODING=utf-8 $PY -m pytest -q -p no:cacheprovider 2>&1 | grep -E "passed|failed|^FAILED|^E " | head -20
```
- Full suite ≈ 3 minutes: use timeout 600000. For a quick loop run only the touched files
  (`tests/test_<area>.py`), then the full suite once at the end.
- Details of one failure: `… -m pytest -q -p no:cacheprovider tests/test_x.py -k name 2>&1 | grep "^E " | head`.

Common failures and the fix:
- `test_english_ui_has_no_untranslated_text` → add `"Türkçe || English"` lines to `wms/i18n_en_ui.py` (see the
  `translations` skill).
- `test_dictionary_entries_are_well_formed: aynı metne iki farklı çeviri` → the source already exists in
  `wms/i18n_en.py` with another translation: delete the new line, keep the existing one.
- web meta stale → `tools/web_meta.py`.
- lint / code quality (unused import, layer rule: services must not import ui) → fix the code, don't silence.
- A test that pins old behaviour the user asked to change → update the test and say so in the report.

Tests run with `WMS_HOME` set to a temp folder (`tests/conftest.py`): they never touch `~/.wms`.
Report: "N passed" or the failing tests with the `E` lines.
