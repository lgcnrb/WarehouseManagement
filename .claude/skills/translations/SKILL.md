---
name: translations
description: Add English translations for new Turkish UI texts (desktop and web) and fix i18n test failures. Use after adding or changing any user-visible Turkish string.
---

# Translations (Turkish UI → English)

- Turkish is the source language in the code. English lives in `wms/i18n_en_ui.py` (newer) and `wms/i18n_en.py`
  (older); both are loaded. One line per text: `Türkçe metin || English text`.
- Insert new lines right after the line that starts with `Depolar arası ||` in `wms/i18n_en_ui.py` (keeps the diff
  in one place). Skip sources that already exist in either file.
- Patterns: `{}` placeholders (`'{}' kullanan makineler · {} || Machines using '{}' · {}`); arguments are translated
  recursively. A pattern needs ≥ 3 letters of literal text. Multi-line messages are translated line by line.
- Data words (product / machine names, codes, user notes) are **not** translated.
- Web texts: `L.key = "Türkçe"` in `wms/web/static/pages.js`, shown with `t("key")` / `tf("key", {n})`; they are
  translated through the same dictionary — add the Turkish sentence there too. Then `tools/web_meta.py`.
- The log file is English via `i18n.en()` (same dictionary): new audit / message patterns also make the log English.

Check:
```bash
QT_QPA_PLATFORM=offscreen PYTHONIOENCODING=utf-8 /c/Users/selim/miniconda3/envs/cv/python.exe -m pytest -q -p no:cacheprovider tests/test_i18n.py
```
`çevrilmemiş metinler: {...}` lists what is missing; `aynı metne iki farklı çeviri` means a duplicate source —
remove the new line. The checker only sees texts on pages it opens: translate dialog / tooltip / placeholder texts
anyway.
