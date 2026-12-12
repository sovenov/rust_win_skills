# Test the native Win32 fixture in its own process without sending desktop input.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string] $Exe,
    [Parameter(Mandatory)][string] $OutputDirectory
)
$ErrorActionPreference = 'Stop'
$capture = Join-Path $PSScriptRoot '../skills/rust-windows-ui-design/scripts/Save-Window.ps1'
if (-not ('RustSkills.Catalog' -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;
namespace RustSkills {
    public static class Catalog {
        [DllImport("user32.dll")] public static extern IntPtr GetMenu(IntPtr w);
        [DllImport("user32.dll")] public static extern int GetMenuItemCount(IntPtr m);
        [DllImport("user32.dll")] public static extern uint GetMenuState(IntPtr m, uint id, uint by);
        [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr w);
        [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr w, int id);
        [DllImport("user32.dll", CharSet=CharSet.Unicode)]
        public static extern int GetClassName(IntPtr w, StringBuilder name, int length);
        [DllImport("user32.dll", CharSet=CharSet.Unicode)]
        static extern IntPtr SendMessageTimeout(IntPtr w, uint msg, IntPtr wp, IntPtr lp,
            uint flags, uint timeout, out IntPtr result);
        public static long Send(IntPtr w, uint msg, int wp, IntPtr lp) {
            IntPtr result;
            if (w == IntPtr.Zero || SendMessageTimeout(w,msg,(IntPtr)wp,lp,2,3000,out result) == IntPtr.Zero)
                throw new Exception("Native control did not respond");
            return result.ToInt64();
        }
        public static void Query(IntPtr w, string text) {
            var p = Marshal.StringToHGlobalUni(text);
            try {
                if (Send(w, 12, 0, p) == 0) throw new Exception("Cannot set query");
            } finally { Marshal.FreeHGlobal(p); }
        }
        public static void Command(IntPtr w, int id) { Send(w,273,id,IntPtr.Zero); }
        public static long Rows(IntPtr list) { return Send(list,4100,0,IntPtr.Zero); }
    }
}
"@
}
$app = Start-Process -FilePath $Exe -ArgumentList '--offscreen' -WindowStyle Hidden -PassThru
$window = [IntPtr]::Zero
try {
    if (-not $app.WaitForInputIdle(5000)) {throw 'Startup timeout'}
    $app.Refresh()
    $window = $app.MainWindowHandle
    $class = [Text.StringBuilder]::new(80)
    [void][RustSkills.Catalog]::GetClassName($window,$class,$class.Capacity)
    if ($class.ToString() -ne 'RustCatalogWindow') {throw 'Wrong test process'}
    $menu = [RustSkills.Catalog]::GetMenu($window)
    if ([RustSkills.Catalog]::GetMenuItemCount($menu) -ne 6) {throw 'Missing native menus'}
    $edit = [RustSkills.Catalog]::GetDlgItem($window,101)
    $list = [RustSkills.Catalog]::GetDlgItem($window,102)
    $status = [RustSkills.Catalog]::GetDlgItem($window,103)
    if ([RustSkills.Catalog]::Rows($list) -ne 10) {throw 'Initial row count'}
    & $capture -ProcessId $app.Id -OutFile (Join-Path $OutputDirectory 'catalog.png') -IncludeFrame | Out-Null
    [RustSkills.Catalog]::Query($edit,'.PDF')
    if ([RustSkills.Catalog]::Rows($list) -ne 3) {throw 'Filtering failed'}
    [RustSkills.Catalog]::Command($window,208)
    [RustSkills.Catalog]::Command($window,209)
    if ([RustSkills.Catalog]::Send($list,4108,-1,[IntPtr]2) -ne 2) {throw 'Selection lost on reverse'}
    & $capture -ProcessId $app.Id -OutFile (Join-Path $OutputDirectory 'filtered.png') -IncludeFrame | Out-Null
    [RustSkills.Catalog]::Command($window,206)
    if ([RustSkills.Catalog]::IsWindowVisible($status)) {throw 'Status bar still visible'}
    [RustSkills.Catalog]::Query($edit,'xyz')
    if ([RustSkills.Catalog]::Rows($list) -ne 0 -or
        -not ([RustSkills.Catalog]::GetMenuState($menu,208,0) -band 1)) {throw 'Empty state failed'}
    [RustSkills.Catalog]::Command($window,201)
    if ([RustSkills.Catalog]::Rows($list) -ne 10 -or
        ([RustSkills.Catalog]::GetMenuState($menu,208,0) -band 1)) {throw 'Reset failed'}
    [RustSkills.Catalog]::Command($window,202)
    if (-not $app.WaitForExit(3000) -or $app.ExitCode -ne 0) {throw 'Menu exit failed'}
    Write-Output 'Catalog passed: native menu, query, selection, sort, visibility, empty state, reset and exit.'
} finally {
    if (-not $app.HasExited) { $app.Kill(); $app.WaitForExit() }
    $app.Dispose()
}
