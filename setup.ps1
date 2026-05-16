# Vocal Remover - Setup and Launch
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host ""
Write-Host "=== VOCAL REMOVER SETUP ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check Python
Write-Host "[1/4] Checking Python..." -ForegroundColor Yellow
try {
    $v = & python --version 2>&1
    Write-Host "      OK: $v" -ForegroundColor Green
} catch {
    Write-Host "      FAIL: Python not found. Install from https://python.org" -ForegroundColor Red
    pause; exit 1
}

# 2. Create venv
Write-Host "[2/4] Setting up virtual environment..." -ForegroundColor Yellow
$venv = Join-Path $ScriptDir "venv"
if (-not (Test-Path $venv)) {
    python -m venv $venv
    Write-Host "      Created." -ForegroundColor Green
} else {
    Write-Host "      Already exists." -ForegroundColor Green
}

# 3. Install packages
Write-Host "[3/4] Installing packages (first run: ~2-3 GB)..." -ForegroundColor Yellow
& "$venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
& "$venv\Scripts\pip.exe" install -r (Join-Path $ScriptDir "requirements.txt")
if ($LASTEXITCODE -ne 0) {
    Write-Host "      FAIL: installation error." -ForegroundColor Red
    pause; exit 1
}
Write-Host "      Done." -ForegroundColor Green

# 4. Clear pycache (prevents null-byte errors from stale compiled files)
Write-Host "[4/4] Clearing stale cache files..." -ForegroundColor Yellow
Get-ChildItem -Path $venv -Recurse -Directory -Filter "__pycache__" |
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
Write-Host "      Done." -ForegroundColor Green

# Open VS Code if available
if (Get-Command code -ErrorAction SilentlyContinue) {
    code $ScriptDir
}

Write-Host ""
Write-Host "=== Setup complete. Launching app... ===" -ForegroundColor Cyan
Write-Host ""

& "$venv\Scripts\python.exe" (Join-Path $ScriptDir "main.py")
