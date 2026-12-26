# PROJECT Ω — Clean Distributable ZIP Packager
# Excludes .env, API keys, node_modules, .next, .venv, caches, local DBs, and .git.
$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$OutZip = Join-Path (Split-Path $Root -Parent) "PROJECT-OMEGA-v0.1.0-$Timestamp.zip"
$Staging = Join-Path $env:TEMP "omega_zip_staging_$Timestamp"

$ExcludeDirs = @(
    ".git", ".venv", "venv", "env", "node_modules", ".next", "out",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "data", "playwright-report", "test-results", "dist", "build"
)
$ExcludeFiles = @(".env", "*.db", "*.db-wal", "*.db-shm", "*.sqlite", "*.sqlite3", "*.zip", "*.log", "*.pem", "*.key")

if (Test-Path $Staging) { Remove-Item $Staging -Recurse -Force }
New-Item -ItemType Directory -Path $Staging | Out-Null
$Dest = Join-Path $Staging "PROJECT-OMEGA"
New-Item -ItemType Directory -Path $Dest | Out-Null

$RobocopyArgs = @($Root, $Dest, "/E", "/NFL", "/NDL", "/NJH", "/NJS", "/NC", "/NS", "/NP", "/XD")
$RobocopyArgs += $ExcludeDirs
$RobocopyArgs += "/XF"
$RobocopyArgs += $ExcludeFiles

& robocopy @RobocopyArgs | Out-Null
if ($LASTEXITCODE -ge 8) {
    throw "robocopy failed with exit code $LASTEXITCODE"
}

if (Test-Path $OutZip) { Remove-Item $OutZip -Force }
Compress-Archive -Path $Dest -DestinationPath $OutZip -CompressionLevel Optimal
Remove-Item $Staging -Recurse -Force

$SizeMB = [math]::Round((Get-Item $OutZip).Length / 1MB, 2)
Write-Host "Created clean distributable ZIP: $OutZip ($SizeMB MB)" -ForegroundColor Green
