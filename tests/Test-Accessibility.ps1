# Windows PowerShell 5.1 with .NET Framework UI Automation. No system theme changes.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Exe, [Parameter(Mandatory)][string]$OutputDirectory)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Drawing,Accessibility
Add-Type -ReferencedAssemblies 'Accessibility.dll' -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class QueueTest {
    [DllImport("oleacc.dll")] static extern int AccessibleObjectFromWindow(
        IntPtr w, uint objectId, ref Guid iid, [MarshalAs(UnmanagedType.Interface)] out Accessibility.IAccessible accessible);
    public static int Role(IntPtr w) {
        Guid iid = typeof(Accessibility.IAccessible).GUID;
        Accessibility.IAccessible accessible;
        Marshal.ThrowExceptionForHR(AccessibleObjectFromWindow(w, 0xFFFFFFFC, ref iid, out accessible));
        return Convert.ToInt32(accessible.get_accRole(0));
    }
    [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr window, int id);
    [DllImport("user32.dll")] public static extern IntPtr SendMessageTimeoutW(
        IntPtr w, uint msg, UIntPtr wp, IntPtr lp, uint flags, uint timeout, out UIntPtr result);
    [DllImport("user32.dll")] public static extern uint GetGuiResources(IntPtr process, uint flags);
}
'@
function Get-QueueElement([int]$Id) {
    $control = [QueueTest]::GetDlgItem($window,$Id)
    if ($control -eq [IntPtr]::Zero) { throw "Missing control $Id" }
    $root=[System.Windows.Automation.AutomationElement]::FromHandle($window)
    $children=$root.FindAll([System.Windows.Automation.TreeScope]::Children,[System.Windows.Automation.Condition]::TrueCondition)
    foreach ($element in $children) {
        if ($element.Current.NativeWindowHandle -eq $control.ToInt32()) {return $element}
    }
    throw "Missing automation element $Id"
}
function Send-QueueCommand([int]$Id,[int]$Source) {
    $control = [QueueTest]::GetDlgItem($window,$Source)
    $result = [UIntPtr]::Zero
    if ([QueueTest]::SendMessageTimeoutW($window,273,[UIntPtr]::new([uint32]$Id),$control,2,2000,[ref]$result) -eq [IntPtr]::Zero) {
        throw 'Command timeout'
    }
}
$app = Start-Process -FilePath $Exe -ArgumentList '--offscreen','--compact','--contrast-preview' -WindowStyle Hidden -PassThru
try {
    if (-not $app.WaitForInputIdle(5000)) {throw 'Missing message pump'}
    $app.Refresh()
    $window=$app.MainWindowHandle
    if ($window -eq [IntPtr]::Zero) {throw 'Missing test window'}
    $expected = @('Transfers, Sending to Archive, 64%, 3 files, 120 MB',
        'Field notes.pdf, 24 MB, Complete','Studio takes.wav, 80 MB, Sending','Contact sheet.zip, 16 MB, Waiting')
    for ($i=0; $i -lt $expected.Count; $i++) {
        $row = (Get-QueueElement (201+$i)).Current
        # UIA proxy types vary by client. Check the actual MSAA ROLE_SYSTEM_STATICTEXT as well.
        $role = [QueueTest]::Role([QueueTest]::GetDlgItem($window,201+$i))
        if ($row.Name -ne $expected[$i] -or $role -ne 0x29 -or
            $row.BoundingRectangle.Width -le 0) {throw "Row $i inaccessible: $role $($row.Name), $($row.ControlType.ProgrammaticName) $($row.BoundingRectangle) $($row.ClassName) $($row.FrameworkId) $($row.AutomationId)"}
    }
    $theme = (Get-QueueElement 102).Current
    if ($theme.IsEnabled -or $theme.Name -ne 'System') {throw 'Theme overrides system preference'}
    Send-QueueCommand 101 102
    if ((Get-QueueElement 101).Current.Name -ne 'Pause') {throw 'Accepted mismatched command source'}
    Send-QueueCommand 101 101
    if ((Get-QueueElement 101).Current.Name -ne 'Resume' -or
        (Get-QueueElement 203).Current.Name -ne 'Studio takes.wav, 80 MB, Paused' -or
        (Get-QueueElement 201).Current.Name -notlike 'Transfers, Paused*') {throw 'Inconsistent accessible state'}
    $capture=Join-Path $PSScriptRoot '../skills/rust-windows-ui-design/scripts/Save-Window.ps1'
    $png=Join-Path $OutputDirectory 'system-colors.png'
    & $capture -ProcessId $app.Id -WindowHandle $window.ToInt64() -OutFile $png | Out-Null
    $img=[Drawing.Bitmap]::new($png)
    try {
        if ($img.GetPixel(1,1).ToArgb() -ne [Drawing.SystemColors]::Window.ToArgb()) {throw 'Unexpected system background'}
    } finally { $img.Dispose() }
    # Sample after the last queued repaint. Avoid counting transient DCs and bitmaps.
    Start-Sleep -Milliseconds 100
    $before=[QueueTest]::GetGuiResources($app.Handle,0)
    for ($i=0; $i -lt 100; $i++) { Send-QueueCommand 101 101 }
    Start-Sleep -Milliseconds 100
    $after=[QueueTest]::GetGuiResources($app.Handle,0)
    if ($before -eq 0 -or $after -eq 0 -or $after -gt $before+3) {throw "Unexpected GDI count $before to $after"}
    Write-Host "UI Automation text and state, system palette and GDI handles passed ($before to $after)"
    if (-not $app.CloseMainWindow() -or -not $app.WaitForExit(3000) -or $app.ExitCode -ne 0) {throw 'Shutdown failed'}
} finally {
    if (-not $app.HasExited) { $app.Kill(); $app.WaitForExit() }
    $app.Dispose()
}
