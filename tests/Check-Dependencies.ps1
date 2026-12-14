# Review locked example graphs with installed cargo-deny and cargo-audit.
[CmdletBinding()]
param(
    # Fetch only the public RustSec database into this private cache.
    [string]$Database = (Join-Path $PSScriptRoot '../artifacts/advisories'),
    # Offline checks require an existing, current database and cached crates.
    [switch]$Offline
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$Database = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Database)
function Invoke-CargoReview {
    & cargo @args
    if ($LASTEXITCODE -ne 0) { throw "Review failed for cargo $($args[0])" }
}
Invoke-CargoReview deny --version
Invoke-CargoReview audit --version
if (-not $Offline) {
    New-Item -ItemType Directory -Force -Path (Split-Path $Database -Parent) | Out-Null
    Invoke-CargoReview audit update-db --db $Database
}
$revision = git -C $Database rev-parse HEAD
if ($LASTEXITCODE -ne 0) {throw "Cannot identify advisory revision"}
Write-Host "RustSec $revision"
foreach ($project in 'rust-windows-development/assets/windows-starters',
                      'rust-windows-development/assets/cpu-dispatch',
                      'rust-windows-ui-design/assets/transfer-queue') {
    $dir = Join-Path $PSScriptRoot "../skills/$project"
    Write-Host $project
    Invoke-CargoReview deny --manifest-path "$dir/Cargo.toml" --locked --offline --config "$PSScriptRoot/deny.toml" check licenses bans sources
    Invoke-CargoReview audit --deny yanked --db $Database --no-fetch --file "$dir/Cargo.lock"
}
