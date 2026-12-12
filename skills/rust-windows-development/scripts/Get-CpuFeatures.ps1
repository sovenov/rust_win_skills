# Inspect one release bin in a trusted project. Cargo may run build scripts,
# proc macros and build dependencies. The requested application is not launched.
[CmdletBinding()]
param(
    # Working directory used to discover the same Cargo configuration as the build.
    [string] $Project = '.',
    # Name of the Cargo binary target, without .exe.
    [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string] $Binary,
    # Select the Windows MSVC target independently of the build host.
    [ValidateSet('x64','x86')][string] $Architecture = 'x64',
    # Optional workspace member, Cargo features and cache settings.
    [string] $Package,
    [string] $Features,
    [switch] $NoDefaultFeatures,
    [switch] $Offline,
    [string] $TargetDirectory,
    # Optional CI policy for builds intended to keep rustc's default CPU features.
    [switch] $FailOnChange
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Read-RustTargetFeatures([string[]]$Lines) {
    $features = @(foreach ($line in $Lines) {
        if ($line -cmatch '^target_feature="([^"]+)"$') { $Matches[1] }
    })
    if (-not $features.Count) { throw 'No target CPU features reported by rustc' }
    # CRT linkage is worth reporting separately. It is not a CPU instruction.
    $features | Where-Object { $_ -ne 'crt-static' } | Sort-Object -Unique
}

$target = if ($Architecture -eq 'x64') {'x86_64-pc-windows-msvc'} else {'i686-pc-windows-msvc'}
$options = @('rustc','--locked','--release','--target',$target,'--bin',$Binary)
if ($Package) { $options += @('--package',$Package) }
if ($Features) { $options += @('--features',$Features) }
if ($NoDefaultFeatures) { $options += '--no-default-features' }
if ($Offline) { $options += '--offline' }
if ($TargetDirectory) {
    $options += @('--target-dir',$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($TargetDirectory))
}
$options += @('--','--print','cfg')
Push-Location -LiteralPath $Project
try {
    $defaults = & rustc --print cfg --target $target
    if ($LASTEXITCODE -ne 0) { throw "Cannot inspect rustc defaults for $target" }
    $actual = & cargo @options
    if ($LASTEXITCODE -ne 0) { throw "Cannot inspect $Binary for $target" }
    $base = @(Read-RustTargetFeatures $defaults)
    $effective = @(Read-RustTargetFeatures $actual)
    $extra = @($effective | Where-Object { $_ -notin $base })
    $removed = @($base | Where-Object { $_ -notin $effective })
    [pscustomobject]@{
        Target = $target
        Binary = $Binary
        RustcDefaults = $base
        BinaryTargetFeatures = $effective
        Added = $extra
        Removed = $removed
        StaticCRT = $actual -contains 'target_feature="crt-static"'
    }
    if ($FailOnChange -and ($extra.Count -or $removed.Count)) {
        throw "Review CPU features for $Binary ($target). Added [$extra], removed [$removed]."
    }
} finally { Pop-Location }
