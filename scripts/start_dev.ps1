<#
.SYNOPSIS
    One-click Windows PowerShell launcher for the Iranian Equity Scenario Simulator (Backend + Frontend).
#>

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

Write-Host "=== Iranian Equity Scenario Simulator (فملی / NICICO) ===" -ForegroundColor Cyan

# 1. Verify Backend venv & dependencies
if (-not (Test-Path $VenvPython)) {
    Write-Host "[Backend] Creating Python virtual environment..." -ForegroundColor Yellow
    Push-Location $BackendDir
    python -m venv .venv
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -e ".[dev]"
    Pop-Location
}

# 2. Resolve Node / npm (falls back cleanly if installed in standard locations)
$NpmCmd = Get-Command npm -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Source
if (-not $NpmCmd) {
    $CandidateNodeDirs = @(
        "D:\Programs\nodejs",
        "C:\Program Files\nodejs",
        "$env:LOCALAPPDATA\Programs\nodejs",
        (Join-Path $RepoRoot ".tools\node")
    )
    foreach ($dir in $CandidateNodeDirs) {
        if (Test-Path (Join-Path $dir "npm.cmd")) {
            $env:PATH = "$dir;$env:PATH"
            $NpmCmd = Join-Path $dir "npm.cmd"
            break
        }
    }
}

if (-not $NpmCmd) {
    Write-Error "Node.js / npm was not found in PATH. Install Node.js LTS (e.g. 'winget install OpenJS.NodeJS.LTS') and re-run this script."
}

# 3. Install Frontend node_modules if missing
if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    Write-Host "[Frontend] Installing npm packages..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    & $NpmCmd install
    Pop-Location
}

# 4. Launch Backend & Frontend cleanly and terminate both on exit
Write-Host "[Backend] Starting FastAPI on http://127.0.0.1:8000 ..." -ForegroundColor Green
$BackendProc = Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "simulator.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" `
    -WorkingDirectory $BackendDir `
    -PassThru -NoNewWindow

Write-Host "[Frontend] Starting Vite dev server on http://127.0.0.1:5173 ..." -ForegroundColor Green
$FrontendProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "npm run dev -- --host 127.0.0.1 --port 5173" `
    -WorkingDirectory $FrontendDir `
    -PassThru -NoNewWindow

Write-Host ""
Write-Host "Ready! Open http://127.0.0.1:5173 in your browser. Press Ctrl+C to stop both services." -ForegroundColor Cyan

try {
    while (-not $BackendProc.HasExited -and -not $FrontendProc.HasExited) {
        Start-Sleep -Seconds 1
    }
}
finally {
    Write-Host "`nStopping services..." -ForegroundColor Yellow
    if ($BackendProc -and -not $BackendProc.HasExited) {
        cmd /c "taskkill /PID $($BackendProc.Id) /T /F >nul 2>&1"
        Stop-Process -Id $BackendProc.Id -Force -ErrorAction SilentlyContinue
    }
    if ($FrontendProc -and -not $FrontendProc.HasExited) {
        cmd /c "taskkill /PID $($FrontendProc.Id) /T /F >nul 2>&1"
        Stop-Process -Id $FrontendProc.Id -Force -ErrorAction SilentlyContinue
    }
}
