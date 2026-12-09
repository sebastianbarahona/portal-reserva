$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$podman = if ($env:PODMAN_BIN) { $env:PODMAN_BIN } else { Join-Path $env:ProgramFiles 'RedHat\Podman\podman.exe' }
& $podman build -f "$root\deploy\Containerfile.test" -t reservas-api-test:local $root
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $podman run --rm reservas-api-test:local
exit $LASTEXITCODE
