$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

if (Get-Command py -ErrorAction SilentlyContinue) {
    $PythonBootstrap = "py"
    $BootstrapArgs = @("-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $PythonBootstrap = "python"
    $BootstrapArgs = @()
} else {
    Write-Error "Python 3 is required but was not found in PATH."
}

if (-not (Test-Path ".venv")) {
    & $PythonBootstrap @BootstrapArgs -m venv .venv
}

$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
& $VenvPython -m pip install --upgrade pip | Out-Null
& $VenvPython -m pip install -e . | Out-Null

if ((-not (Test-Path "config/config.json")) -and $Host.UI.RawUI) {
    & $VenvPython scripts/init_project.py --interactive
} else {
    & $VenvPython scripts/init_project.py
}

& $VenvPython scripts/cli.py validate
& $VenvPython scripts/cli.py build

Write-Host ""
Write-Host "Resume Pointers is initialized."
Write-Host ""
Write-Host "Useful next commands:"
Write-Host "  .venv\Scripts\Activate.ps1"
Write-Host "  python scripts/init_project.py --interactive --reconfigure"
Write-Host "  python scripts/cli.py show-source-paths"
Write-Host "  python scripts/cli.py summary"
Write-Host "  python scripts/cli.py list-checkpoints"
Write-Host "  python scripts/cli.py import-source codex"
Write-Host "  python scripts/mcp_server.py"
