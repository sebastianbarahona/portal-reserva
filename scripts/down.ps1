$ErrorActionPreference = 'Stop'
$podman = if ($env:PODMAN_BIN) { $env:PODMAN_BIN } else { Join-Path $env:ProgramFiles 'RedHat\Podman\podman.exe' }
& $podman rm -f reservas-portal reservas-api 2>$null
