# Exercise the real staging script with synthetic VBoxManage output, never a guest.
[CmdletBinding()]
param()
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$stage = Join-Path $PSScriptRoot '../skills/rust-windows-development/scripts/New-VBoxRun.ps1'
$root = New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N')))
function Get-TestVBoxInfo {
    if ($args -join ' ' -ne 'showvminfo fixture --machinereadable') { throw 'Unexpected VBox command' }
    Set-Variable -Name LASTEXITCODE -Value 0 -Scope 1
    'VMState="running"'
    $outputLines
}

function Test-Mapping([string[]]$Kinds, [string]$Failure, [switch]$OmitPath) {
    $outputLines = foreach ($kind in $Kinds) {
        'SharedFolderName{0}Mapping1="stage"' -f $kind
        if (-not $OmitPath) { 'SharedFolderPath{0}Mapping1="{1}"' -f $kind,$root.FullName.Replace('\','\\') }
    }
    $before = @(Get-ChildItem -LiteralPath $root.FullName -Directory).Count
    try {
        $run = & $stage -VM fixture -ShareName stage -Exe $file -VBoxManage Get-TestVBoxInfo
        if ($Failure) {throw 'Unexpected staging success'}
        $inputRecord = Get-Content -Raw -LiteralPath "$($run.Directory)/inputs.json" | ConvertFrom-Json
        if ($inputRecord.SHA256 -ne (Get-FileHash -LiteralPath $file).Hash -or
            -not (Test-Path -LiteralPath "$($run.Directory)/Test-DesktopLaunch.ps1")) {throw 'Invalid payload'}
    } catch {
        if (-not $Failure -or $_.Exception.Message -notmatch $Failure) { throw }
        if (@(Get-ChildItem -LiteralPath $root.FullName -Directory).Count -ne $before) {throw 'Wrote before validation'}
    }
}
try {
    $file = Join-Path $root.FullName 'empty.exe'
    [IO.File]::WriteAllBytes($file, [byte[]](1,2,3))
    foreach ($kind in 'Global','Machine','Transient') { Test-Mapping $kind }
    Test-Mapping @('Machine','Global') 'exactly one'
    Test-Mapping @('Machine','Transient') 'exactly one'
    Test-Mapping @('Global','Transient') 'exactly one'
    Test-Mapping @('Machine','Machine') 'Duplicate'
    Test-Mapping 'Machine' 'Missing share path' -OmitPath
    Test-Mapping 'Unknown' 'exactly one'
    Write-Host '9 isolated VBox mapping cases passed'
} finally {
    $resolved = (Resolve-Path -LiteralPath $root.FullName).ProviderPath
    if ($resolved -eq $root.FullName -and $root.Name -match '^[0-9a-f]{32}$' -and
        $resolved.StartsWith([IO.Path]::GetTempPath(), [StringComparison]::OrdinalIgnoreCase)) {
        Remove-Item -LiteralPath $resolved -Recurse -Force
    }
}
