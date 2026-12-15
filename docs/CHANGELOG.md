# Release notes

Newest first. "Schema N" means the database is upgraded to version N automatically on the first start, after a backup.

## 2.5.0

- Add private team notes and warnings with replies, unread indicators and search.
- Add a responsive period movement report with totals by unit and separate stock corrections.
- Put approved IFS codes on product labels and in stock views. Preserve lot identifiers when scanning.
- Streamline mobile counting and camera dismissal. Save the weekly email workbook locally for review.

## 2.0.23

- Upgrade goods-receipt document import on desktop and web/mobile to support Excel (.xlsx), CSV/TSV, PDF, and photo invoices / packing lists with atomic bulk receiving and one-click lot labels.
- Add IFS/SKU/barcode/normalized-model matching, unmatched-row linking and new-product creation, Gemini Vision AI reading, and zero-API table/JSON paste parsing.
- Add 3-tier duplicate document receipt protection (file SHA-256 fingerprint, document/delivery-note reference, and same-day multi-item content guard, automatically cleared when undone).
- Make the receipt PDF self-test independent of installed fonts, including on headless Windows runners.
- Include the self-test report in CI failure output.

## 2.0.22

- Preview packing lists, delivery notes and invoices in goods receipt on desktop and mobile web. Recognize text from PDFs and use Windows OCR for photos and scanned pages.
- Match registered stock codes, manufacturer codes and supplier barcodes. Review the quantity and transfer one line to the normal goods receipt form.
- Open ChatGPT or Google AI Search with a prepared product research query. Paste the response and select the fields to import.

## 2.0.21

- Administrators can correct individual lots from the web stock list and product card. The form shows the current quantity and difference, requires a reason, and checks that the stock has not changed before saving.
- Mobile stock lists load in smaller batches and restore filters and scroll position when users return.
- Mobile warehouse operations have a searchable product picker and adapt their dialogs when the on-screen keyboard opens.

## 2.0.20

- Omit the source section when a Google AI Search response contains no links.
- Restore the web connection-loss regression check with the current research endpoints.

## 2.0.19

- Use Google AI Search in the browser for product research on desktop and web. Removed the Gemini API integration and its key settings.
- Prepare queries with the exact manufacturer part number, missing category specifications, expected units and sources.
- Paste the answer and approve individual fields before saving. Review several products in a queue while keeping existing catalog values.

## 2.0.18

- Added a part and specification guide with optional Gemini questions and browser research on desktop and web.
- Improved technical data previews, unit conversion and approval of catalog updates.

## 2.0.17

- Added installable PWA support (`manifest.webmanifest`), mobile touch ergonomics, numeric keypads and live-badged bottom navigation including Issue to Area on web.
- Added administrator-verified password recovery and eye toggle to the web login screen.
- Added fast data-entry controls across desktop and web (quantity steppers, expiry and date presets, recent-product chips, live category search, and KPI summaries on Reservations and Movements).

## 2.0.16

- Aligned the Stock by part card fields button with the desktop view controls and prevented its caption from clipping.

## 2.0.15

- Added IFS codes and selectable fields to Stock by part cards on desktop and web.
- Refined Windows Light and Windows Dark on desktop and web, including cards, tables and header contrast.
- Improved dashboard chart colors and labels, and fixed overlapping desktop cards during theme changes.

## 2.0.14

- Added mobile web shortcuts and improved stock layouts at phone widths.
- Restored the line-side warehouse filter and added a home screen icon.

## 2.0.13

- Aligned stock filter controls and added column and photo-size preferences to Stock by part.
- Open product and model searches directly in the browser.

## 2.0.12

- Added appearance previews and separate accent selections for Windows Light and Windows Dark on desktop and web.
- Use the LAN IP for the web server's primary link and QR code.

## 2.0.11

- Standard dark mode uses neutral Windows-style grays on desktop and web. The saved accent returns in light mode.

## 2.0.10

- Refined the shared dark theme with more neutral graphite surfaces.
- On Windows 11 the native main-window title bar matches the app toolbar in light and dark themes.

## 2.0.9

- Refreshed shared desktop and web styles and added a theme setting that follows the device's light or dark mode.
- Stock by part uses the same filters on desktop and web, including category, brand, photo status and per-store minimum quantities. Each page contains up to 40 cards.
- Mobile web tables can be sorted by column in ascending or descending order while displayed as cards.

## 2.0.8

- The web dashboard gives users quick access to the warehouse actions available to their role.
- Stock by part supports part-name and stock-code search, warehouse filters, quantity sorting, pagination and direct access to product details.
- About includes a GitHub card with links to the project repository and developer profile on desktop and web.

## 2.0.7

- Refined the desktop and web themes, including clearer headings, card layouts, keyboard focus and compact navigation.
- The web dashboard preserves the selected period and warehouse during refreshes, ignores stale responses and keeps the last loaded data visible when the server is unreachable.
- Web operations report when a write could not be confirmed so users can check the records before retrying.

## 2.0.6

- Stock by part uses a responsive card grid on desktop and web. Each card shows the part name, stock code, available quantities by store, and an existing product photo when available.

## 2.0.5

- Fixed the web dashboard category chart when stock data is present.
- Added a read-only Stock by part page to the desktop and web menus. It shows each part name and separate available quantities for both stores.

## 2.0.4

- The sidebar groups receiving, transfers and labels under Warehouse operations, area work and the field terminal under Field operations, and counting and reservations under Stock control.
- The area finder matches manufacturer codes. Category and brand filters stay associated with the right products after sorting.
- The illustrated guide shows the three area steps. About lists the available versions and opens the full release history.

## 2.0.3

- Stock rules show explicit zero values separately from missing values. A zero minimum and zero target exclude that warehouse policy from alerts and replenishment suggestions.

## 2.0.2

- **About:** Shows the installed version and provides direct access to the separate release notes.
- **User guide:** Updated screenshots in both languages and documented initial stock thresholds for databases without usage history.

## 2.0.1

- **Product info:** research existing products online with the exact model and brand. The product name is used when no model is recorded.
- **Direct stock correction:** only administrators can correct a lot and reverse the correction. Each change creates a movement with the reason and operator. A stale quantity or active count blocks the correction.
- **Category editor:** one searchable category list with editable names, prefixes and technical fields. Templates add missing fields. Existing stock codes keep their identity when a category is edited.
- **User guide:** updated Turkish and English instructions with release notes in a separate view.

## 2.0.0
- **Numbered hierarchical categories and dotted stock codes:** categories can use dotted numeric prefixes
  (e.g. `01.1.01`) and matching stock codes (`01.1.01-0001`) alongside letter prefixes (`KNV-0001`). Automatic prefix
  derivation, QR label scanning (including Turkish-Q scanner translation), category editor grouping, industrial
  category spec templates (groups `01`–`08`), and initial bulk load (`Kategoriler` sheet) all support the new taxonomy.
- **Dedicated Issue to Area page (`Alana ver`):** separated equipment-area issue, consumption, and return into their
  own page with a searchable, multi-filter product finder and live sidebar badge.
- **Multi-select filters:** searchable checkbox dropdowns for Category, Brand, Status, and Type on the Products and
  Stock pages, with filtered Excel export.
- **Desktop interface refresh & password recovery:** upgraded login screen with administrator-verified *Forgot
  password?* recovery, refreshed dashboard cards and clickable alerts, plain-language actionable report guidance,
  click-to-edit / Enter-to-lock counting inputs protected against accidental scroll, and unified dialog headers.

## 1.9.8
- **Machine and line kept at usage** (schema 35): usage history shows the machine, line, unit, unit price and
  currency of the moment of use. A renamed machine keeps its history. These fields are part of the record seal;
  older records keep their seal, their cost and their unit.
- **Price history** (schema 36): every change of a product's unit price is kept and cannot be edited or deleted.
  New *Price history* report (cost permission only).
- **Safer backups:** a backup is checked before it gets its name. *Test backup…* opens a backup on a temporary copy
  and checks the schema, balances and seals. A restore passes the same test first and is refused while others are
  signed in.
- **Search by measure:** "12,5 mm" or "1,25 cm" finds products by their technical properties.
- Reports: the table search can limit Excel, CSV, PDF and print to the rows shown.
- Guide texts and pictures updated.

## 1.9.7
- **A shelf being counted is locked** (schema 34): while its count is open or waiting for approval, no stock goes in
  or out (service check and database guard). Only that count's approval changes it. Pick suggestions and the
  warehouse FIFO rule skip such shelves, so a transfer is not blocked.
- **A count can be closed** where it was opened, and a counted one without applying its differences. The stock never
  changes (desktop and web).
- **A product is never deleted:** deactivating keeps all its data. Deactivated products have their own list with
  the reason.
- **Clearer costs:** a missing price is shown as "—", never as 0. A total with missing prices is marked incomplete
  and shows how much is priced. New *Cost summary* report (per category, against the previous period, per machine;
  cost permission only). Negative percentages read "−%8,7".

## 1.9.6
- **Desktop interface check:** every page in Turkish and English at 1482, 1280 and 1100 px wide.
- Amounts are never cut: in a narrow card the number gets smaller instead of losing digits.
- Rows of buttons and filters go on in the next line instead of lying on top of each other; the top search box no
  longer covers the date.
- Everything can be reached in a small window: Labels, Reports and the web server section scroll.
- Long alerts wrap; the empty expiry date is translated. Tests open every page in the smallest window.

## 1.9.5
- **Ready for years of use:** tried with 209,130 movements (five years of invented work).
- A lot can be divided more than 99 times: later parts get "00" and six digits. Old labels stay valid.
- Saving no longer slows down as the history grows (lot codes found through an index; expiry index, schema 33).
- Second backup place: pictures are copied too, one backup of each of the last 12 months is kept, and the fullest
  backup is kept after data loss, so empty backups cannot push out every good one.

## 1.9.4
- **Lists page repaired:** tables keep their width, a new section starts clean, the selection stays after a refresh,
  buttons are active only with a selected row.
- Categories: old property rows disappear at once, long lists scroll, unsaved changes are not lost, and a category
  changed elsewhere is not overwritten.

## 1.9.3
- **IFS banner for the administrator** at the top of the dashboard (desktop and web): products without an IFS code
  and codes waiting for approval. IFS warnings on operations and IFS tasks are shown only to the administrator.

## 1.9.2
- **IFS code visible to everyone, approved by the administrator:** shown in lists, product pages and operation
  screens, and searchable. A product without an approved code gets a warning on operations but can still be used.
- Codes from Excel always wait for approval. Several codes can be approved or rejected at once.

## 1.9.1
- **Bulk load: only real stock uses up the one load** (schema 32). A workbook without quantities saves the shelves
  and data only and says so; the load stays open. Each load can be taken back.

## 1.9.0
- **Bulk load (once, after installation):** one Excel workbook with shelves, products and pictures, the products'
  shelves, opening stock, min / target, expiry dates and machines (schema 31).
- Every problem is listed with sheet and row; with one error nothing is loaded. Password, rehearsal on a copy and a
  verified full backup come first; afterwards file = balance = ledger is checked row by row.
- An empty quantity means "not known", never 0. The same workbook can be downloaded at any time with the current
  data.
- Goods receipt: the package count was removed (one record = total quantity = one lot).
- Safer restore: administrator password; no freezing when another program holds the database.

## 1.8.6
- Product label: the card layout is back (stock code, QR code, name, brand and model, quantity, barcode).
- Self-test no longer stops when its output goes to a program that cannot show Turkish letters.

## 1.8.5
- Easier product form: only name and category are required; the stock code is given by the system.
- Optional IFS code, separate from the stock code, approved by the administrator.
- Excel: download stored products, correct and import them again; pictures in the cells or in a *Resimler* folder.
- Third product photo; locations can be renamed, assigned and taken out of use; QR labels with chosen content
  (schema 30).

## 1.8.4
- Own code under the **MIT License**; third-party components keep their licences (PyQt6: GPL v3). Licence and
  personal-data texts on the About page.

## 1.8.3
- **Products and machines from Excel** (desktop and web), checked before saving, all rows saved together or none.
- *Give to area* replaces *Give to machine*. Turkish buttons in standard dialogs.
- Web: no lost work on live updates, phone layout fixes, statistics page, correct network address for phones.

## 1.8.2
- User guide (TR / EN) updated with current screens.

## 1.8.1
- Web sturdier on phones: no needless redraws, camera scanning on every phone, phone layout fixes.

## 1.8.0
- **Equipment** menu (information only): who has what, where; calibration dates with warnings; photos; history.
  Small equipment label.
- Currency of costs setting (₺ / $ / €; amounts are not converted).
- Simpler sidebar; faster Stock status and Stock rules pages (schema 27).

## Earlier versions

| Version | Highlights |
|---|---|
| 1.7.0 | Plain operation names, scan first, *Today's work* for operators, pages per user, one session per user, lists and definitions on one page, flexible machine nameplates, planned replacements, expiry notifications. |
| 1.6.0 | Built-in HTTPS web UI (phone, tablet, PC) with the same services and rules as the desktop, shared lists instead of typing, cost for administrators and engineers (desktop only), new PDF / print reports, products with / without expiry. |
| 1.5.x | Roles, blind counts, reservations, shelf life, guides, English file layout, signed updates and activation, four-step warehouse flow, product info page, usage reports. |
| 1.4.x | Themes and accent colour, settings in sections, global search, notification panel, keyboard shortcuts. |
| 1.3.x | Runs in the background; database guards, hourly consistency check, concurrency and failure tests. |
| 1.2.x | Machines, equivalents, photos, orders, field terminal, reports, backup copy, email summary, installer. |
| 1.1.x | Receiving and putaway, assigned locations, operations by lot code, address transfer, stock adjustment, audit. |
