<#
Depo Yonetimi — Windows build script

  powershell -ExecutionPolicy Bypass -File build.ps1               # full build
  powershell -ExecutionPolicy Bypass -File build.ps1 -SkipTests    # skip the tests
  powershell -ExecutionPolicy Bypass -File build.ps1 -Python C:\Python313\python.exe

Steps: find Python → .venv-build virtual env → dependencies → tests → icon + version info → code protection →
PyInstaller → bind archive to package → self-test of the built .exe (--selftest) → zip → installer + update
signature → data-free check → release\<version>\
#>
param(
    [string]$Python = "",
    [switch]$SkipTests,
    [switch]$NoVenv,            # use the given Python without a venv (packages must be installed)
    [string]$Venv = ".venv-build"
)
$ErrorActionPreference = "Stop"
# print() with Turkish characters must not fail even if the console code page is cp1252
$env:PYTHONUTF8 = "1"
Set-Location $PSScriptRoot
function Step($t) { Write-Host "`n==> $t" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what başarısız (çıkış kodu $LASTEXITCODE)" } }

Step "Python"
if (-not $Python) {
    if (Get-Command py -ErrorAction SilentlyContinue) { $Python = (& py -3 -c "import sys; print(sys.executable)") }
    else {
        $c = Get-Command python -ErrorAction SilentlyContinue
        if ($c -and $c.Source -notlike "*WindowsApps*") { $Python = $c.Source }
    }
}
if (-not $Python -or -not (Test-Path $Python)) {
    throw "Python 3.11+ bulunamadı. https://www.python.org/downloads/ adresinden kurun ('Add to PATH' işaretli) veya -Python ile yol verin."
}
$ver = & $Python -c "import sys; print('%d.%d' % sys.version_info[:2])"
if ([version]$ver -lt [version]"3.11") { throw "Python $ver çok eski; 3.11 veya üstü gerekli." }
Write-Host "Python $ver : $Python"

if ($NoVenv) { $py = $Python }
else {
    Step "Sanal ortam ($Venv)"
    if (-not (Test-Path "$Venv\Scripts\python.exe")) { & $Python -m venv $Venv; Check "venv" }
    $py = (Resolve-Path "$Venv\Scripts\python.exe").Path
    & $py -m pip install --disable-pip-version-check -q --upgrade pip; Check "pip güncelleme"
    & $py -m pip install --disable-pip-version-check -q -r requirements-dev.txt; Check "bağımlılık kurulumu"
}

if (-not $SkipTests) {
    Step "Testler"
    $env:QT_QPA_PLATFORM = "offscreen"
    & $py -m pytest -q; Check "testler"
    Remove-Item Env:QT_QPA_PLATFORM
}

Step "İkon ve sürüm bilgisi"
& $py tools\build_helpers.py icon; Check "ikon"
& $py tools\build_helpers.py version; Check "sürüm dosyası"
$appver = (& $py tools\build_helpers.py print-version).Trim()

Step "Kod koruması (şifreli arşiv)"
& $py tools/protect_build.py build; Check "Kod koruması"

Step "PyInstaller"
# with conda/Anaconda Python, sqlite3.dll, ffi.dll, libssl... live in Library\bin; add to PATH so PyInstaller finds them
$base = (& $py -c "import sys; print(sys.base_prefix)").Trim()
if (Test-Path "$base\Library\bin") {
    Write-Host "conda tabanlı Python: $base\Library\bin PATH'e eklendi"
    $env:PATH = "$base\Library\bin;$env:PATH"
}
# PyInstaller hooks load libraries in separate Python processes: so unsigned SQLAlchemy *_cy.pyd is not blocked by
# Windows Smart App Control there either, these processes pick the pure-Python version (*_cy.py) via sitecustomize.
$hook = Join-Path $PWD "build\pyhook"
New-Item -ItemType Directory -Force $hook | Out-Null
$rootEsc = $PWD.Path.Replace("\", "\\")
Set-Content -Encoding UTF8 (Join-Path $hook "sitecustomize.py") @"
import sys
sys.path.insert(0, r'$($PWD.Path)')
import wms_loader
wms_loader.prefer_pure_sqlalchemy()
"@
$oldPP = $env:PYTHONPATH
$env:PYTHONPATH = $hook
try { & $py -m PyInstaller --noconfirm --clean --log-level WARN wms.spec; Check "PyInstaller" }
finally { $env:PYTHONPATH = $oldPP }
$exe = "dist\WarehouseManagement\WarehouseManagement.exe"
if (-not (Test-Path $exe)) { throw "$exe oluşmadı" }

# Code signing (optional). With a certificate the Windows SmartScreen / Smart App Control warning goes away.
#   $env:WMS_SIGN_PFX = "C:\sertifika\firma.pfx"; $env:WMS_SIGN_PASS = "..."      (PFX file)
#   $env:WMS_SIGN_THUMB = "AB12...";                                               (thumbprint in the certificate store)
function Sign($file) {
    if (-not $env:WMS_SIGN_PFX -and -not $env:WMS_SIGN_THUMB) { return }
    $st = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\signtool.exe" -ErrorAction SilentlyContinue |
          Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $st) { throw "signtool.exe bulunamadı (Windows SDK kurun) — imzalama istendi" }
    $ts = if ($env:WMS_SIGN_TS) { $env:WMS_SIGN_TS } else { "http://timestamp.digicert.com" }
    $a = @("sign", "/fd", "SHA256", "/tr", $ts, "/td", "SHA256")
    if ($env:WMS_SIGN_PFX) { $a += @("/f", $env:WMS_SIGN_PFX); if ($env:WMS_SIGN_PASS) { $a += @("/p", $env:WMS_SIGN_PASS) } }
    else { $a += @("/sha1", $env:WMS_SIGN_THUMB) }
    & $st.FullName @a $file; Check "imzalama ($file)"
    Write-Host "İmzalandı: $file" -ForegroundColor Green
}
if ($env:WMS_SIGN_PFX -or $env:WMS_SIGN_THUMB) { Step "Kod imzalama"; Sign $exe }

# The encrypted archive's key is bound to the FINAL package (exe, python DLL, .pyd, base_library.zip, loose .py).
# If these files change after this step (including signing the exe afterwards) the app does not open.
Step "Kod koruması (arşivi pakete bağlama)"
& $py tools/protect_build.py bind dist\WarehouseManagement; Check "Arşivi pakete bağlama"

Step "Öz denetim (derlenen .exe)"
$report = Join-Path $PWD "build\selftest.txt"
Remove-Item $report -ErrorAction SilentlyContinue
# Windows Smart App Control may block a new / unsigned .exe on first run until its reputation check finishes:
# retry after a short wait (clear error if permanently blocked). Real fix: a code-signing certificate (docs/BUILD.md).
$p = $null
for ($i = 1; $i -le 4 -and -not $p; $i++) {
    try { $p = Start-Process $exe -ArgumentList "--selftest", "--report", "`"$report`"" -Wait -PassThru -ErrorAction Stop }
    catch {
        if ($i -eq 4) { break }
        $wait = [Math]::Min(30, 10 * $i)
        Write-Host "Windows uygulama denetimi engelledi ($i. deneme), $wait sn sonra yeniden denenecek..." -ForegroundColor Yellow
        Start-Sleep -Seconds $wait
    }
}
if (-not $p) {
    # new unsigned exe permanently blocked: verify with the same package's archive + key, without source code
    Write-Host "Windows exe'yi engelliyor (imzasız / itibarı yeni). Paket, exe'deki anahtarla Python üzerinden doğrulanıyor..." -ForegroundColor Yellow
    & $py tools/verify_package.py $exe $report
    if (Test-Path $report) { Get-Content $report -Encoding UTF8 | Write-Host }
    if ($LASTEXITCODE -ne 0) { throw "Paket doğrulaması başarısız; ayrıntı: $report" }
    Write-Host "UYARI: exe bu bilgisayarda Akıllı Uygulama Denetimine takıldı. Kalıcı çözüm: kod imzalama (docs/BUILD.md)." -ForegroundColor Yellow
} else {
    if (Test-Path $report) { Get-Content $report -Encoding UTF8 | Write-Host }
    if ($p.ExitCode -ne 0) { throw "Öz denetim başarısız (çıkış kodu $($p.ExitCode)); ayrıntı: $report" }
}

Step "Dağıtım paketi"
$zip = "dist\WarehouseManagement-$appver-win64.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
# right after the self-test the .exe may stay locked for a few seconds (shutdown / antivirus scan): retry
for ($i = 1; $i -le 6; $i++) {
    try { Compress-Archive -Path "dist\WarehouseManagement" -DestinationPath $zip -Force; break }
    catch { if ($i -eq 6) { throw }; Start-Sleep -Seconds 3 }
}
$mb = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "Taşınabilir paket: $zip ($mb MB)"

Step "Kurulum programı (Inno Setup)"
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
          "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) {
    Write-Host "Inno Setup bulunamadı; kurulum programı atlandı. Kurmak için:" -ForegroundColor Yellow
    Write-Host "  winget install --id JRSoftware.InnoSetup -e --scope user"
} else {
    & $iscc /Q "/DAppVersion=$appver" "installer\WarehouseManagement.iss"; Check "Inno Setup"
    $setup = "dist\WarehouseManagement-Setup-$appver.exe"
    Sign $setup
    # Versions up to 1.5.1 look for "DepoYonetimi-Kurulum-<version>.exe" in the update folder: the same installer is
    # also published under that name (the name is part of the update signature, so it gets its own .sig)
    $setupOld = "dist\DepoYonetimi-Kurulum-$appver.exe"
    Copy-Item $setup $setupOld -Force
    # Update signature (Ed25519): the app's 'Update' button only runs a setup file whose signature matches.
    # Private key: <project>\..\wms_vendor\update_signing.key (tools\vendor_paths.py; if missing: tools\sign_update.py keygen)
    $keyFile = (& $py tools/sign_update.py keypath | Select-Object -Last 1).Trim()
    if (Test-Path $keyFile) {
        & $py tools/sign_update.py sign $setup; Check "Güncelleme imzası"
        & $py tools/sign_update.py sign $setupOld; Check "Güncelleme imzası (eski ad)"
    } else {
        Write-Host "UYARI: güncelleme imza anahtarı yok ($keyFile). Kurulum dosyası imzalanmadı; uygulamadaki" -ForegroundColor Yellow
        Write-Host "       'Güncelle' düğmesi bu dosyayı kabul etmez (elle kurulum çalışır)." -ForegroundColor Yellow
    }
    if ($env:WMS_UPDATE_DIR) {          # network update folder: "New version available" on every computer
        foreach ($s in @($setup, $setupOld)) {
            Copy-Item $s $env:WMS_UPDATE_DIR -Force
            if (Test-Path "$s.sig") { Copy-Item "$s.sig" $env:WMS_UPDATE_DIR -Force }
        }
        Write-Host "Güncelleme klasörüne kopyalandı: $env:WMS_UPDATE_DIR"
    }
    $smb = [math]::Round((Get-Item $setup).Length / 1MB, 1)
    Write-Host "`nTAMAM: $setup ($smb MB)" -ForegroundColor Green
    Write-Host "Kurulum: kurulum dosyasını çalıştırın (yönetici hakkı gerekmez). Güncelleme: yeni sürümü üzerine kurun."
}

# Clean, data-free package: no database / backup / key / log / device permit may enter the package
Step "Paket denetimi (verisiz)"
$leak = Get-ChildItem "dist\WarehouseManagement" -Recurse -File -Include *.db, *.db-wal, *.db-shm, *.sqlite, *.key, *.kod, *.log, cihazlar.json, *.pfx, license.bin
if ($leak) { $leak | ForEach-Object { Write-Host "  $($_.FullName)" -ForegroundColor Red }; throw "Pakette veri / anahtar dosyası var" }
Write-Host "Pakette veri, anahtar ya da günlük dosyası yok."

# Release folder: release\<version>\ (installer + update signature + portable zip; the old-name copy for 1.5.x updates)
$rel = Join-Path $PWD "release\$appver"
New-Item -ItemType Directory -Force $rel | Out-Null
foreach ($f in @("dist\WarehouseManagement-Setup-$appver.exe", "dist\WarehouseManagement-Setup-$appver.exe.sig",
                 "dist\DepoYonetimi-Kurulum-$appver.exe", "dist\DepoYonetimi-Kurulum-$appver.exe.sig", $zip)) {
    if (Test-Path $f) { Copy-Item $f $rel -Force }
}
Write-Host "Dağıtım klasörü: $rel" -ForegroundColor Green
