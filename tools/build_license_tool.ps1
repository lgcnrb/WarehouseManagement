# Copyright (c) 2026 Selim Birincioğlu. MIT License.
# Builds the VENDOR licence tool (tools/activation_codes.py) as one exe: "License Generator.exe".
# The exe holds NO key: it reads license_signing.key / devices.json from its own folder at run time, so it is copied
# into the vendor folder (..\wms_vendor) next to the key. Never give it to customers, never put it in the repository.
#
#   powershell -ExecutionPolicy Bypass -File tools\build_license_tool.ps1
param([string]$Python = ".venv-build\Scripts\python.exe", [string]$Vendor = "..\wms_vendor")
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)
$conda = Join-Path $env:USERPROFILE "miniconda3\envs\cv\Library\bin"
if (Test-Path $conda) { $env:PATH = "$conda;$env:PATH" }      # Qt / ssl DLLs of a conda-based Python
& $Python -m PyInstaller --noconfirm --clean --onefile --windowed --name "License Generator" `
    --icon "$PWD\assets\wms.ico" --paths . --paths tools `
    --distpath build\vendor_tool\dist --workpath build\vendor_tool\work --specpath build\vendor_tool `
    --exclude-module openpyxl --exclude-module sqlalchemy --exclude-module PIL --exclude-module qrcode `
    tools\activation_codes.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
$exe = "build\vendor_tool\dist\License Generator.exe"
# safety: the private keys must never be inside the exe
foreach ($k in "license_signing.key", "update_signing.key", "seal.key") {
    $f = Join-Path $Vendor $k
    if (Test-Path $f) {
        $secret = (Get-Content $f -Raw).Trim()
        if ($secret -and (Select-String -Path $exe -Pattern ([regex]::Escape($secret)) -SimpleMatch -Quiet)) {
            Remove-Item $exe -Force; throw "$k found inside the exe - the exe was deleted"
        }
    }
}
if (Test-Path $Vendor) { Copy-Item $exe $Vendor -Force; Write-Host "Copied: $Vendor\License Generator.exe" }
else { Write-Host "Vendor folder not found ($Vendor); exe: $exe" }
