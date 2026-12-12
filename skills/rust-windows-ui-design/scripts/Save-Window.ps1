# Capture one test window. No desktop or clipboard fallback.
[CmdletBinding()]
param(
    # PID must own the selected window.
    [Parameter(Mandatory)][ValidateRange(1,2147483647)][int] $ProcessId,
    # Use a fresh output path with an existing parent directory.
    [Parameter(Mandatory)][string] $OutFile,
    # Explicit HWND for a particular dialog or offscreen test fixture.
    [long] $WindowHandle = 0,
    # Include the standard caption and native menu bar.
    [switch] $IncludeFrame
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
if (-not ('RustSkills.Capture' -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
namespace RustSkills {
    public static class Capture {
        [StructLayout(LayoutKind.Sequential)]
        public struct Rect { public int Left, Top, Right, Bottom; }
        [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr w, out uint pid);
        [DllImport("user32.dll")] public static extern bool GetClientRect(IntPtr w, out Rect r);
        [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr w, out Rect r);
        [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr w, IntPtr dc, uint flags);
        [DllImport("user32.dll")] public static extern bool IsHungAppWindow(IntPtr w);
        [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr mode);
    }
}
"@
}
$path = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutFile)
if ([IO.Path]::GetExtension($path) -ne '.png') { throw 'Specify a new .png file.' }
$window = [IntPtr]$WindowHandle
if ($window -eq [IntPtr]::Zero) {
    $app = Get-Process -Id $ProcessId
    try { $window = $app.MainWindowHandle } finally { $app.Dispose() }
}
[uint32]$owner = 0
$thread = [RustSkills.Capture]::GetWindowThreadProcessId($window, [ref]$owner)
if (-not $thread -or $owner -ne $ProcessId) { throw 'No matching test window for this PID.' }
if ([RustSkills.Capture]::IsHungAppWindow($window)) { throw 'Window is not responding.' }

# On build 14393, -3 requests per-monitor v1 for this thread only.
$prior = [RustSkills.Capture]::SetThreadDpiAwarenessContext([IntPtr](-3))
if ($prior -eq [IntPtr]::Zero) { throw 'Cannot set the capture thread DPI awareness.' }
try {
    $r = New-Object 'RustSkills.Capture+Rect'
    $flags = 1
    if ($IncludeFrame) {
        $ok = [RustSkills.Capture]::GetWindowRect($window, [ref]$r)
        $r.Right -= $r.Left
        $r.Bottom -= $r.Top
        $flags = 0
    } else {
        $ok = [RustSkills.Capture]::GetClientRect($window, [ref]$r)
    }
    if (-not $ok -or $r.Right -le 0 -or $r.Bottom -le 0) { throw 'Cannot determine capture area.' }
    $bitmap = [Drawing.Bitmap]::new($r.Right, $r.Bottom, [Drawing.Imaging.PixelFormat]::Format24bppRgb)
    try {
        $graphics = [Drawing.Graphics]::FromImage($bitmap)
        try {
            $dc = $graphics.GetHdc()
            try {
                if (-not [RustSkills.Capture]::PrintWindow($window, $dc, $flags)) {
                    throw 'PrintWindow failed. Use an app-provided frame capture.'
                }
            } finally { $graphics.ReleaseHdc($dc) }
        } finally { $graphics.Dispose() }
        $first = $bitmap.GetPixel(0, 0).ToArgb()
        $varied = $false
        for ($y = 0; $y -lt $r.Bottom -and -not $varied; $y += [Math]::Max(1,[int]($r.Bottom / 80))) {
            for ($x = 0; $x -lt $r.Right; $x += [Math]::Max(1,[int]($r.Right / 80))) {
                if ($bitmap.GetPixel($x, $y).ToArgb() -ne $first) { $varied = $true; break }
            }
        }
        if (-not $varied) { throw 'Capture appears blank. Verify with another capture method.' }
        $stream = [IO.File]::Open($path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
        try { $bitmap.Save($stream, [Drawing.Imaging.ImageFormat]::Png) }
        finally { $stream.Dispose() }
    } finally { $bitmap.Dispose() }
} finally {
    [void][RustSkills.Capture]::SetThreadDpiAwarenessContext($prior)
}
Get-Item -LiteralPath $path
