param([switch]$CoreOnly,[string]$OfflineWheelhouse,[switch]$Dev,[switch]$Uninstall)
$ErrorActionPreference = 'Stop'
$flags = @()
if ($CoreOnly) { $flags += '--core-only' }
if ($OfflineWheelhouse) { $flags += @('--offline-wheelhouse',$OfflineWheelhouse) }
if ($Dev) { $flags += '--dev' }
if ($Uninstall) { $flags += '--uninstall' }
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 "$PSScriptRoot\tools\install.py" @flags
} else {
    & python "$PSScriptRoot\tools\install.py" @flags
}
exit $LASTEXITCODE
