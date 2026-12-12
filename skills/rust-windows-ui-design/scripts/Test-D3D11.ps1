# Windows PowerShell 5.1 or PowerShell 7 in the interactive test session.
# Briefly create and release each device. No windows, drawing or driver changes.
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not ('RustDesktopProbe.D3D11' -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

namespace RustDesktopProbe {
    public static class D3D11 {
        [DllImport("d3d11.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        private static extern int D3D11CreateDevice(
            IntPtr adapter, uint driverType, IntPtr software, uint flags,
            [In] uint[] levels, uint levelCount, uint sdkVersion,
            out IntPtr device, out uint featureLevel, IntPtr context);

        public static int Check(uint driverType, out uint level) {
            // Include 11_1 explicitly. This test targets Windows 10 or newer.
            uint[] levels = { 0xb100, 0xb000, 0xa100, 0xa000, 0x9300, 0x9200, 0x9100 };
            IntPtr device = IntPtr.Zero;
            try {
                // SDK version 7, no debug layer. No immediate context requested.
                return D3D11CreateDevice(IntPtr.Zero, driverType, IntPtr.Zero, 0,
                    levels, (uint)levels.Length, 7, out device, out level, IntPtr.Zero);
            } finally {
                if (device != IntPtr.Zero) Marshal.Release(device);
            }
        }
    }
}
"@
}

# D3D_DRIVER_TYPE_HARDWARE and D3D_DRIVER_TYPE_WARP are separate requests.
foreach ($driver in 'Hardware','WARP') {
    $kind = if ($driver -eq 'Hardware') {1} else {5}
    [uint32]$level = 0
    $hr = [RustDesktopProbe.D3D11]::Check($kind, [ref]$level)
    [pscustomobject]@{
        Driver = $driver
        ProcessBits = [IntPtr]::Size * 8
        Created = $hr -ge 0
        HResult = '0x{0:X8}' -f $hr
        FeatureLevel = if ($hr -ge 0) { '{0}_{1}' -f ($level -shr 12), (($level -shr 8) -band 15) }
    }
}
