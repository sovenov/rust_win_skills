# Observe one existing process. Never starts, suspends or closes the application.
[CmdletBinding()]
param(
    # PID from a test process the caller controls.
    [Parameter(Mandatory)][ValidateRange(1,2147483647)][int] $ProcessId,
    # Number of intervals after the first observation.
    [ValidateRange(1,3600)][int] $Samples = 10,
    # Delay between observations. CPU uses actual elapsed time.
    [ValidateRange(100,60000)][int] $IntervalMs = 1000
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not ('RustSkills.GuiCounters' -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
namespace RustSkills {
    public static class GuiCounters {
        [DllImport("user32.dll", SetLastError = true)]
        public static extern uint GetGuiResources(IntPtr process, uint flag);
    }
}
"@
}

$process = Get-Process -Id $ProcessId
try {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $previous = $null
    for ($i = 0; $i -le $Samples; $i++) {
        if ($i) { Start-Sleep -Milliseconds $IntervalMs }
        $process.Refresh()
        if ($process.HasExited) { throw "Process $ProcessId exited during measurement." }
        $cpu = $process.TotalProcessorTime.TotalMilliseconds
        $now = $timer.Elapsed.TotalMilliseconds
        $percent = $null
        if ($null -ne $previous -and $now -gt $previous.Time) {
            $percent = [math]::Round(100 * ($cpu - $previous.Cpu) / ($now - $previous.Time), 3)
        }
        $previous = @{ Time = $now; Cpu = $cpu }
        [pscustomobject]@{
            ProcessId = $ProcessId
            ElapsedMs = [math]::Round($now)
            CpuMs = [math]::Round($cpu, 3)
            CpuPctOneCore = $percent
            PrivateBytes = $process.PrivateMemorySize64
            WorkingSetBytes = $process.WorkingSet64
            Handles = $process.HandleCount
            GdiObjects = [RustSkills.GuiCounters]::GetGuiResources($process.Handle, 0)
            UserObjects = [RustSkills.GuiCounters]::GetGuiResources($process.Handle, 1)
        }
    }
} finally {
    $process.Dispose()
}
