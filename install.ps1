# Windows installer (PowerShell). Creates .venv here and installs everything (all free).
# Run:  powershell -ExecutionPolicy Bypass -File install.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Fail($msg) { Write-Host ""; Write-Host "FAILED: $msg" -ForegroundColor Red; exit 1 }
function Step($label, [scriptblock]$cmd) {
    Write-Host "==> $label"
    & $cmd
    if ($LASTEXITCODE -ne 0) { Fail "$label (exit code $LASTEXITCODE). Scroll up for the error." }
}

# 1. find Python 3.10+ ("python" first, then the Windows launcher "py -3")
$py = $null
foreach ($cand in @(@("python"), @("py", "-3"))) {
    try {
        $out = & $cand[0] @($cand[1..($cand.Length - 1)] + @("-c", "import sys; print(sys.version_info[0]*100+sys.version_info[1])")) 2>$null
        if ($LASTEXITCODE -eq 0 -and [int]$out -ge 310) { $py = $cand; break }
    } catch { }
}
if (-not $py) { Fail "Python 3.10 or newer was not found. Install it from python.org and tick 'Add python.exe to PATH', then run this again." }
Write-Host "Using Python: $($py -join ' ')"

# 2. virtual environment + packages
$pyexe = $py[0]; $pyargs = @(); if ($py.Length -gt 1) { $pyargs = $py[1..($py.Length - 1)] }
Step "Create .venv" { & $pyexe @pyargs -m venv .venv }
$vpy = ".\.venv\Scripts\python.exe"
Step "Upgrade pip" { & $vpy -m pip install --upgrade pip }
Step "Install requirements (a few minutes the first time)" { & $vpy -m pip install -r requirements.txt }
Step "Install optional features (captions, text behind person)" { & $vpy -m pip install -r requirements-optional.txt }
Step "Install 01world-montage" { & $vpy -m pip install -e . --no-deps }

# 3. launcher: 01world-montage.cmd works from any folder if you add this folder to PATH
Set-Content -Path "01world-montage.cmd" -Value '@echo off
"%~dp0.venv\Scripts\python.exe" -m o1montage %*'

# 4. self-check
Write-Host "==> Self-check (doctor)"
& .\01world-montage.cmd doctor
Write-Host ""
Write-Host "Installed. Try:  .\01world-montage.cmd --help"
Write-Host "ffmpeg is bundled through imageio-ffmpeg, nothing else to install. Pillow wheels on Windows include raqm for Arabic."
Write-Host "Optional 3D (Blender scenes): .\01world-montage.cmd blender --help"
