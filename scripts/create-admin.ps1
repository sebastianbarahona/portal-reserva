$ErrorActionPreference = 'Stop'
$podman = if ($env:PODMAN_BIN) { $env:PODMAN_BIN } else { Join-Path $env:ProgramFiles 'RedHat\Podman\podman.exe' }
& $podman container exists reservas-api
if ($LASTEXITCODE -ne 0) { throw 'El contenedor reservas-api no existe. Ejecute .\scripts\up.ps1 primero.' }
& $podman exec -it reservas-api python create_admin.py
