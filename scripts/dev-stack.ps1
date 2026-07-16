param(
    [switch]$Build,
    [switch]$WithOpenWebUI,
    [switch]$Logs,
    [switch]$Down,
    [switch]$Status
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$previousErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
docker info *> $null
$dockerInfoExitCode = $LASTEXITCODE
$ErrorActionPreference = $previousErrorActionPreference

if ($dockerInfoExitCode -ne 0) {
    Write-Host "Docker Desktop is not reachable. Start Docker Desktop, wait until the engine is running, then retry this command." -ForegroundColor Yellow
    exit $dockerInfoExitCode
}

if ($Down) {
    docker compose down
    exit $LASTEXITCODE
}

if ($Status) {
    docker compose ps
    exit $LASTEXITCODE
}

$composeArgs = @("compose")

if ($WithOpenWebUI) {
    $composeArgs += @("--profile", "local-ui")
}

$composeArgs += "up"

if ($Build) {
    $composeArgs += "--build"
}

if (-not $Logs) {
    $composeArgs += "-d"
}

& docker @composeArgs
