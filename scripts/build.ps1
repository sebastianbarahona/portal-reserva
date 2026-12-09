$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$podman = if ($env:PODMAN_BIN) { $env:PODMAN_BIN } else { Join-Path $env:ProgramFiles 'RedHat\Podman\podman.exe' }
& $podman build --format docker -f "$root/deploy/Containerfile.api" -t reservas-api:local "$root"
& $podman build --format docker -f "$root/deploy/Containerfile.portal" -t reservas-portal:local "$root"
