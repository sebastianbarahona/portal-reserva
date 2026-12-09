$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$port = if ($env:PORTAL_PORT) { $env:PORTAL_PORT } else { '8088' }
$podman = if ($env:PODMAN_BIN) { $env:PODMAN_BIN } else { Join-Path $env:ProgramFiles 'RedHat\Podman\podman.exe' }
& $podman network exists reservas-net 2>$null; if ($LASTEXITCODE -ne 0) { & $podman network create reservas-net | Out-Null }
& $podman volume exists reservas-data 2>$null; if ($LASTEXITCODE -ne 0) { & $podman volume create reservas-data | Out-Null }
& $podman rm -f reservas-api reservas-portal 2>$null
& $podman run -d --name reservas-api --network reservas-net --network-alias api -e DATABASE_PATH=/data/reservas.sqlite3 -e TZ=America/Santiago -v reservas-data:/data reservas-api:local | Out-Null
$attempt = 0
do {
    Start-Sleep -Seconds 1
    $attempt += 1
    $health = & $podman inspect -f '{{.State.Health.Status}}' reservas-api 2>$null
} until ($health -eq 'healthy' -or $attempt -ge 25)
if ($health -ne 'healthy') { & $podman logs reservas-api; throw 'La API no quedó saludable.' }
& $podman run -d --name reservas-portal --network reservas-net -p "0.0.0.0:$port`:8080" reservas-portal:local | Out-Null
$attempt = 0
do {
    Start-Sleep -Seconds 1
    $attempt += 1
    $health = & $podman inspect -f '{{.State.Health.Status}}' reservas-portal 2>$null
} until ($health -eq 'healthy' -or $attempt -ge 25)
if ($health -ne 'healthy') { & $podman logs reservas-portal; throw 'El portal no quedó saludable.' }
Write-Host "Portal disponible en http://127.0.0.1:$port"
