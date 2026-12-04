param([switch]$CoreOnly,[string]$OfflineWheelhouse,[switch]$Dev,[switch]$Uninstall)
$ErrorActionPreference = 'Stop'
$flags = @()
if ($CoreOnly) { $flags += '--core-only' }
if ($OfflineWheelhouse) { $flags += @('--offline-wheelhouse',$OfflineWheelhouse) }
if ($Dev) { $flags += '--dev' }
if ($Uninstall) { $flags += '--uninstall' }
if (Get-Command python -ErrorAction SilentlyContinue) {
    & python "$PSScriptRoot\tools\install.py" @flags
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3.12 "$PSScriptRoot\tools\install.py" @flags
} else {
    Write-Error 'Python 3.11 or 3.12 not found'; exit 3
}
exit $LASTEXITCODE
