# Warehouse Management — Illustrated User Guide

**Version 1.8** · Stock, location, usage and cycle-count tracking for a maintenance / spare-parts store

> The screenshots were taken with the sample factory dataset (automotive supplier: press, welding, paint shop,
> assembly, machining, plastic injection). Your screens show your own product, shelf and machine names.
>
> To use the app in English: **Settings → General → Language → English**, then restart the app.

---

## Contents

**For everyone**

0. [New in this version (1.8.6)](#new-in-this-version-186)
1. [Quick start](#1-quick-start)
   - [Where is what? (menu map)](#where-is-what-menu-map)
   - [Step by step: locations, categories, products, machines](#step-by-step-locations-categories-products-machines)
2. [Getting started](#2-getting-started)
3. [Key concepts](#3-key-concepts)
4. [Training: a package's journey, step by step](#4-training-a-packages-journey-step-by-step)
5. [Scanning barcodes and labels](#5-scanning-barcodes-and-labels)

**Warehouse operations**

6. [Dashboard](#6-dashboard)
7. [Goods arrived — goods receipt](#7-goods-arrived--goods-receipt)
8. [Put on shelf — putaway](#8-put-on-shelf--putaway)
9. [Labels](#9-labels)
10. [Moving stock: Send to line-side store and Address transfer](#10-moving-stock-send-to-line-side-store-and-address-transfer)
11. [Usage: issuing a part to a machine](#11-usage-issuing-a-part-to-a-machine)
12. [Reservations](#12-reservations)
13. [Counting](#13-counting)
14. [Field terminal](#14-field-terminal)
15. [Undoing a wrong operation](#15-undoing-a-wrong-operation)

**Records, definitions, system**

16. [Records: Stock, Movements, Reports, Audit](#16-records-stock-movements-reports-audit)
17. [Shortage list (purchasing)](#17-shortage-list-purchasing)
18. [Definitions: Products, Stock rules, Locations, Machines, Lists](#18-definitions-products-stock-rules-locations-machines-lists)
19. [Equipment](#19-equipment)
20. [System: Users and Settings](#20-system-users-and-settings)
21. [Initial setup (administrator)](#21-initial-setup-administrator)
22. [Manager checklist](#22-manager-checklist)

**Help**

23. [Common situations](#23-common-situations)
24. [Shortcuts](#24-shortcuts)
25. [Glossary](#25-glossary)

---

## New in this version (1.8.6)

- **The product label has the card layout again:** stock code, QR code, product name, brand and model, quantity and
  barcode (depends on the template). Location and equipment labels are unchanged. You still choose the content of each
  kind of label.

**New in 1.8.5**

- **Easier product form:** only the name and category are required; the system gives the stock code. *Fill in from a
  similar product…*, *Save and new* and *New property for the category…* save typing.
- **The IFS code is optional:** it is saved when the administrator approves it and is shown only to the administrator and
  on the order list. Codes that are not approved, and missing codes of products to order, are critical warnings.
- **Excel:** *Download the stored products* → correct → *Import products from Excel*. Before saving you see all problems
  and the old and new value of every change. Pictures in the cells or in the *Resimler* folder (desktop only) are added.
- **Locations:** change the code, assign products or delete the location. A used shelf keeps its history.
- **Labels:** choose what is printed with the QR code for each kind of label. A product can have **three photos**.

**New in 1.8.4**

- **Licence and agreements:** *Settings → About* opens the *Licence and Usage Information* and the *Personal Data (KVKK)*
  text (desktop and web). They are the same texts as in setup.
- **MIT License:** the application's own code is now released under the MIT License.

**Came with 1.8.3**

- **Product info:** click a photo to enlarge it; the machines that use the product are shown with their line and
  station (desktop and web).
- **Your work is kept on the web:** when a page updates, the selected row and unsaved changes stay. On a phone, tap a
  row to open its details and use *Back to the list* to return.
- **Statistics (administrator):** *Settings → Statistics* shows web requests, problems and response times.
- **Phone address:** the QR code opens the address of the connected network card; virtual network and VPN addresses
  are listed separately.
- **Products and machines from Excel:** in *Settings → Data and backup* create the empty template, fill it in and import
  it. The file is checked first: you see how many records are new or updated and which rows have errors. After you
  confirm, a backup is made and the records are saved. A product import does not change stock; empty cells erase
  nothing (desktop and web).
- **Give to area:** the new name of the *Give to machine* step. A part is first given to an area; the machine is chosen
  in the *Used* step.
- **About on the web:** the same information as the desktop; one button copies the system information.

**Came with 1.8.2**

- **Guide up to date:** every screenshot renewed; menu paths, roles, Settings sections and the dashboard tasks
  match the current screens.
- **Camera scanning on every phone:** on Android and on iPhone (Safari) the *Camera* button reads the label; the code
  appears in the scan box and is handled as if Enter was pressed. If access was not allowed or the camera is busy in
  another app, the screen says what to do ([section 14](#14-field-terminal)).
- **Web pages no longer refresh themselves:** a page is updated only when something was really saved; it waits while
  you type or a window is open, and keeps your place. Pulling a list down on a phone no longer reloads the page.
- **Phone layout:** the help icon beside the title, warnings stacked, step buttons wrap instead of being cut, cards no
  longer cover each other.
- **Settings:** the currency of costs (₺ / $ / €) can be chosen; small equipment labels can be printed
  ([section 19](#19-equipment)).

**Came with 1.8.0**

- **Equipment (new menu):** who has what, what is where; label code, dates, calibration and photos. Information only,
  it does not affect stock ([section 19](#19-equipment)).
- **A simpler menu:** Address transfer is a tab of *Operations*, Audit log of *Users*, Web server of *Settings*;
  Equipment is under *Records*, Definitions start with Products.
- **Lists page:** sections are grouped by where they are used; their names say what they are for.
- **Faster:** the Stock status and Stock rules pages open much faster (with thousands of products too).
- **Training:** [section 4](#4-training-a-packages-journey-step-by-step) walks a package's journey step by step.

**Came with 1.7.0**

- **Simpler operation names:** Goods receipt → **Goods arrived**, Putaway → **Put on shelf**, Transfer between
  warehouses → **Send to line-side store**, Consume → **Used**, Return from area →
  **Bring back unused**. The rules did not change.
- **Scan first:** scan a label on the Operations screen; the step that fits where the lot is opens by itself
  ([section 5](#5-scanning-barcodes-and-labels)).
- **Today's work:** an operator's start screen shows only their own tasks; the warning banners appear only on the
  dashboard and only to whoever acts on them.
- **Open pages:** the administrator chooses which pages each user has in the menu
  ([section 20](#20-system-users-and-settings)).
- **One session:** a user is signed in from one place at a time (desktop or web); administrators are not limited.
- **Lists and definitions:** categories, brands, suppliers, consumable types, technical values and the machine
  nameplate in one page ([section 18](#18-definitions-products-stock-rules-locations-machines-lists)).
- **Machines:** nameplate data and photo, planned replacement interval per part with notifications.
- **Products:** consumable type, a reason when deactivating, shelf search for assigned locations.
- **Send to line-side store:** suggestions under the form; the shelf is always the assigned or a suggested free one.
- **Web:** after installing the certificate once per device the "connection isn't private" warning is gone
  ([section 14](#14-field-terminal)).

---

## 1. Quick start

If you only have a few minutes, read this section. The four steps at the top of the Operations screen follow a part's path through the store from left to right: **Goods arrived → Put on shelf → Send to line-side store → Machine**. Scan a label and the right step opens by itself.

| Step | When | Where | Result |
|---|---|---|---|
| **1 · Goods arrived** | Product arrives from the supplier | Operations → 1 · Goods arrived | Each receipt record gets a **lot code**; you print its label and stick it on. The product waits in the receiving area. |
| **2 · Put on shelf** | Placing the package on a shelf | Operations → 2 · Put on shelf | Scan the label, choose the shelf; the whole lot goes onto the shelf. |
| **3 · Send to line-side store** | Preparing parts that the line / machines will need | Operations → 3 · Send to line-side store | The part moves from the main warehouse to the line-side store. It can be brought back if needed. |
| **4 · Machine** | A part is handed to a machine | Operations → 4 · Machine or Field terminal | *Give to area* (only from the line-side store) → when used, *Used* (machine is chosen) → leftovers via *Bring back unused*. |

Counting is separate: when a manager opens a shelf for counting, enter what you see with **Counting → Count**; an engineer approves any difference.

**Five golden rules**

1. **A label on every lot.** Stick the label printed at goods receipt on the product right away; every later
   operation is done by scanning it.
2. **Put away first, then use.** A part waiting in the receiving area (not yet shelved) cannot be issued.
3. **Every product has its own shelf.** A product only goes on its assigned shelf; the app does not allow another.
4. **No deleting — undo instead.** Fix a wrong entry with *Undo*; the record is not deleted, a counter-entry is
   written.
5. **Count what you see.** The system quantity is not shown to you; enter what is actually on the shelf.

> **Stock accuracy comes first.** The app stops a wrong entry before it is saved: negative stock, placing on an
> unassigned shelf, putting the same lot in two places, duplicate receipts and so on show an explanatory message
> and nothing is saved. Read the message; it usually says what to do.

---

### Where is what? (menu map)

| What you want to do | Menu → place |
|---|---|
| Create shelf locations (main / line-side store) | **Definitions → Locations** → *Generate locations in bulk* or *Add single location* |
| Create a category | **Definitions → Products** → **Categories** |
| Register a product | **Definitions → Products** → **New product** (or **New product** on the *Goods arrived* screen) |
| Change a product's shelf | **Definitions → Products** → double-click the product → **Edit** → *Assigned locations* |
| See where a product is and how much | **Definitions → Products** → double-click the product (**Product info**) |
| Add a machine / line | **Definitions → Machines** → **New machine** |
| Min / max (critical stock) | **Definitions → Stock rules** |
| Receive goods | **Warehouse operations → Operations → 1 · Goods arrived** |
| Put a package on a shelf | **Operations → 2 · Put on shelf** |
| Issue a part to a machine | **Operations → 4 · Machine** (Give to area / Used / Bring back unused) |
| Move main → line-side store | **Operations → 3 · Send to line-side store** |
| Print labels | **Warehouse operations → Labels** |
| Counting | **Warehouse operations → Counting** |
| Empty / reorganise a shelf at once | **Operations → Address transfer** |
| Equipment: who has it, where, calibration | **Records → Equipment** |
| Lists (brand, supplier, technical value, person…) | **Definitions → Lists** |
| Stock, movements, reports | **Records** section |
| Who did what (audit log) | **System → Users → Audit log** (engineers: *Records → Audit log*) |
| Phone / tablet access | **System → Settings → Web server** |
| Users, backup, language, theme | **System → Users / Settings** |

### Step by step: locations, categories, products, machines

On a new installation follow this order (engineer or administrator account).

**1 · Create the shelf locations** — *Definitions → Locations*

![Locations](guide/en/18_locations.png)

1. In the **Generate locations in bulk** card on the right choose the **Warehouse**: *Main warehouse* or
   *Line-side store*.
2. Enter **Rack letters** (e.g. `A,B,C`), **Number of bays** and **Number of levels**. The locations to be created are
   shown below (e.g. *18 locations: A1-1 … C3-2*).
3. Press **Generate locations**. A shelf code is *rack letter + bay - level*: `A3-2` = rack A, bay 3, level 2.
4. To add a single shelf later use **Add single location**: choose the warehouse, type the shelf code (e.g. `E1-1`),
   **Add**.
5. Print the shelf labels on the **Labels** page and stick them on the shelves.

> Receiving, equipment area, in transit and quarantine are system locations; they exist automatically.

**2 · Create a category** — *Definitions → Products → Categories*

1. Press **New category**, type the **Name** (e.g. *Vacuum*, *Pneumatics*, *Sensor*).
2. **Stock code prefix** is optional (e.g. `VKM`); if empty it is derived from the name. Product stock codes start
   with it (`VKM-0001`).
3. **Technical fields:** one field per line, `Label | type | unit`. Example: `Power | number | kW`,
   `Voltage | number | V`, `Connection | text |`. These fields are filled in on the product card.
4. **Save**.

**3 · Register a product** — *Definitions → Products → New product*

![Products](guide/en/19_products.png)

1. Enter the **Product name** (e.g. *5/2 solenoid valve*) and choose the **Category**. If you know them, add the
   **Brand** and **Model** (e.g. `VALVE-SAMPLE-01`).
2. Choose the **Unit** and fill in the category's technical properties. Open **Other data** for the shelf.
3. **Assigned locations:** the product's shelf (e.g. `ANA:A1-1`; also `KUCUK:K1-2` if it is kept in the line-side
   store). You can leave it empty and choose the shelf at the first **Goods arrived**.
4. Optional: **Barcodes** (supplier barcode on the box), **Shelf life**, **Alternatives**, **Photo**.
5. **Save**. The stock code is assigned automatically.

> For many products use **Import from Excel**.

**4 · Add a machine** — *Definitions → Machines → New machine*

![Machines](guide/en/21_machines.png)

1. **Machine name** (e.g. *Line 1 · Press 2*), **Line / department** (pick from the list or type a new one, e.g. *Line 1 — Assembly*), **Station** (e.g. *station 2*), optional **Manufacturer**, **Model**, **Serial no**, **Note**. Use the **All lines** filter on the Machines page to see one line's machines.
2. **Save**. Usage records pick the machine from this list.
3. **Parts that fit the machine** on the right: type the part and press **Add**. The list also learns by itself as
   parts are issued to the machine.

**5 · Receive the first stock** — *Operations → 1 · Goods arrived*, then *Put on shelf* ([section 7](#7-goods-arrived--goods-receipt)).

---

## 2. Getting started

### Installation and first launch

1. Run `WarehouseManagement-Setup-<version>.exe`. Administrator rights are not required. On the **Kurulum
   bilgileri** (setup details) page of the wizard enter the **company name** (shown in the window title and the
   sidebar; it can be changed later in Settings → Company) and the **database name** (`warehouse` if left empty).
2. **Device activation:** the app only runs on activated computers. The window shown at first launch displays this
   computer's **device code** (e.g. `7KQ4M-2XHTA`). Send it to your vendor, copy the **activation code** you receive
   (a long text starting with `WMS3-…`; it contains the registered name), paste it into the same window with **Paste** and press **Activate**. Each
   computer needs its own code; a code does not work on another computer.
3. An **administrator account** is created on first launch. Use it to add the other users (see [Users](#users)).
   For a new installation, follow [Initial setup](#21-initial-setup-administrator).
4. **Updating:** install the new version's setup file over the existing installation. Your data is kept, and an
   automatic backup is taken before the update. If a network update folder is set, the app announces new versions
   itself.
5. **Uninstalling:** Windows Settings → Apps → *Depo Yönetimi* → Uninstall (or the *uninstall* shortcut in the Start
   menu). In the window that opens choose what happens to your data and licence: **keep** (only the program is
   removed; after a reinstall you continue where you left off), **back up, then delete** (data and licence go into
   a single zip file and are deleted once the backup has been verified) or **delete** (permanent, cannot be undone).

> **If Windows says "app blocked":** Windows may briefly scan a newly installed program on its first launch.
> Wait a few seconds and open it again.
>
> **Opening this guide:** the **⋯** button on the user card at the bottom left → **User guide**. **Save as HTML…** at
> the bottom of the window produces a single-file copy with the pictures, ready to email or print.

### Roles — who can do what?

| Permission | Admin | Engineer | Operator | Viewer |
|---|:-:|:-:|:-:|:-:|
| Goods arrived, put on shelf, send to line-side store, give to area, used, bring back | ✔ | ✔ | ✔ | |
| Count entry (**blind count** for operators) | ✔ | ✔ | ✔ | |
| Print labels | ✔ | ✔ | ✔ | |
| Undo own operations from today | ✔ | ✔ | ✔ | |
| Undo anyone's operations | ✔ | ✔ | | |
| Open count and stock adjustment | ✔ | ✔ | | |
| Open shelves for counting, approve count differences | ✔ | ✔ | | |
| Reservations | ✔ | ✔ | | |
| Products, categories, locations, machines, barcodes | ✔ | ✔ | | |
| Stock rules (min / max) | ✔ | ✔ | | |
| Audit log | ✔ | ✔ | | |
| Add / edit equipment | ✔ | ✔ | | |
| Cost (unit price, stock value — desktop only) | ✔ | ✔ | | |
| Users, settings, backup | ✔ | | | |
| View stock, products, movements, reports and equipment | ✔ | ✔ | ✔ | ✔ |

Menus and buttons you have no permission for are hidden or greyed out. The administrator can also choose which pages are in each user's menu ([section 20](#20-system-users-and-settings)).

### Screen layout

![Dashboard and screen layout](guide/en/01_dashboard.png)

- **Left menu** is ordered by workflow: *General → Warehouse operations → Records → Definitions → System*. Number
  badges on the menu show pending work (e.g. packages waiting for putaway). **Collapse menu** at the bottom (Ctrl+B)
  leaves only the icons. Some pages are a tab of a related page: **Address transfer** → *Operations*, **Audit log** →
  *Users*, **Web server** → *Settings* (a user who cannot open that page keeps it in the menu; e.g. engineers find the
  Audit log under *Records*).
- **Search box (Ctrl+K):** type a menu, operation, report, product, location or equipment code to jump straight there.
- **Alert bar (on top of the dashboard):** items running low in the line-side store (**Transfer**) and items at
  critical level in the main warehouse (**Shortage list**); only shown to whoever acts on them. Click to open the
  related screen.
- **Bell icon:** notifications (backup, stock alert, count awaiting approval…).
- **Sun / moon icon:** light / dark theme.
- **ⓘ button (top right of each page):** short help for that page.
- **User card (bottom left):** settings, theme, keyboard shortcuts, **User guide**, change password, sign out.

---

## 3. Key concepts

| Concept | Description |
|---|---|
| **Main warehouse (ANA)** | The main stock. Shelf addresses look like `ANA:A1-1`: *rack letter + bay – level*. |
| **Line-side store (KUCUK)** | Line / workshop store. Frequently used parts are also kept here and replenished from the main warehouse. |
| **Receiving area (GIRIS)** | Where incoming goods wait before being shelved (`ANA:GIRIS`). Stock here is not yet put away and cannot be used. |
| **Equipment area (ALAN)** | Parts handed to a machine / line but not yet counted as "used". A part here is either consumed or returned to the store. |
| **Lot code** | The unique code the system gives every goods receipt record: 14 digits without dashes, date-time + that day's sequence number (e.g. `26111012320001` = 10 Nov 2026 12:32, 1st record of the day). The barcode on the label carries it; **operations are driven by the lot code**. Issues default to **oldest lot first**. |
| **Sub-lot** | When only part of a lot goes elsewhere, that part gets a new code with its number appended (e.g. `…000101`, `…000102`; after part 99 `00` and six digits) and a new label is printed. |
| **Assigned shelf** | Each product can only be placed on its assigned shelf. A new product gets its shelf at Goods arrived; after that the product cannot go to another shelf. The same lot cannot be in two locations. |
| **Movement ledger** | Every operation is written as a permanent record. A wrong operation is not deleted, it is **reversed** (counter-entry). Stock is always calculated from this ledger. |
| **Min / max (target)** | Stock rule. When the available quantity drops to *min* the product becomes **critical**; below *min × multiplier* it raises a **warning**. *Max* is the target for the suggested order quantity. |
| **Reservation** | Setting a part aside for a planned job. The stock does not move. |

---

## 4. Training: a package's journey, step by step

This section is written for someone new. We follow a bearing package from the moment it arrives until it is used on
a machine. Each step says **when** to do it, **what you do**, **what you see** and **what changes in stock**. Do it
once from start to finish; every other job works the same way.

![A package's journey](guide/en/00_flow.png)

> **Golden rule:** scan the label first at every step. The app knows where the package is; it opens the right step
> and fills in the form. You only check the quantity and press **Save**.

**Example:** the maintenance team needs **6205 bearings**; **60 pieces** arrived from the supplier.

### 1 · Goods arrived — receive the package

**When:** goods arrive from the supplier and you have the delivery note.

1. Open **Operations → 1 · Goods arrived**.
2. Pick the product or scan the barcode on the box. If the product is not in the list, define it with **New product**.
3. Enter the total received as **quantity**: `60`. If the box has an expiry date, enter it.
4. Press **Save**; the lot label goes to the printer.
5. Stick the label on the product.

- **On screen:** 1 lot code is created (e.g. `…0001`); the *Operations* badge shows **1**.
- **In stock:** 60 pcs show in **receiving** (`ANA:GIRIS`). They are not on a shelf yet and cannot be used.

![Goods arrived](guide/en/04_goods_receipt.png)

> **Caution:** count and enter the total quantity received. If you saved a mistake,
> correct it with **Undo** on the *Movements* screen ([section 15](#15-undoing-a-wrong-operation)).

### 2 · Put on shelf — place the package on its shelf

**When:** packages are waiting in receiving (a number on the Operations badge).

1. Take the package to the shelf and **scan its label**; *2 · Put on shelf* opens by itself.
2. The product, quantity (`20`) and the product's **assigned shelf** (e.g. `ANA:B2-3`) fill in; check them.
3. Press **Save**.

- **In stock:** the package moves from receiving to the shelf; it is now **usable stock**.

![Put on shelf](guide/en/05_putaway.png)

> **Tip:** a package always goes on the shelf whole; the quantity is not changed. If the product has no assigned
> shelf, open it under *Definitions → Products* and tick its shelf in *Assigned locations* first.

### 3 · Send to line-side store — fill the stock near the line

**When:** the line-side store is below its target. The dashboard's *Transfer suggestions* and the yellow banner tell
you.

1. Open **Operations → 3 · Send to line-side store** (or press **pull** on a suggestion).
2. Scan the label of the package in the main store and enter the quantity to send (e.g. `5`).
3. The target shelf is picked by itself: the product's line-side shelf or a suggested free one. **Save**.

- **In stock:** 15 pcs in the main store, 5 pcs in the line-side store.

> **Tip:** to empty a whole shelf, the **Operations → Address transfer** tab moves several items at once.

### 4 · Give to area — hand the part to the technician

**When:** a technician asks for a part for a machine.

1. Open **Operations → 4 · Machine → Give to area**.
2. Scan the label of the package in the line-side store, check **which area** it goes to and enter the quantity (`2`).
   No machine is asked here; it is chosen in the *Used* step.
3. **Save**.

- **In stock:** 3 pcs remain in the line-side store; 2 pcs show **in the area**. They are not used yet and not
  deducted.

![Give to area](guide/en/07_issue_area.png)

### 5 · Used — take what was used out of stock

**When:** the job is done and the part is fitted.

1. Open **Operations → 4 · Machine → Used** (scanning the part's label at the machine opens it too).
2. Pick the machine and **what for** (e.g. *Breakdown*, *Periodic maintenance*), enter the quantity (`1`).
3. **Save**.

- **In stock:** 1 pc is deducted; it is written to the machine's usage history and the reports.

![Used](guide/en/06_issue.png)

### 6 · Bring back unused — return what is left

**When:** part of what was given to a machine was not used.

1. Open **Operations → 4 · Machine → Bring back unused**, enter the quantity (`1`), **Save**.
2. The part goes back to the line-side store's **receiving**. Scan its label and place it with **Put on shelf**.

> **Caution:** do not leave unused parts at the machine. The dashboard shows *products at a machine, not closed* and
> counts will not match.

### 7 · Counting — check at month end

1. The engineer opens the shelf (e.g. `ANA:B2-3`) for counting with **Counting → Open count**.
2. The operator scans the shelf label on the **Counting** screen and enters what they see. This is a blind count: the
   system quantity is not shown.
3. With no difference the count closes by itself. With a difference the engineer approves or asks for a recount
   ([section 13](#13-counting)).

### Check yourself

| Question | Answer |
|---|---|
| Can a package in receiving be used? | No. It has to be **put on a shelf** first. |
| Is a part given to a machine out of stock? | No. It is deducted when **Used** is saved. |
| I saved a wrong quantity. What do I do? | On the *Movements* screen select the row, press **Undo** and pick the reason. |
| A label cannot be read. What do I do? | Reprint it from *Labels → Recent prints*, or type the lot code and press Enter. |
| I do not know which step I am at. | Scan the label; the app opens the right step. |

---

## 5. Scanning barcodes and labels

The app works with USB / wireless barcode scanners. A scanner acts like a keyboard; no setup is needed.

> **Scan first:** on the Operations screen it does not matter which step is open. Scan the lot label: in receiving
> **Put on shelf** opens, on a main-store shelf **Send to line-side store**, on a line-side shelf **Give to
> machine**, at a machine **Used** — and the form fills in. The open step stays when it fits the lot.

- **What to scan?** The **barcode** at the bottom of the lot label (lot code), the barcode on a shelf label
  (location) or the supplier's box barcode. Scanning a lot code **fills in product, shelf and quantity.**
- **Where to scan?** Into the scan box on screen (the field with the QR / barcode icon) or the relevant selection
  box. The scanner sends Enter at the end; the value is processed immediately.
- **Unknown supplier barcode:** the app offers to link it to the selected product. Once linked, the product comes up
  by itself next time.
- **No scanner?** Type the lot code and press Enter, or pick from the list. Old dashed codes
  (e.g. `260710-1026-01`) are still valid.
- **Label won't scan:** reprint the same label from *Labels → Recent prints*.

---

## 6. Dashboard

The screenshot above shows the dashboard. Start your day here.

> **For operators** the start screen is **Today's work**: only the tasks they can do (e.g. *6 products to put on a
> shelf*), transfer suggestions and recent movements. Tiles and charts are for engineers / administrators. The
> **warning banners** (line-side store low, main store critical) appear only here and only to whoever acts on them.

- **Top buttons:** one click to the most common operations: *Goods arrived, Put on shelf, Address transfer, Give to area, Counting*.
- **Indicator cards:** item count, total quantity, critical stock, line-side store alerts, parts in the area,
  today's operations, usage in the last 30 days.
- **To do:** pending work. Clicking a card opens the related screen for that task. For example:
  - *8 products awaiting putaway* → Put on shelf
  - *2 counts awaiting approval* → Counting → Approval
  - *4 lots near / past expiry* → Expiry report
  - *15 part replacements overdue* → Replacement frequency report
  - *5 shelves waiting to be counted* → Counting → Count
  - *3 equipment calibrations due / overdue* → Equipment → Calibration
- **Top row cards (actions):** critical stock alerts, transfer suggestions (**pull qty** starts a transfer to the
  line-side store), recent movements.
- **Bottom row cards (analysis):** in / out trend, category breakdown, most used parts, shelf occupancy map,
  dead stock.

> **Tip:** an empty *To do* list means the store is up to date. Make sure no package is left waiting for putaway at
> the end of the day.

---

## 7. Goods arrived — goods receipt

![Goods receipt](guide/en/04_goods_receipt.png)

**Operations → 1 · Goods arrived.** Used when product arrives from a supplier. **Every record is one
lot:** on saving, it gets its lot code and its label is printed.

1. **Choose the product:** type the stock code, manufacturer code or name, or scan the supplier barcode.
2. **Quantity:** enter the total quantity received. One record gets one lot code and one label.
3. **Shelf (assigned location):** if the product has a shelf it is shown here (fixed). **If it has none**, the app
   suggests a free shelf (next to products of the same category); you can pick another one or type a new shelf
   (e.g. `ANA:E1-1`). **A product without a shelf is not received until a shelf is chosen.** Goods arrived does not
   shelve the package, it only defines the shelf; Putaway then places the package there (no other shelf allowed).
4. **Expiry date:** if the box has one, enter it; otherwise leave it empty. The date is stored on the lot and shown in
   the expiry report.
5. **Save.** The product enters the main warehouse **receiving area**. Print the label from the **Label** panel on
   the right and stick it on the product. With *Print automatically when a new lot is created* ticked, printing
   starts by itself.

> - If the product is not in the system, define it right away with **New product** (engineer / administrator).
> - If the same product was received with the same quantity in the last 30 minutes, the app warns (so one delivery
>   is not entered twice). If it really is a second delivery, press the button again.
> - If different products arrive together, receive each product separately; each gets its own label.

---

## 8. Put on shelf — putaway

![Put on shelf](guide/en/05_putaway.png)

**Operations → 2 · Put on shelf.** Used to shelve a package from the receiving area. **No putaway without a
lot code**, and packages are not split: the quantity is always the whole lot.

1. **Lot:** scan the package's lot label, or pick the package from the **Waiting for putaway** list on the right
   (each row is one package). Product and quantity fill in by themselves.
   - The *Defined shelf* column shows where the product may go.
   - The product's shelf is defined at **Goods arrived**; it is not chosen freely at putaway. Old stock without an
     assigned shelf can only be put away by an engineer / admin (or define it first in *Products → product card →
     Assigned locations*).
2. **Which shelf:** choose from the list or scan the shelf label. Only shelves valid for this product are listed; if
   the product has a single defined shelf it is selected automatically.
3. **Save.** The whole package leaves receiving and goes onto the shelf under the same lot code.

> - **Rows without a lot** (red *"no lot — assign a code first"*) are stock received the old way and cannot be put
>   away as they are. Click the row and press **Assign lot code** (it asks the quantity), print the
>   label, stick it on, then choose the shelf. With several such items, **Assign codes to all without a lot** does
>   them all at once (each item counts as one lot).
> - If you try a shelf other than the product's defined one, the app stops you and names the defined shelf.
>   An engineer can change it under *Products → product card → Defined addresses*.
> - A lot already on a shelf cannot be put away again; to change its place use
>   [Address transfer](#10-moving-stock-send-to-line-side-store-and-address-transfer).

---

## 9. Labels

![Labels](guide/en/08_labels.png)

1. In **1 · What to print?** choose the label type: *product label*, *lots in stock* or *location labels*.
   You can select several rows (Ctrl / Shift or **Select all**).
2. In **2 · Label and template** choose the template. **Design…** sets size, layout and QR size.
3. Tick what is printed **with the QR code**. The choice is separate for each kind of label and is kept with the
   template. **Extra text** is printed on all labels of that kind; **Default** restores the original content.
4. **Print** or **Save PDF.**
5. To reprint a torn / lost label, use **Recent prints**.

| Label | With the QR code (default) |
|---|---|
| **Product** | Card layout: stock code, product name, brand and model, quantity and the stock code barcode (depends on the template) |
| **Location** | Location |
| **Equipment** | Equipment code, name, next calibration and barcode |
| **Lot** | Stock code, product name, brand and model, lot, quantity, expiry and the lot code barcode |

Every label has the QR code, and every operation can be done by scanning it. Content of the product and lot QR:
`STOCK CODE & MANUFACTURER CODE & LOT & QTY`.

> **Note:** if you take *Lot* off the lot label, the lot code cannot be typed when the QR code cannot be read.

> **Tip:** print the shelf labels once during initial setup and stick them on the shelves. Scanning the shelf at
> putaway and counting is faster and safer than picking it from a list.

---

## 10. Moving stock: Send to line-side store and Address transfer

### Send to line-side store (single product)

**Operations → 3 · Send to line-side store.** The third step of the flow: sends the product from the main
warehouse to the line-side store. **Items are issued to an area only from the line-side store**, so a part going to a
machine passes through here first. The same screen brings a product back to the main warehouse or changes its shelf. The operation completes in one step. The **Transfer suggestions** card on
the dashboard opens this screen with the right quantity.

1. Scan the lot label or choose the product; the source location and lot fill in.
2. Choose the target location. Only shelves where the product may go are listed; the source is never offered.
3. Enter the quantity and save. If only part of a package moves, that part becomes a sub-lot; print its new label.

> **Suggestions and shelf:** products below the line-side target are listed under the form; **pull** fills the form
> (product, main-store shelf, quantity). The target shelf is picked automatically: the product's assigned line-side
> shelf, or a suggested **free** shelf (another product's shelf is never offered). The first transfer makes it the
> product's assigned location.

### Address transfer (several items on a shelf)

![Address transfer](guide/en/09_address_transfer.png)

The **Operations → Address transfer** tab. Used when emptying or reorganising a shelf.

1. **1 · Source location and items to move:** select or scan the source shelf. The lots on it are listed. Tick the
   ones to move and enter quantities.
2. **2 · Target location:** only shelves valid for the selected products are listed. The source shelf is never
   offered as a target.
3. **Move.**

---

## 11. Usage: issuing a part to a machine

![Issue to consumption](guide/en/06_issue.png)

**The path of a part:**

```
Main ──Send──► Line-side store ──Give to area──► Equipment area ──Used──► deducted from stock
                     │                                  └──Bring back──► line-side receiving → Put on shelf
                     └────────────Used (directly)─────────────────────────────► deducted
```

Items are issued to an area only from the **line-side store**. If the part is in the main warehouse, first send it
with **3 · Send to line-side store**. Parts can still be consumed directly from the main warehouse (e.g. a
part fitted and used up right away).

**Example:** the belt of press 2 is replaced. The technician takes 2 belts (**Give to area**,
2 pcs). One is fitted (**Used**, 1 pc, machine *Press 2*, purpose *Periodic maintenance*). The unused
one comes back (**Bring back unused**, 1 pc). The report shows 1 belt for press 2; nothing stays in the area.

The **Operations → 4 · Machine** step has three operations, in order:

| Operation | When | List on the right |
|---|---|---|
| **1 · Give to area** | Handing a part to a machine / line (not consumed yet); only from the line-side store | Products with line-side stock (the Main column is for information) |
| **2 · Used** | The part was used: the quantity is deducted from stock. Area items come first; consuming directly from a shelf also works | In the area |
| **3 · Bring back unused** | An unused part comes back (to the selected warehouse's receiving area) | In the area |

Partial quantities are allowed; the rest stays in the area. After each save the list and the drop-down quantities
update immediately.

> **Which one should I use?** If the part is fitted and used straight away, **Used** alone is enough. If the
> part goes out with the maintenance team and leftovers come back after the job, use **Give to area** first, then
> **Used** and **Bring back unused** when the job is done. That way parts in the area are always visible.

### Give to area

![Give to area](guide/en/07_issue_area.png)

Choose the product or scan the lot / product label. Check where from and which area, enter the quantity and save.
No machine, receiver or work order is asked; **the name of the user doing it is recorded as the receiver**.

### Used

1. Select the product or scan the lot / product label. The **Product info** card on the right shows stock, lots,
   assigned shelf, rules and the **machines it is used on**.
2. **From:** area stock comes first; if none is in the area, a shelf. **Lot:** oldest lot first by default.
3. **Consumed quantity.**
4. **Machine · what for:** the machine / line is *mandatory* and chosen from the drop-down (type to search); usage
   reports are built from it. *What for* is optional and chosen from a fixed list: Breakdown, Periodic maintenance,
   Planned replacement, Overhaul / improvement, Installation / assembly, Other.
5. **Save.** Your name is recorded as the receiver. The **Undo** button shown after saving cancels the operation
   immediately.

### Bring back unused

Choose the part in the area. Enter the return warehouse (where it came from is preselected) and the quantity, then
save. No machine / purpose is asked. The returned part goes to that warehouse's receiving area and is put away again
with its lot label.

**What is recorded with each use, and where does it show?**

| Recorded | Shown in |
|---|---|
| Part, quantity, lot, which shelf | *Movements*, *Usage history* report |
| Machine / line, purpose | *Usage by machine*, *Replacement frequency* reports; parts that fit the machine on the *Machines* page |
| Who took it, when | *Movements*, *User activity report* |
| Waiting in the area | *Stock status* (In area column), the **In area** card on the dashboard |

> - If the part is **reserved** for a job, the app warns you. To issue it anyway, press the button again.
> - Stock in the receiving area (not put away) cannot be issued; put it away first.
> - If a machine is missing from the list, an engineer adds it under *Definitions → Machines*.
> - A part waiting in the area for long is a forgotten job: check the area at the end of every shift and return
>   what is left.

---

## 12. Reservations

![Reservations](guide/en/10_reservations.png)

Used to set aside parts needed for planned maintenance. **A reservation does not move stock**; the part stays on
the shelf and is only marked "reserved". Reservations are opened by engineers and administrators.

1. **Which job:** work order number (mandatory), machine and required date.
2. **Which part:** product, quantity and note. The *available / reserved* quantity is shown below. You cannot
   reserve more than is available.
3. **Reserve.**

When the part is used with that work order, the reservation closes automatically. If the part was used another way
press **Used**; if the job was cancelled press **Release**.

---

## 13. Counting

Counting has three steps: **Open count → Count → Approval.** A shelf that has not been opened cannot be counted.

### 1 · Open count (engineer / administrator)

![Open count](guide/en/12_count_plan.png)

1. Shelves with stock are listed; never-counted and longest-uncounted shelves are on top.
2. Select the shelves to count (Ctrl / Shift for several). Optionally add a note (e.g. *month-end count*).
3. **Open selected shelves for counting.** They appear in the operator's **Count** list.

### 2 · Count (operator)

![Counting](guide/en/11_count.png)

1. Pick the shelf from **Shelves to count** on the left or scan the shelf label.
2. Enter what you see on the shelf. **The system quantity is hidden** (blind count). Scanning a product / lot label
   adds 1 box to that row.
3. Every row must be counted; a row showing **"— not counted"** cannot be submitted. If it is not there, enter **0**.
4. For a product found on the shelf but not listed, use **Add found product** (only products assigned to the shelf).
5. **Submit count.** Stock does not change. With no differences the count closes by itself.

> **For a good count:** make sure nothing is taken from or put on the shelf while counting. Count open packages one
> by one; do not rely on what is printed on the box.

### 3 · Approval (engineer / administrator)

![Approval](guide/en/13_count_approval.png)

- Pick the count on the left; system / counted / difference are shown on the right.
- **Approve and apply to stock** or **Recount** (stock unchanged, the shelf is reopened for counting).
- **Two-person rule:** the person who counted cannot approve their own count.
- If stock moved on that shelf after the count, that row is **not applied** and the shelf is reopened automatically.
  This way an old count cannot corrupt current stock.
- Open counts that are no longer needed can be cancelled in **Waiting to be counted** below.

---

## 14. Field terminal

![Field terminal](guide/en/14_terminal.png)

A simple screen for a handheld terminal or tablet at the machine / line: part usage only. Pick the mode from the three
tiles at the top; the step bar shows where you are. Buttons are large enough to tap with a finger.
**Full screen: F11.** (Receiving, putaway, moves and counting are on the desktop Operations / Counting pages.)

| Mode | Use |
|---|---|
| **Give to area** | Scan the lot / product label → quantity (− / +) → SAVE. The part moves from the line-side store to the area; it is not yet consumed. Your name is recorded as the receiver. |
| **Used** | Scan the used part's label (or tap it in the *In the area* list) → machine (and optionally what for) → quantity → SAVE. Taken from area stock first; if none is in the area, from the shelf. |
| **Return** | Scan the leftover part's label in the area → return warehouse (where it came from is preselected) → quantity → SAVE. The part goes back to that warehouse's receiving area. |

**Undo** in the notification after saving cancels the operation immediately.

### Web UI (phone / tablet / another PC)

The app serves a UI that opens in a **browser** on devices on the same network; nothing is installed on the device.
The screen is laid out for phones and also works in a PC browser; it follows the phone's light / dark theme.

**Setup (administrator, once):**

1. **Settings → Web server:** press **Start** (it stays on; the app starts it again every time). If the Windows
   firewall asks on first start, allow it for **Private networks**.
2. **Users → Edit:** tick **May sign in to the web UI** for the people who will use it. On the web everyone works with
   their own user name, password and **the same permissions**; removing the permission ends the session at once.
3. On the phone open the address shown in the settings or **scan the QR** (e.g. `https://192.168.1.44:8443`). On the
   first connection the browser says *the connection is not private*: it is this computer's own certificate — continue
   with **Advanced → Proceed** (the fingerprint is shown in the settings).

**The web UI is the same as the desktop:** the menu on the left has the same groups, page names and order (on a phone
it opens from ☰); only the pages the user is allowed to see are shown. **Settings** is on the web in a short form
(appearance, company name, thresholds, backup, **Web server**); every other page is on the web too:

| Menu | On the web |
|---|---|
| **General** | Dashboard (cards, in / out chart, critical products, transfer suggestion, recent movements); Stock status (search, warehouse filter, export to Excel). |
| **Warehouse operations** | Operations: *1 · Goods arrived* (quantity, expiry, shelf for a new product, labels PDF), *2 · Put on shelf* (waiting packages, lot code for unlotted stock), *3 · Send to line-side store*, *4 · Machine → Give to area, Used, Bring back unused*. The *Address transfer* tab. Labels (lots / products / locations, template, copies → PDF, recent prints). Reservations (new, used, cancel). Counting (count, open counts, approval, history). Field terminal. |
| **Records** | Movements (**Undo** with a reason, Excel). Reports (11 reports, download Excel). Equipment (list, details, photos). Audit log. |
| **Definitions** | Products (new / edit: category fields, assigned locations, min / target, barcodes, equivalents, shelf life, **photo upload**, deactivate; Categories; import from / export to Excel). Stock rules (edit, suggestion from usage). Locations (add, bulk create). Machines (new / edit, fitting parts). Lists. |
| **System** | Users (new, edit, web access, reset password, unlock, delete, recent activity, role permissions, audit log). Settings (appearance, thresholds, backup, **Web server**). |

Every page has its own address; the browser's back button and bookmarks work. Tables sort by clicking a header.
Permissions and rules are the same as on the desktop (the server checks every request again). No price / value is
shown or edited on the web; saving a product keeps its current price. The rules are the same as on the desktop:
items are issued to an area only from the line-side store, a product only moves to its assigned shelves, every
operation is written to the ledger under the user's name and **Undo** works.

**Scanning:** a handheld scanner (works like a keyboard) works in every browser. Scanning with the **camera** works on
Android and on iPhone (Safari): press **Camera** next to the scan box and bring the label into the frame; the code
appears in the box and is handled. The first time the browser asks for camera access — choose **Allow**. The camera
only opens on a secure connection: the certificate must be installed on the device once (see *Secure connection*
below).

**Server management and access log (administrator):** **Settings → Web server** (not a separate page in the menu).

- **Status cards:** on / off and uptime, open sessions, today's requests and operations, today's failed / refused
  sign-ins. **Start / Stop**, **Restart**, **Apply port**.
- **Connection:** the addresses to open on a phone, the QR, the certificate fingerprint and validity date.
- **Open sessions:** who is signed in on the web, role, IP address, device (e.g. *Android · Chrome*), sign-in and last
  activity time, number of requests. Select a suspicious session and **End session** (or **End all**); the device must
  sign in again. Ending a session is written to the audit log.
- **Access log:** sign-ins (including failed ones and those refused for lack of access), operations, counts, undos and
  errors; time, user, IP, device, result code (200 success, 400 rule / data error, 401–403 permission, 500 server
  error), duration and detail (e.g. *4 pcs GEN-0001: ANA:A1-1 → KUCUK:K1-1*). Filters: **Today / 7 / 30 / 90 days**,
  **All / Important / Sign-ins / Errors**, user and search; **Export to Excel**. Records are kept for 90 days.

> The web UI is on while the app runs on the computer where it is turned on. To keep it running with the window
> closed, **Run in background** must be on. It is for the factory network only; use a VPN for outside access.

#### Secure connection (certificate)

If the browser says *"Your connection isn't private"*, install the app's local certificate on the device **once**.
The *"Install the certificate on this device"* link on the sign-in screen (or `https://<address>/ca`) shows the steps:

- **iPhone / iPad:** in Safari *Download the profile* → Settings → *Profile Downloaded* → Install → Settings →
  General → About → **Certificate Trust Settings** → turn it on.
- **Android:** *Download the certificate* → Settings → Security → Encryption & credentials → Install a certificate →
  CA certificate.
- **The server computer:** **Trust this computer** in **Settings → Web server**.

The certificate is valid only for addresses on this network; after an IP change nothing has to be installed again.

---

## 15. Undoing a wrong operation

Nothing is ever deleted. A wrong operation is undone with a **counter-entry**; both the original and the undo stay
in the movement ledger.

**There are two ways:**

1. **Right away:** the **Undo** button in the notification shown at the bottom of the screen after saving.
2. **Later:** on the *Movements* page select the record and press **Cancel / undo selected operation**.

An immediate undo asks no reason; *"Undone right away (wrong entry)"* is recorded. When undoing from Movements, the
**reason for undo** is chosen from a list: *Wrong product, Wrong quantity, Wrong address / shelf, Wrong lot,
Duplicate entry, Not carried out (cancelled), Other.* Reasons are collected in *Reports → Undo reasons*.

| Undone operation | What happens |
|---|---|
| Goods arrived | The receipt is cancelled; the product leaves the receiving area. |
| Put on shelf | The package goes back from the shelf to the receiving area. |
| Send to line-side store / Address transfer | The part returns to the source location. |
| Give to area | The part returns from the area to where it came from. |
| Used / Bring back unused | The consumed or returned quantity shows again in the area (or on the shelf it came from). |
| Count adjustment | The quantity at the location returns to its previous value. |

> - **Operators** can only undo their own operations from today; **engineers / administrators** can undo any.
> - Stock that has moved since cannot be undone (e.g. the receipt of a package already put away). Undo the later
>   operation first, then the earlier one.

---

## 16. Records: Stock, Movements, Reports, Audit

### Stock status

![Stock status](guide/en/02_stock.png)

Current stock by location and lot. Filter by warehouse, search product / location / lot, **Export to Excel**.

### Movements

![Movements](guide/en/15_movements.png)

List of all operations. Filter by operation type, user and date. Wrong operations are undone here
(see [Undoing a wrong operation](#15-undoing-a-wrong-operation)).

### Reports

![Reports](guide/en/16_reports.png)

**How to use it:**

1. Choose the **report** in the list on the left.
2. At the top choose the **period** (This month, Last month, Last 30 / 90 days, This year or a start–end date); set
   the **warehouse** and **category** filter if needed. The usage reports also show **Line**, **Machine** and
   **Part** filters (choosing a line limits the machine list to it; **✕** clears the filters).
3. The table updates at once. Click a column header to sort.
4. **Export:** Excel, *Excel pack* (all reports for the same period in one file, one sheet each), CSV or PDF.
   **Print** sends it straight to the printer.

**Which report for which question?**

| Your question | Report |
|---|---|
| **Usage** | |
| How much of which part did we use this month, how many days will stock last? | Usage summary |
| Which machine used which part, how much and for what? | Usage by machine |
| Who / which machine received a given part, one by one? | Usage history |
| How often is a part replaced, when is the next one due? (**OVERDUE / DUE SOON**) | Replacement frequency |
| Which machine uses the most parts; breakdowns or maintenance? Any difference between lines? | Machine usage analysis |
| Is consumption rising? What is the weekly trend of one part / machine? | Usage trend |
| **Purchasing and stock** | |
| What should be ordered, how much? Is it already on order? | Shortage / order list |
| How long have packages been waiting on the shelves? | Ageing stock |
| Any lots expired or about to expire? (**EXPIRED / NEAR**) | Expiry |
| **Control** | |
| What difference was found on which shelf in a count, who approved it? | Count differences |
| Which operations were undone, and why? | Undo reasons |

> **Tip:** looking at *Replacement frequency* and the *Shortage / order list* once a month is the easiest
> way to have a part ready before it fails. The *Usage* reports are only meaningful if the **machine** is chosen
> correctly at consumption.

The weekly Excel report can also be emailed (*Settings → Notifications and background*).

### Audit log

![Audit log](guide/en/17_audit.png)

For administrators the **Users → Audit log** tab; engineers find it under *Records → Audit log*. Who did what and when: sign-in, user changes, count approval / rejection, applying rule suggestions, etc. This log
cannot be deleted or changed.

---

## 17. Shortage list (purchasing)

The app has no order tracking; purchasing follows your company's own process. **Reports → Shortage / order list**
shows what needs buying: items below min, suggested quantity and estimated run-out. The **Shortage list** button in
the alert bar opens the same report. Export it to Excel and pass it to purchasing. When goods arrive, use
**1 · Goods arrived** directly.

---

## 18. Definitions: Products, Stock rules, Locations, Machines, Lists

The most used page, *Products*, is at the top of the menu. During initial setup define the locations first, then the products, stock rules and machines ([section 21](#21-initial-setup-administrator)).

### Locations

![Locations](guide/en/18_locations.png)

- **Generate locations in bulk:** warehouse (*Main warehouse* / *Line-side store*), rack letters (e.g. `A,B,C`),
  number of bays and levels. Check the preview and press **Generate locations**.
- **Add single location:** choose the warehouse, type the shelf code (e.g. `E1-1`), **Add**.
- The **All / Main warehouse / Line-side store / Equipment area** buttons filter the list; the selected warehouse is
  also preselected in the forms.
- **Edit / delete…** (a double click on a shelf opens it too):
  - **Change code:** the stock, assigned products and history stay with the shelf. Print its label again.
  - **Products assigned to this shelf:** add or remove products. A product whose stock is on the shelf cannot be removed.
  - **Delete location:** the shelf must be empty, assigned to no product and without an open count. A shelf that was
    used before is not deleted but **taken out of use**: it leaves the lists and keeps its history. Adding the same
    code brings it back.
- Step by step: [Step by step](#step-by-step-locations-categories-products-machines).
- The list on the left shows each location's product variety and quantity.

### Products

![Products](guide/en/19_products.png)

- **Product info (double-click or button):** a separate info page for the product. At the top its name, technical
  data and photo; below, the quantities in the main warehouse, line-side store, equipment area and in total. The
  **Stock in store** tab lists every location and lot (with expiry) in flow order; **Rules and machines** shows the
  assigned shelves, min / target and the machines it is used on; **Recent movements** the latest operations. Use
  **Edit** to change it.
- **New product:** only the **product name** and **category** are required. Leave out the brand, model or properties
  you do not know. The system gives the **stock code** when you save (e.g. `RLM-0009`); everyone works with it and it
  never changes.
  - **Technical properties:** the category's properties appear by themselves. Add another one from the list, or use
    **New property for the category…** to add it to the whole category.
  - **Fill in from a similar product…** takes the category, brand, unit and properties from another product. **Save
    and new** opens the next product with the same brand, category and unit.
  - The **Other data** button opens the shelf, stock limits, photo, supplier, barcode and expiry fields.
- **IFS code (optional):** everyone sees it. A code entered by anyone but the administrator, or coming from an Excel
  file, waits for the **administrator's approval** in **Products → IFS approval**. On the order list the cell of a
  product without an IFS code is yellow. Only the **administrator** sees the number of missing and waiting codes
  at the top of the Dashboard and a **critical warning** on operations, which can still be saved. The administrator can approve several codes at once. Old labels with an IFS code can still be scanned.
- **Supplier barcode and shelf life:** a product can have several barcodes; a barcode belongs to one product only.
  Shelf life is entered in months; it raises expiry warnings for products like oil, grease and adhesive.
- **Assigned locations:** the shelves the product can be placed on. Update this when a product's shelf changes.
- **Equivalent parts and photo:** link parts that do the same job; the photo shows on the product info card.
- **Import from Excel / Export**, **Categories**.
  - **Correcting many products:** *Settings → Data and backup → Download the stored products* gives the products in the
    import template. Correct them in Excel and import the file again. Products are found by their **Stock code** (*Stok
    kodu*): leave that column as it is, and empty for a new product. The product code, brand and name can be changed. An
    empty cell never erases anything and stock does not change. The file has the IFS codes (approved and waiting).
  - **New product:** only the name and category are required. Without a product code, a product without a model that has
    the same name, category and brand is updated; if there is none, a new product is added.
  - **Check:** before saving you see all problems of a row, and the old and new value of every field that would change.
    On the desktop, **Save the list to Excel** gives you the list to correct the file by.
  - **Pictures:** pictures in (or over) the cells of the columns *Ürün görseli* (product), *Ürün etiketi* (product label)
    and *Tedarikçi etiket görseli* (supplier's label) become the product's three photos. A saved photo never changes;
    only empty places are filled. Pictures that cannot be used are reported with their row number.
  - **Resimler folder (desktop):** instead of adding pictures to Excel, put them in the **Resimler** folder beside the
    workbook, named after the product code: `CODE.jpg` (product), `CODE_etiket.jpg` (product label),
    `CODE_tedarikci.jpg` (supplier's label). Write `-` for `/ \ : * ? " < > |` in a code. For another name, write the
    file name in the picture column (e.g. `photo12.jpg`). Creating the empty template creates the folder too. A picture
    that fits more than one product is not taken; files without a product are listed.
  - **File size:** the file can be up
    to 800 MB (20 MB on the web).
  - **Note:** the application's backup does not include the photos; copy the **foto** folder in the data folder too.
- **Critical IFS warning:** a code that is not approved is left out of the order list. Codes waiting for approval, and
  products to order without an approved IFS code, are shown in red on the **Dashboard**. The administrator also gets
  waiting codes in the bell. On the request list a waiting cell is red and says so; the code itself is not written.
- **Deactivate:** a product with movements is not deleted, it is deactivated. The reason is picked from a list
  (*Supplier changed*, *Product changed*…); *Other* requires an explanation.
- **Consumable type:** mark parts that are used up all the time (belts, cable ties, chemicals…); the *Consumables
  only* filter on the Products page shows them.
- **Assigned locations:** tick the shelves; typing `a4` or `z12` in *Search shelves* filters the list.

### Stock rules

![Stock rules](guide/en/20_stock_rules.png)

**Min / max** values per product for the main warehouse and the line-side store. Edit the values in the table and
press **Save changes**.

**Suggest from usage…** calculates min / max from the last 6 months of usage, with lead time and safety stock.
Save the suggestions you tick with **Apply selected**.

### Machines

![Machines](guide/en/21_machines.png)

In usage records the machine is chosen only from this list, so the same machine is not spelled differently and
reports are not split. The parts that fit a machine are shown on the right. This list is added manually and is
also learned automatically as parts are issued to the machine. Each part's stock, usage, last replacement and
average replacement interval are also shown.

- **Nameplate data:** in the machine window the plate's data is entered row by row: the property is picked from a
  list (Voltage, Frequency, Max. power…), measurements are numbers. A **nameplate photo** can be added; click to enlarge.
- **Planned replacement interval:** select a part, *Replacement interval…*, enter every how many days it is replaced.
  The bell and the dashboard warn when it is close and when it is overdue.

### Lists and definitions

**Definitions → Lists.** Everything picked in the forms is defined here. The menu on the left has three groups; a
group's name says where its lists are used. Choose a section and what it is for is written at the top:

| Group | Section | What for |
|---|---|---|
| **Picked in the product form** | **Categories and technical properties** | Product types and their technical properties: row by row name, type (Text / Number) and unit, with a preview of the product form. |
| | **Brands, Suppliers, Consumable types** | The lists of the product form. Look-alike spellings are checked when adding. |
| | **Technical value options** | Selectable values of text properties (e.g. Material: NBR, Viton). |
| **Picked for machines and equipment** | **Machine nameplate properties** | Nameplate property names and value lists (e.g. Frequency: 50 Hz). |
| | **Equipment type, person and place** | Equipment types, people (users + added names) and places. |
| **Check and correct** | **Missing product data** | Missing / wrong product data; double-click a product to complete it in the form. |
| | **Merge similar spellings** | Merges different spellings of the same thing; the products using them are updated too. |

> **Tip:** to add a name select the section and press **Add new**; to correct a spelling select the row and press
> **Correct** — every record using that name shows the new spelling. **Deactivate** takes an unused name off the
> list; old records keep it.

---

## 19. Equipment

**Records → Equipment.** A register of the equipment used in the store and on the floor: measuring instruments, hand
tools, sets (hex key set, screwdriver set), utility knives, pallet trucks, handheld terminals… **Who has what and what
is where** at a glance. Information only; it **does not affect stock or movements**.

![Equipment](guide/en/24_equipment.png)

| View | Shows |
|---|---|
| **All** | All equipment; type filter and search (code, name, serial no, model). |
| **Who has what** | Equipment held by people; pick a person to see only theirs. |
| **What is where** | By place: main store, line-side store, maintenance workshop, tool trolley, line / machine. |
| **Calibration** | Equipment with calibration, sorted by the next date; overdue in red, within 30 days in amber. |

- **Each piece of equipment is its own record:** label code (assigned like `EKP-0001` when left empty), name, type,
  brand, model, serial no, quantity, status (In use / Faulty / In maintenance / Scrapped), date bought / handed over
  and up to 4 photos. Several identical items (e.g. 4 hex key sets) are one record with a quantity.
- **Who has it:** the app's users are in the list; a technician who does not use the app is added with **+**.
  **Where:** built-in places, lines and machines; a new place is added with **+**. Type, person and place are picked
  from lists, never typed freely (**Definitions → Lists → Equipment type, person and place**).
- **Calibration:** tick *Has calibration* and enter the date done, the next date (**+6 months / +1 year** buttons) and
  the certificate no. The **bell** warns 30 days before the next date and when it has passed; the dashboard shows the
  task *equipment calibration due / overdue*.
- **Label:** select the equipment and press **Print label**: a small label comes out (QR + barcode: the equipment
  code; the code, name and the next calibration date if any). On the label printer's label size when one is set up,
  otherwise small labels on A4 (3 × 8).
- **Finding:** scan the equipment's label into the search box; the record is selected. The global search at the top
  finds equipment codes and names too.
- **History:** changes of who / where / status / dates are listed on the right with who did them and when.
- **Permissions:** engineers and administrators add / edit; others only view. On the web (phone) the list, details and
  photos are shown; records are edited on the desktop. It is not in an operator's menu by default; the administrator
  can open it under *Open pages*.

---

## 20. System: Users and Settings

### Users

![Users](guide/en/22_users.png)

- **New user:** username, full name, role, temporary password. The user changes the password at first sign-in.
- For the selected user: **Edit**, **Reset password**, **Unlock** (after many failed sign-ins), **Deactivate**,
  **Delete**.
- The **Role permissions** tab shows the permissions from the [Roles](#roles--who-can-do-what) table.

> Everyone should work under their own user. With a shared account nobody can tell who did what, and operators can
> undo each other's operations.

- **Open pages:** in the user window tick which pages are in the user's menu. An unticked page is not shown and
  cannot be opened. Default: operators *Dashboard, Stock, Operations, Counting, Field terminal*; other roles every
  page they may open; administrators everything. *Back to the role default* resets the choice.
- **One session:** a user is signed in from one place at a time (desktop or web). Signing in elsewhere shows *"This
  user is open elsewhere"*; *Close the other session and sign in here* closes the other side within a minute.
  Signing in again on the same device does not ask. Administrators are not limited.

### Settings

![Settings](guide/en/23_settings.png)

| Section | Contents |
|---|---|
| **General** | My account (password), appearance: theme (light, dark, Office, VS), accent colour and **language** (Türkçe / English, applied after restart) |
| **Stock and audit** | **Currency** (costs: ₺ / $ / €; only for users with the cost permission; amounts are not converted — enter prices in the chosen currency); warning threshold multiplier; expiry warning (days); **session timeout** (signs out automatically when the computer is not used, default 30 min); **check stock consistency**, **audit for possible errors** |
| **Data and backup** | Import of **products** (stock does not change) and **machines** from Excel; **bulk load** (shelves, products, pictures and stock from one Excel file, only once); **empty templates** for products and machines; **daily automatic backup** (last 14 days), manual backup / restore; **backup copy** (network folder or USB — recommended) |
| **Notifications and background** | Running in the background when the window is closed, start with Windows; daily email summary and weekly Excel report |
| **Web server** | Phone / tablet access: start / stop, port, address and QR, certificate (*Trust this computer*), open sessions, access log ([section 14](#14-field-terminal)) |
| **Support** | Copy system info, create support pack, open operation log |
| **About** | Version; **Device lock:** this computer's status, **licensed to**, device code, *Enter activation code…*; **Update:** checks the network folder for a new version, the **Update** button takes a backup, checks the setup file's signature and starts setup (an unsigned or modified file is never run); **Licence and agreements** (MIT License, usage information and the KVKK text) |

> **Always set up a backup copy.** The pictures are copied too; the last 30 backups and one for each of the last 12
> months are kept. After a restore, copy the pictures from the copy's `foto` folder to `foto` in the data folder. Otherwise backups stay only on this computer; if the disk fails, data is lost.
> The app reminds you with a notification.
>
> **Data security:** every movement is recorded with a seal linked to the previous one. If the database is changed
> outside the app, *Check stock consistency* and the hourly background check report it.
>
> **Changing computers:** the new computer is activated again with its own device code. To move the data, take a
> backup on the old computer and use *Data and backup → Restore* on the new one.

---

## 21. Initial setup (administrator)

If you have just installed the app, follow this order; each step is a prerequisite for the next.

| # | Step | Where |
|---|---|---|
| 1 | Activate the computer, create the administrator account | First launch |
| 2 | Set the **backup copy** folder (network / USB) | Settings → Data and backup |
| 3 | Generate shelf locations, print and stick the shelf labels | Locations → Generate in bulk; Labels → location labels |
| 4 | Define categories and products (or import from Excel) | Products |
| 5 | Enter machines and lines | Machines |
| 6 | Enter min / max rules (once there is usage history, use *Suggest from usage*) | Stock rules |
| 7 | Add users; give each person their own role | Users |
| 8 | Count the existing stock and bring it in with the **bulk load** (the shelves, products, machines and min / target values of steps 3 to 6 can be in the same Excel file). Make no stock operation before it | Settings → Data and backup → Bulk load |
| 9 | Optionally set up the email summary and the update folder | Settings → Notifications, About |

### Bulk load (once, after installation)

**Settings → Data and backup → Bulk load.** Shelves, products, pictures, opening stock, min / target quantities and
machines come from one Excel file. Only an administrator can do it, and only while there is no stock movement. **Stock
is loaded only once.** A file without any quantity saves the shelves and the data only; the load **stays open**.

1. Press **Download the load workbook**. Products already stored are in it. The workbook's sheet and column names are
   Turkish; do not change them.
2. Fill it in:

| Sheet | Contents |
|---|---|
| **Veri Girişi** | One product per row: its data and, for the main and the line-side store, the shelf, quantity, minimum and target. A shelf you write is created. |
| **Ek stok** | Only if a product is on several shelves or has an **expiry date** (SKT). Enter its stock code, product code or full name. |
| **Adresler** | Optional: shelves that have no product yet. |
| **Makineler, Kategoriler** | Optional: machines and categories. |

3. Put pictures in the picture columns of the row, or in the **Resimler** folder beside the workbook.
4. Choose the file with **Load the Excel file…**. It is only checked at first; problems are shown with sheet and row.
   **With even one error nothing is loaded.** Save the list to Excel and correct the file by it.
5. Press **Load…** and enter your password. The app rehearses on a copy, takes a full backup in two places, loads, and
   compares every quantity in the file with the stock and the ledger. Any difference takes everything back.
6. Then print the labels in one go: **Labels → Lots in stock** and **Location labels**.

> - **An empty quantity is not 0:** it means "not known"; no stock is entered and the product is listed. Enter `0` if
>   there is none. After the stock load the rest can only be entered with *Goods arrived*: complete the quantities first.
> - A product with a quantity but no shelf goes to the **receiving area** (with a warning); put it on a shelf later.
> - **Lot codes:** different products get different codes. The same product on another shelf gets a sub-lot of the same
>   code (`…01`); with another expiry date it gets its own code. The same product, shelf and expiry date cannot be
>   entered twice; enter the total on one row.
> - Do not write the same shelf in two ways (`A-1-2` and `A1-2`); it is an error.
> - **Enter expiry dates before the load:** they cannot be added to a loaded lot later.
> - After the load, Excel never changes stock; only operations and counts do. You can download the same workbook with
>   the current data at any time (*With pictures* adds the pictures). Prices, users, equipment records, machine
>   pictures and past movements are not in it; use a backup for a full copy.

---

## 22. Manager checklist

**Every day**

- Dashboard → is *To do* empty? No package should be left waiting for putaway.
- Approve pending count differences or have them recounted.
- Check the notifications under the bell icon (backup, consistency).

**Every week**

- Send the *Shortage / order list* to purchasing.
- Open a few shelves for counting (the longest-uncounted are at the top of the list).
- Look at the *Undo reasons* report; if the same mistake repeats, talk to the team.

**Every month**

- *Expiry* and *lot age* reports: clear out expired and dead stock.
- Update min / max values with *Suggest from usage*.
- Check that the backup copy folder has a recent backup.

---

## 23. Common situations

| Situation | What to do |
|---|---|
| "… can only be placed at its assigned location" | Put the product on the shelf named in the message. If the shelf must change, an engineer changes the assigned location on the product card. |
| "Insufficient stock" | The selected location / lot does not have enough. Check the lots in the Product info card. Another computer may have saved at the same time; the screen refreshes with current stock. |
| Product not in the list | Lists only show what is valid for that operation. For example, Putaway lists only packages waiting in receiving, Move lists only shelved stock. |
| Part is in receiving, I can't issue it | Put it away first; stock in the receiving area cannot be used. |
| Label lost / won't scan | Reprint the same label from *Labels → Recent prints*. |
| I saved a wrong operation | Press **Undo** right after saving, or *Movements → Cancel selected operation*. See [Undoing a wrong operation](#15-undoing-a-wrong-operation). |
| "Cannot be undone" warning | The stock has moved since that operation. Undo the later operation first. |
| Count difference | Submit it; the difference goes to an engineer for approval, who approves or has the shelf recounted. |
| Count list is empty | The shelf has not been opened. An engineer / administrator opens it via *Counting → Open count*. |
| "Not applied" on count approval | Stock moved on the shelf after the count. Recount the shelf. |
| Duplicate delivery warning | If it really is a second delivery, press the button once more; otherwise cancel. |
| "Database busy" | Another computer is saving at that moment. Try again in a few seconds; nothing is half-saved. |
| Critical stock alert persists | Start purchasing from *Reports → Shortage / order list*. For a line-side store alert, press **Transfer**. |
| My account is locked | Too many wrong passwords. Wait a few minutes, or an administrator presses *Users → Unlock*. |
| An activation window appears at startup | This computer is not activated. Send the device code in the window to your vendor and enter the code you receive. |

If a problem persists, send the file created by **Settings → Support → Create support pack** to your support contact.

---

## 24. Shortcuts

| Key | Function |
|---|---|
| **Ctrl+K** | Global search (menu, operation, product, location, report) |
| **Ctrl+1 … Ctrl+9** | Go to menu pages (in menu order) |
| **Ctrl+B** | Collapse / expand the side menu |
| **F5** | Refresh the page and alerts |
| **F1** | Keyboard shortcuts window |
| **F11** | Full screen in the field terminal |
| **Enter** | Open the scanned / selected record, save the form |
| **↑ ↓ / Esc** | Move through search results / close search |
| **Ctrl+C** | Copy selected table rows (can be pasted into Excel) |
| **Right click (table)** | Copy row / table, export to Excel, fit columns |

---

## 25. Glossary

| Term | Meaning |
|---|---|
| **Area** | Where parts issued to a machine but not yet consumed are held. |
| **Blind count** | A count where the counter is not shown the system quantity. |
| **Counter-entry** | A record that cancels a wrong operation's effect without deleting it. |
| **Critical stock** | The available quantity has dropped to the min level. |
| **Assigned shelf** | The shelf (or shelves) a product may be placed on. |
| **Lot code** | The unique 14-digit code given to each goods receipt record. |
| **Put on shelf (putaway)** | Placing a package from the receiving area onto a shelf. |
| **Sub-lot** | The split-off part of a lot; its number is appended to the code (`…01`, `…02`; after 99 `…00000100`). |

---

*Screenshots can be regenerated with `tools/guide_screenshots.py --lang en`.*
