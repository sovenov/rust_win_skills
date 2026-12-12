# Run only inside a disposable, trusted test session, after reviewing inputs.json.
# Requires GUI executables that start a main window and close without prompts.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateRange(1,999999)][int] $ExpectedBuild,
    [ValidateRange(2,60)][int] $TimeoutSeconds = 10
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$os = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
if ([int]$os.CurrentBuildNumber -ne $ExpectedBuild) {throw 'Wrong Windows build.'}
$report = Join-Path $PSScriptRoot 'results.json'
if (Test-Path -LiteralPath $report) {throw 'Use a fresh run directory.'}
$parsed = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'inputs.json') -Raw | ConvertFrom-Json
$cases = @($parsed)
if (-not $cases.Count) {throw 'No cases specified.'}
if (-not ('RustSkills.Guest' -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
namespace RustSkills {
    public static class Guest {
        [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr hwnd);
    }
}
"@
}
$results = foreach ($case in $cases) {
    if ($case.Name -notmatch '^[a-z0-9_-]+\.exe$') {throw 'Invalid executable name.'}
    $path = Join-Path $PSScriptRoot $case.Name
    if ((Get-FileHash -LiteralPath $path).Hash -ne $case.SHA256) {throw 'Binary changed since staging.'}
    $app = $null
    $dpi = 0
    $outcome = 'closed'
    try {
        # These are interactive GUI applications under test. Do not hide their windows.
        $app = Start-Process -FilePath $path -WorkingDirectory $PSScriptRoot -PassThru
        $timer = [Diagnostics.Stopwatch]::StartNew()
        do {
            Start-Sleep -Milliseconds 150
            $app.Refresh()
            if ($app.HasExited) {throw 'Exited before showing a window.'}
        } until ($app.MainWindowHandle -ne [IntPtr]::Zero -or $timer.Elapsed.TotalSeconds -ge $TimeoutSeconds)
        if ($app.MainWindowHandle -eq [IntPtr]::Zero -or -not $app.Responding) {throw 'Missing or hung window.'}
        $dpi = [RustSkills.Guest]::GetDpiForWindow($app.MainWindowHandle)
        if (-not $dpi) {throw 'Invalid window DPI.'}
        if (-not $app.CloseMainWindow() -or -not $app.WaitForExit(1000*$TimeoutSeconds)) {throw 'Close failed.'}
        if ($app.ExitCode -ne 0) {throw "Exit code $($app.ExitCode)"}
    } catch {
        $outcome = $_.Exception.Message
    } finally {
        # Leave unexpected prompts for inspection. Never kill an unverified instance.
        if ($null -ne $app) { $app.Dispose() }
    }
    [pscustomobject]@{Name=$case.Name; SHA256=$case.SHA256; Build="$($os.CurrentBuildNumber).$($os.UBR)"
        OS64=[Environment]::Is64BitOperatingSystem; WindowDpi=$dpi; Outcome=$outcome}
}
ConvertTo-Json -InputObject @($results) | Out-File -LiteralPath $report -NoClobber -Encoding utf8
$results
if ($results | Where-Object Outcome -ne 'closed') { throw 'One or more GUI checks failed. Inspect results.json.' }
