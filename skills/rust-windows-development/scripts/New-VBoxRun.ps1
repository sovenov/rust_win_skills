# Stage trusted GUI binaries on a preexisting share. Never start or restore a VM.
[CmdletBinding()]
param(
    # Exact registered name of the dedicated guest.
    [Parameter(Mandatory)][string] $VM,
    # Name of its writable VirtualBox shared folder.
    [Parameter(Mandatory)][ValidatePattern('^[a-zA-Z0-9_-]+$')][string] $ShareName,
    # Only these self-contained executables will be tested.
    [Parameter(Mandatory)][string[]] $Exe,
    [string] $VBoxManage = "$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe"
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$info = & $VBoxManage showvminfo $VM --machinereadable
if ($LASTEXITCODE -ne 0 -or $info -notcontains 'VMState="running"') { throw 'Expected a running test VM.' }
$keys = @{}
foreach ($line in $info) {
    if ($line -match '^(SharedFolder(?:Name|Path)(?:Global|Machine|Transient)Mapping\d+)="(.*)"$') {
        if ($keys.ContainsKey($Matches[1])) { throw 'Duplicate shared folder property.' }
        $keys[$Matches[1]] = $Matches[2].Replace('\\','\')
    }
}
$shares = @($keys.Keys | Where-Object { $_ -like 'SharedFolderName*' -and $keys[$_] -ceq $ShareName })
if ($shares.Count -ne 1) { throw 'Need exactly one matching VirtualBox share.' }
$pathKey = $shares[0].Replace('Name','Path')
if (-not $keys.ContainsKey($pathKey) -or -not $keys[$pathKey]) {throw 'Missing share path.'}
$root = Get-Item -LiteralPath $keys[$pathKey]
if (-not $root.PSIsContainer -or $root.PSProvider.Name -ne 'FileSystem') {throw 'Invalid share path.'}
$inputs = @($Exe | ForEach-Object { Get-Item -LiteralPath $_ })
$seen = @{}
foreach ($file in $inputs) {
    if ($file.PSIsContainer -or $file.Name -notmatch '^[a-z0-9_-]+\.exe$' -or $seen.ContainsKey($file.Name)) {
        throw 'Use unique, simple executable names, for example app-x86.exe and app-x64.exe.'
    }
    $seen[$file.Name] = $true
}
$tag = 'rust-' + [guid]::NewGuid().ToString('N').Substring(0,10)
$dir = New-Item -ItemType Directory -Path (Join-Path $root.FullName $tag)
$entries = foreach ($file in $inputs) {
    $hash = (Get-FileHash -LiteralPath $file.FullName).Hash
    $copy = Copy-Item -LiteralPath $file.FullName -Destination $dir.FullName -PassThru
    if ((Get-FileHash -LiteralPath $copy.FullName).Hash -ne $hash) {throw 'Copy verification failed.'}
    [pscustomobject]@{Name=$file.Name; SHA256=$hash}
}
Copy-Item -LiteralPath "$PSScriptRoot/Test-DesktopLaunch.ps1" -Destination $dir.FullName
ConvertTo-Json -InputObject @($entries) | Set-Content -LiteralPath "$($dir.FullName)\inputs.json" -Encoding ASCII
[pscustomobject]@{
    Directory = $dir.FullName
    GuestScript = "\\VBOXSVR\$ShareName\$tag\Test-DesktopLaunch.ps1"
    Results = Join-Path $dir.FullName 'results.json'
}
