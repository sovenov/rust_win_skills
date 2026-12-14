# Noninteractive build checks for a Windows x64 MSVC runner.
[CmdletBinding()]
param(
    [string]$Python='python',
    [string]$TargetDirectory,
    [switch]$Offline
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$dev=Join-Path $PSScriptRoot '../skills/rust-windows-development'
$ui=Join-Path $PSScriptRoot '../skills/rust-windows-ui-design'
$opts=@{TargetDirectory=$TargetDirectory; Offline=$Offline}
function Invoke-CheckedPython([string[]]$Arguments) {
    & $Python -B @Arguments
    if ($LASTEXITCODE -ne 0) {throw "Failed $($Arguments[0])"}
}
$ordered = Join-Path $dev 'assets/ordered-import.rs'
$sampleDir = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N')))
$orderedTest = Join-Path $sampleDir 'ordered-test.exe'
try {
    & rustfmt --edition 2021 --check $ordered
    if ($LASTEXITCODE) {throw 'Ordered import formatting'}
    & rustc --edition 2021 -D warnings --test $ordered -o $orderedTest
    if ($LASTEXITCODE) {throw 'Ordered import build'}
    & $orderedTest
    if ($LASTEXITCODE) {throw 'Ordered import test'}
} finally {
    if (Test-Path -LiteralPath $orderedTest) {Remove-Item -LiteralPath $orderedTest}
    if (-not (Get-ChildItem -LiteralPath $sampleDir.FullName -Force)) {Remove-Item -LiteralPath $sampleDir.FullName}
}
$starts=@(& "$dev/scripts/Test-RustTargets.ps1" -Project "$dev/assets/windows-starters" @opts)
$demos=@(& "$dev/scripts/Test-RustTargets.ps1" -Project "$ui/assets/transfer-queue" @opts)
$cpu=@(& "$dev/scripts/Test-RustTargets.ps1" -Project "$dev/assets/cpu-dispatch" @opts)
foreach ($arch in 'x86_64','i686') {
    $target="$arch-pc-windows-msvc"
    $samples=@($starts | Where-Object Target -eq $target)
    $gui=@($demos | Where-Object Target -eq $target)
    $bench=@($cpu | Where-Object Target -eq $target)
    if ($samples.Count -ne 3 -or $gui.Count -ne 3 -or $bench.Count -ne 1) {throw "Unexpected binaries for $target"}
    Invoke-CheckedPython (@("$PSScriptRoot/check_starters.py") + $samples.Path)
    Invoke-CheckedPython (@("$PSScriptRoot/check_examples.py") + $gui.Path)
    Invoke-CheckedPython @("$PSScriptRoot/check_dispatch.py",$bench[0].Path,$target)
    Invoke-CheckedPython (@("$dev/scripts/check_imports.py") + $samples.Path + $gui.Path + $bench[0].Path) | Out-Null
    Invoke-CheckedPython (@("$PSScriptRoot/check_runtime.py",$target) + $samples.Path + $gui.Path + $bench[0].Path)
    foreach ($group in @($samples, $gui, $bench)) {
        $directory = Split-Path -Parent $group[0].Path
        Invoke-CheckedPython (@("$dev/scripts/inspect_release.py", "--require-hardening", "--symbols", $directory) + @($group.Path))
    }
    Write-Host "Verified $target"
}
