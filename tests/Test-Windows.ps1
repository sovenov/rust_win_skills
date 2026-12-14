# Local regression checks for trusted examples on a Windows desktop.
# Does not start VMs, run an installer or change the installed skills.
[CmdletBinding()]
param(
    # Python 3.10+ with PyYAML, Pillow and pefile in the testing environment.
    [string]$Python = 'python',
    # Select one target if only one linker and Rust target are available.
    [ValidateSet('x64','x86')][string[]]$Architecture = @('x64','x86'),
    # Allow cached dependencies only.
    [switch]$Offline,
    # Leave empty to respect Cargo's normal target directory.
    [string]$TargetDirectory,
    # Store captures, metrics and inventories outside the skill packages.
    [string]$OutputRoot = (Join-Path $PSScriptRoot '../artifacts')
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$dev = Join-Path $PSScriptRoot '../skills/rust-windows-development'
$ui = Join-Path $PSScriptRoot '../skills/rust-windows-ui-design'
$demo = Join-Path $ui 'assets/transfer-queue'
$run = New-Item -ItemType Directory -Path (Join-Path $OutputRoot ([guid]::NewGuid().ToString('N')))
Write-Host "Local artifacts: $($run.FullName)"
& $Python -B -m unittest discover -s $PSScriptRoot -v
if ($LASTEXITCODE -ne 0) {throw 'Package tests failed'}
& $Python -B "$ui/scripts/check_contrast.py" "$demo/palette.json"
if ($LASTEXITCODE -ne 0) {throw 'Contrast audit failed'}
& "$PSScriptRoot/Test-VBoxMappings.ps1"
$starters = @(& "$dev/scripts/Test-RustTargets.ps1" -Project "$dev/assets/windows-starters" -Architecture $Architecture -Offline:$Offline -TargetDirectory $TargetDirectory)
$devices = @(& "$ui/scripts/Test-D3D11.ps1")
if (($devices.Driver -join ',') -ne 'Hardware,WARP') {throw 'Missing D3D11 probe result'}
foreach ($device in $devices) {
    if ($device.HResult -notmatch '^0x[0-9A-F]{8}$' -or
        $device.Created -ne ($device.HResult -eq '0x00000000') -or
        $device.Created -ne [bool]$device.FeatureLevel -or $device.ProcessBits -ne [IntPtr]::Size * 8) {
        throw "Inconsistent D3D11 result for $($device.Driver)"
    }
}
$devices | ConvertTo-Json | Set-Content -LiteralPath "$run/d3d11.json" -Encoding UTF8
$cpu = @(& "$dev/scripts/Test-RustTargets.ps1" -Project "$dev/assets/cpu-dispatch" -Architecture $Architecture -Offline:$Offline -TargetDirectory $TargetDirectory)
$cpu | ConvertTo-Json | Set-Content -LiteralPath "$run/cpu-build.json" -Encoding UTF8
$items = @(& "$dev/scripts/Test-RustTargets.ps1" -Project $demo -Architecture $Architecture -Offline:$Offline -TargetDirectory $TargetDirectory)
$csvOptions = if ($PSVersionTable.PSVersion.Major -lt 6) { @{NoTypeInformation = $true} } else { @{} }
$items | ConvertTo-Json | Set-Content -LiteralPath "$run/build.json" -Encoding UTF8
foreach ($target in ($Architecture | Select-Object -Unique)) {
    $arch = if ($target -eq 'x64') {'x86_64'} else {'i686'}
    $folder = New-Item -ItemType Directory -Path "$run/$target"
    $features = & "$dev/scripts/Get-CpuFeatures.ps1" -Project $demo -Binary catalog -Architecture $target -Offline:$Offline -TargetDirectory $TargetDirectory -FailOnChange
    if ($features.Target -ne "$arch-pc-windows-msvc" -or 'sse2' -notin $features.BinaryTargetFeatures) {
        throw "Unexpected compiler target for $target"
    }
    $features | ConvertTo-Json | Set-Content -LiteralPath "$folder/cpu-features.json" -Encoding UTF8
    $samples = @($starters | Where-Object Target -eq "$arch-pc-windows-msvc")
    & $Python -B "$PSScriptRoot/check_starters.py" $samples.Path
    if ($LASTEXITCODE -ne 0) {throw "Starter checks failed for $target"}
    $example = @($cpu | Where-Object Target -eq "$arch-pc-windows-msvc")
    if ($example.Count -ne 1 -or $example[0].Binary -ne 'cpu-dispatch' -or
        (Get-FileHash -LiteralPath $example[0].Path).Hash -ne $example[0].SHA256) {
        throw "Unexpected CPU example for $target"
    }
    & $Python -B "$PSScriptRoot/check_dispatch.py" $example[0].Path $example[0].Target |
        Set-Content -LiteralPath "$folder/cpu.json" -Encoding UTF8
    if ($LASTEXITCODE -ne 0) {throw "CPU dispatch test failed for $target"}
    & $Python -B "$dev/scripts/check_imports.py" $example[0].Path |
        Set-Content -LiteralPath "$folder/cpu-imports.txt" -Encoding UTF8
    if ($LASTEXITCODE -ne 0) {throw "CPU import inventory failed for $target"}
    $results = @($items | Where-Object Target -eq "$arch-pc-windows-msvc")
    if (($results.Binary | Sort-Object) -join ',' -ne 'catalog,style-lab,transfer-queue') {
        throw "Expected catalog, style lab and queue for $target"
    }
    & $Python -B "$PSScriptRoot/check_examples.py" $results.Path
    if ($LASTEXITCODE -ne 0) {throw "Invalid linked image for $target"}
    foreach ($item in $results) {
        if ((Get-FileHash -LiteralPath $item.Path).Hash -ne $item.SHA256) {throw 'Artifact changed'}
        & $Python -B "$dev/scripts/check_imports.py" $item.Path |
            Set-Content -LiteralPath "$folder/$($item.Binary)-imports.txt" -Encoding UTF8
        if ($LASTEXITCODE -ne 0) {throw "Cannot inventory $($item.Path)"}
        if ($item.Binary -eq 'catalog') {
            & "$PSScriptRoot/Test-Catalog.ps1" -Exe $item.Path -OutputDirectory $folder.FullName
        } elseif ($item.Binary -eq 'style-lab') {
            & "$PSScriptRoot/Test-Demo.ps1" -Exe $item.Path -OutputDirectory $folder.FullName -StyleLab
        } else {
            & "$PSScriptRoot/Test-Demo.ps1" -Exe $item.Path -OutputDirectory $folder.FullName |
                Export-Csv -Path "$folder/process.csv" @csvOptions -NoClobber
            $a11y = New-Item -ItemType Directory -Path "$folder/accessibility"
            & powershell.exe -NoProfile -File "$PSScriptRoot/Test-Accessibility.ps1" -Exe $item.Path -OutputDirectory $a11y.FullName
            if ($LASTEXITCODE -ne 0) {throw "Accessibility checks failed for $target"}
        }
    }
    if (@(Get-ChildItem -LiteralPath $folder.FullName -Filter '*.png').Count -ne 36) {throw "Missing captures for $target"}
    Write-Host "Passed: $target"
}
