$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$podman = if ($env:PODMAN_BIN) { $env:PODMAN_BIN } else { Join-Path $env:ProgramFiles 'RedHat\Podman\podman.exe' }
& $podman container exists reservas-api
if ($LASTEXITCODE -ne 0) { throw 'El contenedor reservas-api no existe.' }
$stamp = (Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$outputDirectory = Join-Path $root 'backups'
$output = Join-Path $outputDirectory "reservas-$stamp.sqlite3"
$temporary = "/data/reservas-backup-$stamp.sqlite3"
New-Item -ItemType Directory -Force -Path $outputDirectory | Out-Null
try {
    & $podman exec reservas-api python backup_database.py --output $temporary
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    & $podman cp "reservas-api:$temporary" $output
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    Write-Host "Respaldo creado: $output"
} finally {
    & $podman exec reservas-api rm -f $temporary 2>$null
}
