Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$serverRoot = Join-Path $projectRoot "cisco-pt-mcp"

Push-Location $serverRoot
try {
    python -m src.server
}
finally {
    Pop-Location
}
