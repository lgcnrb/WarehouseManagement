# Release notes

**Version 2.5.0**

## 2.5.0

- Edit label templates in separate paper, code, appearance, and print tabs. Preview individual labels and A4 sheets while editing.
- Print the company name on its own line in previews, PDF, and ZPL. Set QR content and barcode dimensions per template.
- Scan, enter a quantity, and retry a mobile stock issue or count after a connection interruption.
- Switch list sections with a single mobile control. Read compact movement cards and expand their details as needed.
- Send private team notes and warnings, reply with context and filter unread messages.
- Review period movements on desktop and mobile, with separate totals by unit and separate stock corrections.
- Use approved IFS codes on product labels, in stock views and when searching or counting. Lot labels keep their lot barcodes.
- Scan a label to select the count line, then enter the observed quantity. Close the camera with the visible control or the browser Back button.
- Save a local copy of the weekly Excel report before sending it.

## 2.0.23

- Read Excel, CSV, PDF and photos in Goods arrived. Correct, add or remove draft rows and review unmatched or conflicting product codes before receiving stock.
- Use Gemini in the browser without an API key and paste its reply back into the receipt. The preview and original document fingerprint are preserved.
- Receive selected rows as one operation. Duplicate document checks and safe web retries protect against repeated stock movements.
- Keep action buttons and notification menus usable when resizing the Windows or web interface. On phones, switch between document rows and the preview, and see both warehouses in the part cards.
- Verify PDF and photo reading in the Windows package self-test.

## 2.0.22

- Preview delivery notes, packing lists and invoices in Goods arrived. Read PDFs and recognize printed text in photos on supported Windows hosts.
- Review matching product codes and proposed quantities before filling the regular receipt form. Stock changes only when the receipt is saved.
- Use ChatGPT or Google AI Search for browser-based product research without an API key.

## 2.0.21

- Correct lot quantities on the web with an administrator account. See the difference and enter a reason before saving.
- Browse mobile stock cards while keeping each warehouse's quantity visible. Returning to a list restores its filters and position.
- Find eligible products by name or code in mobile warehouse operations. Dialogs adapt when the on-screen keyboard opens.

## 2.0.20

- Omit the source section when a Google AI Search response contains no links.
- Update the web connection-loss test for the new product research endpoints.

## 2.0.19

- Research products in Google AI Search using a prepared query. No API key is required.
- Request exact model matches, missing specifications, units, working conditions, materials and links to manufacturer documents.
- Paste the response, check the sources and approve each field before saving. Review several products through the research queue on desktop and web.

## 2.0.18

- Learn what a material or specification means, where to verify it and how to choose a suitable value.
- Ask questions in a browser or use the optional Gemini connection. Review technical suggestions before saving them.

## 2.0.17

- Made the web UI installable as a mobile app (PWA) with touch-friendly controls, numeric keypads, live-badged mobile shortcuts (including Issue to Area), and administrator-verified password recovery.
- Added fast data-entry controls on desktop and web: quantity steppers and "All" fill buttons, quick expiry and date presets, recent-product chips, and live category search.
- Added summary cards, quick date-range presets, and one-click product info actions to Reservations and Movements.

## 2.0.16

- The Card fields button lines up with the column and photo controls. It keeps its full caption and wraps to the next row in narrow windows.

## 2.0.15

- Stock by part cards show IFS codes, including pending approval, and remember which fields you choose to display.
- Windows Light and Windows Dark have updated surfaces and clearer contrast on desktop and web. Each theme keeps its own accent selection.
- Dashboard charts are easier to read, and desktop cards stay clear during theme changes.

## 2.0.14

- Phones show role-based shortcuts for the dashboard, stock, parts and operations.
- The stock page includes the line-side warehouse filter and roomier cards. The web app has a home screen icon.

## 2.0.13

- Stock by part now offers automatic or manual column counts and adjustable photo sizes. Filter controls line up.
- Product forms, details and stock cards open model searches directly in the browser.

## 2.0.12

- Themes have visual previews and clear names. Windows Light and Windows Dark remember separate accent choices.
- The web server's primary link and QR code use the LAN IP.

## 2.0.11

- Standard dark mode uses neutral Windows-style grays on desktop and web. The saved accent returns in light mode.

## 2.0.10

- Refined the shared dark theme with more neutral graphite surfaces.
- On Windows 11 the native main-window title bar matches the app toolbar in light and dark themes.

## 2.0.9

- Refreshed the shared desktop and web styles. System theme follows the device's light or dark mode.
- Stock by part uses the same category, brand, photo status and per-store minimum quantity filters on desktop and web, with up to 40 cards per page.
- Mobile web tables support ascending and descending column sorting while displayed as cards.

## 2.0.8

- The web dashboard offers quick links to the warehouse actions available to each user.
- Stock by part adds name and stock-code search, warehouse filters, quantity sorting and pagination. Open product details directly from a card.
- The desktop and web About screens include a GitHub card with links to the project repository and developer profile.

## 2.0.7

- Improved headings, cards, navigation and keyboard focus in the desktop and web themes.
- Dashboard refreshes preserve the selected period and warehouse. The last loaded data stays visible with a warning when the server is unavailable.
- If a web write cannot be confirmed, the app asks the user to check the records before retrying.

## 2.0.6

- **Stock by part** now shows a grid of cards with part names, stock codes, product photos, and separate quantities for the main and line-side stores.

## 2.0.5

- Fixed a category chart error that prevented the web dashboard from loading with stock data.
- Added **Stock by part** to the desktop and web menus. Search by part name and see the main and line-side store quantities separately.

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

## 1.7.0

- Plain operation names, scan first, *Today's work* for operators, pages per user, one session per user, lists and definitions on one page, flexible machine nameplates, planned replacements, expiry notifications.

## 1.6.0

- Built-in HTTPS web UI (phone, tablet, PC) with the same services and rules as the desktop, shared lists instead of typing, cost for administrators and engineers (desktop only), new PDF / print reports, products with / without expiry.

## 1.5.x

- Roles, blind counts, reservations, shelf life, guides, English file layout, signed updates and activation, four-step warehouse flow, product info page, usage reports.

## 1.4.x

- Themes and accent colour, settings in sections, global search, notification panel, keyboard shortcuts.

## 1.3.x

- Runs in the background; database guards, hourly consistency check, concurrency and failure tests.

## 1.2.x

- Machines, equivalents, photos, orders, field terminal, reports, backup copy, email summary, installer.

## 1.1.x

- Receiving and putaway, assigned locations, operations by lot code, address transfer, stock adjustment, audit.

