$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { Write-Error 'Run install.ps1 first'; exit 3 }
& $python -m aetherfluid @args
exit $LASTEXITCODE
