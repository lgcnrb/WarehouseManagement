# Build, installation and support requirements

## 1. User computer (for the built .exe)

| Requirement | Minimum | Recommended |
|---|---|---|
| Operating system | Windows 10 64-bit (1809+) | Windows 11 64-bit |
| CPU / memory | 2 cores, 4 GB RAM | 4 cores, 8 GB RAM |
| Disk | 200 MB application + data | SSD; 1 GB free for data and backups |
| Screen | 1366×768 (window at least 1100×700) | 1920×1080, 100–150 % scaling |
| Rights | Administrator rights **not required** (installation = copying a folder) | — |
| Python | **Not required** (embedded in the package) | — |
| Other software | None. Excel / LibreOffice to open Excel files, a PDF viewer for PDFs | — |

**Installation (recommended):** run `WarehouseManagement-Setup-<version>.exe`.
- No administrator rights needed: by default it installs for the current user only. If an administrator chooses
  "all users", it installs into Program Files.
- A Start menu shortcut and optionally a desktop shortcut are added; it can be removed from "Apps".
- The self-test runs automatically at the end of the installation; any problem is reported to the user.
- Silent installation (mass deployment): `WarehouseManagement-Setup-<version>.exe /VERYSILENT /SUPPRESSMSGBOXES /CURRENTUSER`
  (optional: `/COMPANY="ABC Makina A.Ş." /DBNAME=warehouse`).
- The **Setup information** page of the wizard asks for the company name and the database name; they are written to
  `setup.ini` in the program folder. The company name is shown in the app (it can be changed under Settings → Company);
  the database becomes `%USERPROFILE%\.wms\<name>.db`. If the `WMS_DB` environment variable is set, the database is
  taken from there.
- Uninstalling (Settings → Apps or the Start menu) opens the app's own window: **keep** the data and the license,
  **back up then delete** (one zip, deleted only after it has been verified) or **delete**. A shared database (outside
  the folder) is never touched.
  Uninstall: `unins000.exe /VERYSILENT`.

**Portable (no installation):** unzip `WarehouseManagement-<version>-win64.zip`; `WarehouseManagement.exe` in the folder
runs directly.

**Update:** install the new version's setup over the old one. If the app is running, it is asked to close.
Data does not live in the program folder, so updating and uninstalling never touch it. The database schema is
upgraded on first start; an automatic backup is taken first.

**After the first installation (Settings):**
1. **Backup copy:** choose a network folder or a USB drive. If backups only stay on the same disk, they are all lost
   together when the disk fails.
2. **Daily email summary** (optional): SMTP server and recipients. Test it with "Send test". The password is stored
   encrypted for the Windows user.
3. Complete the machine / line list on the **Machines** page; usage records only pick machines from this list.
4. **Run in the background:** when the window is closed the app keeps running in the notification area (next to the
   clock). The session ends meanwhile; opening it asks for a sign-in again. Every 15 minutes the background does: the
   daily backup, the backup copy, the email summary and a Windows notification for new critical stock. "Start in the
   background when Windows starts" is turned on in the installer or in Settings. To quit completely, right-click the
   icon → Exit. Starting the app while it is already running brings the running one to the front instead of a
   second copy.

**Windows Smart App Control:** on Windows 11, when this feature is on it may block a new unsigned application ("An App
Control policy has blocked this file"). The block is sometimes temporary on the first start. The lasting, reliable
fix is to sign the exe and the setup file with a **code-signing certificate**; this also removes the SmartScreen
warning. Turning Smart App Control off is not recommended.

**Verifying the installation:** `WarehouseManagement.exe --selftest --report C:\temp\selftest.txt` runs the main parts
of the app on a temporary database: database, stock movement, label PDF / ZPL, Excel and the UI. Real data is never
touched.

### Data location
| What | Where |
|---|---|
| Database | `%USERPROFILE%\.wms\warehouse.db` (changed with the `WMS_HOME` environment variable) |
| Automatic backup | `...\backups\auto` (on the first start of each day; the last 14 days are kept) |
| Operation log | `...\logs\wms.log` (5 MB × 10 files) |
| Error log | `...\error.log` |

**Shared (network) use:** `WMS_HOME` must point to a shared folder and use the same path on every computer. SQLite on
a network share is reliable for **a few concurrent users** (2–5 people). The share must be on a stable SMB server;
sync folders such as OneDrive, Dropbox or Google Drive must **not** be used — they can corrupt the file. Every
computer must run the same version of the app; an older version refuses to open a database with a newer schema.

## 2. Label printer requirements

| Topic | Requirement |
|---|---|
| A4 sheet | Any laser / inkjet printer. Templates: 2×5 (105×57 mm) and 3×8 (70×37 mm). Print scale must be **100 %** ("fit to page" off). |
| Thermal roll | A thermal printer with a Windows driver (Zebra, TSC, Godex, Honeywell, Argox…). Built-in templates: 100×50, 60×40, 50×30 mm; a custom size is entered in the Design… screen. |
| Resolution | 203 dpi (standard) or 300 dpi. The template's dpi must be **the same** as the printer's; QR modules are drawn on the printer's dot grid. |
| QR readability | A QR module must be at least 0.25 mm; the design screen warns if it is smaller. At 203 dpi a 50×30 mm label is borderline, 60×40 mm is recommended. |
| Driver method | Works with every printer. In the driver, set the paper size to the label size and the margins to 0. |
| ZPL method | Zebra and ZPL-compatible printers only (many TSC / Godex models emulate ZPL). Commands are sent RAW, bypassing the driver; the sharpest and fastest result. Turkish characters need UTF-8 (^CI28) support in the printer, present on Zebras made after 2010. |
| Calibration | Design… → "Print calibration label" checks offset and rotation; correct with X / Y offset (mm) and 180° rotation. |
| Scanner | Any USB / Bluetooth handheld scanner that reads QR (keyboard emulation, Enter suffix). On a Turkish Q keyboard the scanner's language must be **TR**. |
| Reprint | Labels → "Recent prints": a torn or lost label is reprinted with the same QR content (the last 1000 prints are kept). |

## 3. Developer / build computer

| Requirement | Version |
|---|---|
| Windows | 10/11 64-bit (the .exe and RAW ZPL printing are Windows-only) |
| Python | 3.11 – 3.13, 64-bit. The python.org installer is recommended ("Add to PATH" ticked). conda works too. |
| Packages | `requirements.txt` (runtime), `requirements-dev.txt` (pytest + PyInstaller) |
| Internet | To download the packages on first setup (~150 MB) |

```powershell
# Run from source
python -m pip install -r requirements.txt
python run.py --demo

# Tests
python -m pip install -r requirements-dev.txt
python -m pytest -q

# Build (virtual env + tests + .exe + self-test + zip + installer)
powershell -ExecutionPolicy Bypass -File build.ps1
# Output: dist\WarehouseManagement-Setup-<version>.exe (+ a copy under the old name), dist\WarehouseManagement-<version>-win64.zip, dist\WarehouseManagement\
```

The installer needs **Inno Setup 6** (`winget install --id JRSoftware.InnoSetup -e --scope user`). Without it,
build.ps1 only produces the zip and says so. Installer definition: `installer\WarehouseManagement.iss`.

`build.ps1` options: `-SkipTests`, `-Python <path>`, `-NoVenv` (uses a Python that already has the packages). The
script runs the built .exe with `--selftest`; if the check fails, no zip is produced.

**Continuous integration:** `.github/workflows/tests.yml` runs the full test suite on GitHub (Windows, Python 3.13)
for every push, pull request and `v*` tag. No key or vendor file is needed there: the tests create temporary keys.

**Code signing (optional):** needs `signtool.exe` from the Windows SDK. The certificate is given through environment
variables; build.ps1 signs both `WarehouseManagement.exe` (before the self-test) and the setup file with SHA-256 + a
timestamp:
```
$env:WMS_SIGN_PFX  = "C:\certificate\company.pfx"; $env:WMS_SIGN_PASS = "password"   # PFX file
# or: $env:WMS_SIGN_THUMB = "<certificate thumbprint>"                                 # Windows certificate store
# optional: $env:WMS_SIGN_TS = "http://timestamp.digicert.com"
```
Without the variables signing is skipped. Never write the password into the script.

**Distributing updates:** Settings → About → *Update folder* is set to a network share. When a new
`WarehouseManagement-Setup-<version>.exe` is placed there (build.ps1 copies it itself when `$env:WMS_UPDATE_DIR` is
set), every computer gets a "New version available" notification in the background; the *Update* button takes a
backup and starts the installer. An optional `release.txt` (`release.en.txt` for the English UI; line 1 the version,
then the release notes) can be put in the folder. Versions 1.5.1 and older look for `DepoYonetimi-Kurulum-<version>.exe`
and `surum.txt`: build.ps1 also produces the installer under the old name (with its own signature); put both in the
folder.

**Releases on GitHub:** every version gets a `vX.Y.Z` tag and a GitHub release with `WarehouseManagement-Setup-<version>.exe`
attached (the repository is private).

**Raising the version:** `wms/config.py` → `VERSION`, `installer/WarehouseManagement.iss` → `AppVersion`, and a row
in `docs/CHANGELOG.md`. The exe file properties and the zip name come from `VERSION`. If the database changes, add a
new step to `MIGRATIONS` in `wms/db.py`.

**Known notes**
- A folder installation was chosen instead of a single file (`--onefile`). A one-file exe unpacks itself into a temp
  folder on every start and starts slowly; antivirus false positives are also more frequent.
- UPX compression is off (antivirus compatibility).
- With conda's Python, `build.ps1` adds the `Library\bin` folder to PATH automatically; the sqlite3 / ffi / ssl DLLs
  come from there.
- An unsigned exe may show a Windows SmartScreen warning on first start ("More info → Run anyway"). A code-signing
  certificate is recommended for in-house distribution.

## 3a. Code protection and licensing

**Code protection (automatic on every build — build.ps1 "Code protection" step):**
`tools/protect_build.py` compiles every module of the app with `-OO` (docstrings and asserts are removed), obfuscates
local variable names and encrypts + seals them with a random key unique to this build: `build/app.bin`. The package
contains no `wms/*.py` and no plain `.pyc`. Layers of `wms_loader.py`:

1. **The key is bound to the package.** After PyInstaller and (if any) code signing, `protect_build.py bind` reseals
   the archive: encryption key = build key + a digest of `WarehouseManagement.exe`, `python*.dll`, every `.pyd`,
   `base_library.zip` and the open `.py` files. If one of them changes (injected code, a patched DLL), the archive
   does not open. **So do not change package files after the bind step, and do not sign the exe by hand afterwards**
   (signing happens inside build.ps1, before bind).
2. **Seal:** if a single byte of the archive changes, the app does not start.
3. **Modules stay encrypted in memory;** each is decrypted only while it is imported.
4. **Runtime guard:** if a debugger / tracing is detected the app closes; dumping the decrypted code and running `.py`
   files dropped into the package later are blocked.
5. Open `.py` files in the package are loaded without a cache (`.pyc`).

No effect during development (unpackaged). Do not check things with `assert` in app code (it does not run in the
package); use an explicit `if … raise`. Limit: the protection is pure Python (an unsigned native module would be
caught by Smart App Control); it makes reading and changing the code expensive, not impossible.

**Update signature:** the app's *Update* button only runs a setup file carrying the publisher's Ed25519 signature
(`WarehouseManagement-Setup-<version>.exe` + `.exe.sig` next to it). build.ps1 signs the setup file itself
(`tools/sign_update.py`); copy **both files together** to the network update folder. The private key is in
`..\wms_vendor\update_signing.key`: **back it up, never share it.** If it is lost, installed apps do not accept a new
version through *Update* (running the setup file by hand always works).

If Smart App Control blocks a freshly built unsigned exe, build.ps1 verifies the package with the key inside the exe,
without the source code (`tools/verify_package.py`), and continues with a warning. Lasting fix: code signing (above).

**Device lock:** the packaged app only opens on an activated computer; a copied app (or data folder) does not open
on another computer. There is no trial period, expiry date or edition.
In the Windows package, the stored activation must also pass DPAPI protection bound to the Windows installation, in
addition to the device code. Existing DPAPI records can be used on update. If there is an old plain-text or non-DPAPI
record, enter the activation code issued for the same device once more. When Windows is reinstalled, check the device
code and issue a new code if needed.
1. On first start a new computer shows its **device code** (e.g. 7KQ4M-2XHTA); the customer sends it to you.
2. With `tools\Cihaz Kodu.bat` (or `python tools/activation_codes.py`) enter the device code and the **customer /
   company name** and press **Generate code** → **activation code** (`WMS3-…`, ~150 characters). **Copy email text**
   puts the code and the paste instructions on the clipboard as ready text. The customer name is signed into the code;
   the app shows it as *Licensed to*, and the code fails if it is changed.
   Command line: `python tools/activation_codes.py 7KQ4M-2XHTA "Company Name"`.
   **As an exe:** `License Generator.exe` in the vendor folder (no Python needed). It contains no key; it reads the
   private key and the records from its own folder (`license_signing.key`, `devices.json`), so it must stay in that
   folder. To rebuild it: `powershell -ExecutionPolicy Bypass -File tools\build_license_tool.ps1` (checks that the key
   is not in the exe and copies the exe to the vendor folder). Never give it to a customer.
3. The customer enters the code in the same window (later: Settings → About → Device lock) with **Paste**. Done once.

**The code is signed (Ed25519).** The vendor's private key produces it: `..\wms_vendor\license_signing.key`. The app
only contains the public key (`wms/license.py` → `LICENSE_PUBKEY`): even a decrypted app cannot generate codes.
**Back this file up, never share it.** If it is lost, no codes can be generated for new computers (issued codes keep
working); if it is stolen, someone else can generate codes. Changing `LICENSE_PUBKEY` invalidates every issued code.
Without the key the tool generates nothing, and with a wrong key it does not either (it compares with the public key).

`WMS2-…` codes (13.11.2026, without a name) stay valid. Old short codes (`XXXX-XXXX-XXXX-XXXX`) are no longer
generated; those issued back then are in the `LEGACY` list (device + code digest) and stay valid on their own computer
only. Issued codes are listed in `..\wms_vendor\devices.json` (old records are never deleted).

**Ledger seal:** every movement is sealed with an HMAC linked to the previous one (`wms/seal.py`). If the database is
changed from outside, Settings → Check stock consistency and the hourly background check report the first broken
record. The seal keys are **not in the source code** (so the repository can be shared): they are in
`..\wms_vendor\seal.key` on the build computer; `tools/protect_build.py` embeds them into the encrypted archive.
Without the file the build **stops** — an app built without the keys would report every installed database as
"tampered". The key values must **never change.** When running from source without the file, a development key is
used (the self-test shows `seal key: dev`); a packaged app must show `build`.

**Key files that must be backed up (not in the repository, cannot be recreated if lost):**

| File | Used for | If lost |
|---|---|---|
| `..\wms_vendor\license_signing.key` | generating activation codes | no codes for new computers |
| `..\wms_vendor\devices.json` | record of issued codes | the record is lost (codes keep working) |
| `..\wms_vendor\update_signing.key` | signing update files | *Update* does not accept a new version |
| `..\wms_vendor\seal.key` | ledger / audit log seal | a new build cannot verify installed databases |

Copy these folders to an encrypted USB drive / a safe place; never email them, never put them in the repository.

**Clean, data-free installer:** the installer contains only the application files; no database, backup, key or sample
data. The data is created empty in the user folder (`%USERPROFILE%\.wms`) on first start. As its last step build.ps1
copies the installer, its signature and the portable zip into `release\<version>\`.

## 4. Support

| Situation | What to do |
|---|---|
| An error message appeared | The message is written to `error.log`. Settings → Support → **Create support package**. |
| Reporting a problem | The support package (.zip) contains system info, versions, printers, label templates, operation logs and error logs. A database copy is optional; password hashes are removed from the copy. |
| Quick info | Settings → Support → **Copy system information** (version, schema, database size, printers…) |
| Suspected stock inconsistency | Settings → **Check stock consistency** (file integrity, guards, ledger ↔ current stock) |
| Wrong operation / data loss | Operations are cancelled with "Undo". For bigger problems use Settings → **Restore from backup**; a safety backup of the current state is taken automatically first. |
| The app does not start | Run `WarehouseManagement.exe --selftest` and send `error.log` and `logs\wms.log`. |
| Forgotten password | An administrator resets it on the Users page. |

Developer: **lgcnrb** · https://github.com/lgcnrb
