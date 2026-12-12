# Run from a trusted Cargo project. Build scripts and tests execute project code.
[CmdletBinding()]
param(
    # Folder containing Cargo.toml and any project-local .cargo configuration.
    [string] $Project = '.',
    # Explicit architecture matrix. Tests must be executable on the host.
    [ValidateSet('x64','x86')][string[]] $Architecture = @('x64','x86'),
    # Optional Cargo package selection for a workspace.
    [string] $Package,
    # Optional comma-separated Cargo feature list.
    [string] $Features,
    [switch] $NoDefaultFeatures,
    # Only use already cached registry and Git dependencies.
    [switch] $Offline,
    # Use when the host can link the target but cannot run its tests.
    [switch] $BuildOnly,
    # Optional isolated target directory, resolved from the caller's directory.
    [string] $TargetDirectory
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Invoke-CheckedCargo([string[]]$Arguments) {
    Write-Host "cargo $($Arguments -join ' ')"
    & cargo @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) {throw "cargo $($Arguments[0]) failed with exit $LASTEXITCODE"}
}

function Get-ImageMachine([string]$Path) {
    $reader = [IO.BinaryReader]::new([IO.File]::OpenRead($Path))
    try {
        if ($reader.ReadUInt16() -ne 0x5a4d) { throw "Missing DOS header in $Path" }
        $reader.BaseStream.Position = 0x3c
        $reader.BaseStream.Position = $reader.ReadUInt32()
        if ($reader.ReadUInt32() -ne 0x4550) { throw "Missing PE header in $Path" }
        $reader.ReadUInt16()
    } finally { $reader.Dispose() }
}

$common = @('--locked')
if ($Offline) { $common += '--offline' }
if ($Package) { $common += @('--package',$Package) }
if ($Features) { $common += @('--features',$Features) }
if ($NoDefaultFeatures) { $common += '--no-default-features' }
if ($TargetDirectory) {
    $out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($TargetDirectory)
    $common += @('--target-dir',$out)
}
Push-Location -LiteralPath $Project
try {
    if (-not (Test-Path -LiteralPath Cargo.toml -PathType Leaf)) {throw 'No Cargo.toml at Project'}
    if (-not $BuildOnly) { Invoke-CheckedCargo @('fmt','--all','--','--check') }
    foreach ($arch in ($Architecture | Select-Object -Unique)) {
        $triple = if ($arch -eq 'x64') {'x86_64-pc-windows-msvc'} else {'i686-pc-windows-msvc'}
        $machine = if ($arch -eq 'x64') {0x8664} else {0x14c}
        $opts = $common + @('--target',$triple)
        if (-not $BuildOnly) {
            Invoke-CheckedCargo (@('clippy','--all-targets') + $opts + @('--','-D','warnings'))
            Invoke-CheckedCargo (@('test') + $opts)
        }
        # Read the paths Cargo actually emitted, including custom target directories.
        $messages = & cargo build --release --bins --message-format=json-render-diagnostics @opts
        if ($LASTEXITCODE -ne 0) {throw "Build failed for $triple"}
        $binaries = @($messages | ForEach-Object { $_ | ConvertFrom-Json } |
            Where-Object { $_.reason -eq 'compiler-artifact' -and $_.target.kind -contains 'bin' -and $_.executable })
        if (-not $binaries.Count) {throw "No binary targets emitted for $triple"}
        foreach ($artifact in $binaries) {
            $path = $artifact.executable
            $actual = Get-ImageMachine $path
            if ($actual -ne $machine) {throw "Unexpected PE machine $actual for $triple in $path"}
            [pscustomobject]@{
                Target = $triple
                Binary = $artifact.target.name
                Machine = '0x{0:X4}' -f $actual
                Tests = if ($BuildOnly) {'skipped'} else {'passed on build host'}
                Path = $path
                SHA256 = (Get-FileHash -LiteralPath $path).Hash
            }
        }
    }
} finally { Pop-Location }
