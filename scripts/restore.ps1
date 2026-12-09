param([Parameter(Mandatory = $true)][string]$Backup)

$ErrorActionPreference = 'Stop'
$podman = if ($env:PODMAN_BIN) { $env:PODMAN_BIN } else { Join-Path $env:ProgramFiles 'RedHat\Podman\podman.exe' }
if (-not (Test-Path -LiteralPath $Backup -PathType Leaf)) { throw 'El archivo de respaldo no existe.' }
$running = & $podman inspect -f '{{.State.Running}}' reservas-api 2>$null
if ($running -eq 'true') { throw 'Detenga la API antes de restaurar (.\scripts\down.ps1).' }
$confirmation = Read-Host 'Esto reemplazará la base persistente. Escriba RESTAURAR para continuar'
if ($confirmation -ne 'RESTAURAR') { Write-Host 'Restauración cancelada.'; exit 1 }
$temporaryContainer = 'reservas-restore-tmp'
$temporaryDatabase = '/data/reservas-restore-source.sqlite3'
& $podman rm -f $temporaryContainer 2>$null
try {
    & $podman run -d --name $temporaryContainer -v reservas-data:/data reservas-api:local sleep infinity | Out-Null
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $podman cp $Backup "$temporaryContainer`:$temporaryDatabase"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $podman exec $temporaryContainer python restore_database.py --input $temporaryDatabase
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host 'Restauración completada. Inicie el servicio con .\scripts\up.ps1.'
} finally {
    & $podman rm -f $temporaryContainer 2>$null
}
