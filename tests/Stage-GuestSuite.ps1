# Package the 14 trusted local EXEs and a .NET Framework guest check.
# Does not start or modify a VM. Transfer only the returned folder.
[CmdletBinding()]
param(
    # Cargo target root passed to Test-Build.ps1 or Test-Windows.ps1.
    [Parameter(Mandatory)][string]$TargetDirectory,
    # Existing staging parent. A new child is created on every run.
    [Parameter(Mandatory)][string]$OutputRoot
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$compiler=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (-not (Test-Path -LiteralPath $compiler -PathType Leaf)) {throw 'Missing .NET Framework compiler'}
$target=(Resolve-Path -LiteralPath $TargetDirectory).ProviderPath
$parent=(Resolve-Path -LiteralPath $OutputRoot).ProviderPath
$out=New-Item -ItemType Directory -Path (Join-Path $parent ('rust-' + [guid]::NewGuid().ToString('N')))
foreach ($arch in 'x64','x86') {
    $triple=if ($arch -eq 'x64') {'x86_64-pc-windows-msvc'} else {'i686-pc-windows-msvc'}
    foreach ($name in 'desktop','tray','console','cpu-dispatch','catalog','style-lab','transfer-queue') {
        $src=Join-Path $target "$triple/release/$name.exe"
        $file=Join-Path $out.FullName "$name-$arch.exe"
        $hash=(Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash
        Copy-Item -LiteralPath $src -Destination $file
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $hash) {throw "Copy mismatch for $name"}
        $hash | Set-Content -LiteralPath "$file.sha256" -Encoding Ascii
    }
}
& $compiler /nologo /target:winexe "/out:$out\GuestSuite.exe" "$PSScriptRoot\GuestSuite.cs"
if ($LASTEXITCODE -ne 0) {throw 'Guest check compilation failed'}
$out.FullName
