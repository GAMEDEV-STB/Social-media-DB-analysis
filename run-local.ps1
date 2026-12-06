$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -3 -m venv .venv
}

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt

if (-not $env:MYSQL_PASSWORD) {
    $securePassword = Read-Host "MySQL password (leave blank if none)" -AsSecureString
    $env:MYSQL_PASSWORD = [System.Net.NetworkCredential]::new("", $securePassword).Password
}

& $python app.py
