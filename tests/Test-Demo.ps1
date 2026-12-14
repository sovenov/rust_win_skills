# Exercise only the offscreen, synthetic transfer queue fixture. No desktop input.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string] $Exe,
    [Parameter(Mandatory)][string] $OutputDirectory,
    [switch] $StyleLab
)
$ErrorActionPreference = 'Stop'
$ui = Join-Path $PSScriptRoot '../skills/rust-windows-ui-design'
$dev = Join-Path $PSScriptRoot '../skills/rust-windows-development'
if (-not ('RustSkills.Fixture' -as [type])) {
    Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;
namespace RustSkills {
    public static class Fixture {
        private delegate bool Callback(IntPtr w, IntPtr data);
        [DllImport("user32.dll")] static extern bool EnumWindows(Callback cb, IntPtr data);
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w, out uint pid);
        [DllImport("user32.dll", CharSet=CharSet.Unicode)]
        static extern int GetClassName(IntPtr w, StringBuilder text, int length);
        [DllImport("user32.dll")] public static extern IntPtr GetDlgItem(IntPtr w, int id);
        [DllImport("user32.dll", CharSet=CharSet.Unicode)]
        public static extern IntPtr SendMessageTimeout(IntPtr w, uint msg, UIntPtr wp,
            IntPtr lp, uint flags, uint timeout, out UIntPtr result);
        [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr w, uint msg, IntPtr wp, IntPtr lp);
        [DllImport("user32.dll")] public static extern uint GetDpiForWindow(IntPtr w);
        [StructLayout(LayoutKind.Sequential)] struct Rect { public int Left, Top, Right, Bottom; }
        [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr w, out Rect r);
        [DllImport("user32.dll")] static extern int MapWindowPoints(IntPtr from, IntPtr to, ref Rect r, uint n);
        [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr mode);
        public static int[] Bounds(IntPtr w, int id) {
            IntPtr previous = SetThreadDpiAwarenessContext(new IntPtr(-3));
            if (previous == IntPtr.Zero) throw new Exception("Thread DPI mode unavailable");
            try {
                Rect r;
                if (!GetWindowRect(GetDlgItem(w,id),out r)) throw new Exception("Missing child");
                MapWindowPoints(IntPtr.Zero,w,ref r,2);
                return new int[] {r.Left, r.Top, r.Right-r.Left, r.Bottom-r.Top};
            } finally { SetThreadDpiAwarenessContext(previous); }
        }
        public static IntPtr Find(int pid) {
            IntPtr handle = IntPtr.Zero;
            EnumWindows(delegate(IntPtr w, IntPtr unused) {
                uint owner;
                GetWindowThreadProcessId(w, out owner);
                if(owner != pid) return true;
                var s = new StringBuilder(64);
                GetClassName(w, s, s.Capacity);
                if (s.ToString() != "TransferQueueExample") return true;
                handle = w;
                return false;
            }, IntPtr.Zero);
            return handle;
        }
        [DllImport("user32.dll")] static extern IntPtr GetMenu(IntPtr hwnd);
        [DllImport("user32.dll")] static extern IntPtr GetSubMenu(IntPtr menu,int index);
        [DllImport("user32.dll")] static extern int GetMenuItemCount(IntPtr menu);
        [DllImport("user32.dll")] static extern uint GetMenuState(IntPtr menu,uint id,uint flags);
        public static void Choose(IntPtr w, int index, int count) {
            var menu = GetSubMenu(GetMenu(w),0);
            if (menu == IntPtr.Zero || GetMenuItemCount(menu)!=count) throw new Exception("Unexpected native profile menu");
            UIntPtr result;
            if (SendMessageTimeout(w,273,(UIntPtr)(400+index),IntPtr.Zero,2,2000,out result)==IntPtr.Zero)
                throw new Exception("Style command failed");
            for (int i=0; i<count; i++) {
                uint state=GetMenuState(menu,(uint)i,0x400);
                if(state==uint.MaxValue || ((state&8)!=0)!=(i==index)) throw new Exception("Wrong profile selection");
            }
        }
        [DllImport("user32.dll", EntryPoint="SendMessageTimeoutW", CharSet=CharSet.Unicode)]
        static extern IntPtr ReadCaption(IntPtr w, uint msg, UIntPtr wp, StringBuilder lp,
            uint flags, uint timeout, out UIntPtr result);
        static string Caption(IntPtr child) {
            UIntPtr result;
            var text = new StringBuilder(64);
            if (ReadCaption(child,13,(UIntPtr)64,text,2,2000,out result)==IntPtr.Zero || text.Length==0)
                throw new Exception("Cannot read button caption");
            return text.ToString();
        }
        public static void Click(IntPtr w, int id) {
            UIntPtr result;
            IntPtr child = GetDlgItem(w, id);
            if (child == IntPtr.Zero) throw new Exception("Missing button");
            // Inactive windows can ignore BM_CLICK. Only retry a verified no-op.
            // Each synchronous action in this fixture must change its own caption.
            var before = Caption(child);
            for (int attempt=0; attempt<3; attempt++) {
                if (SendMessageTimeout(child,0xF5,UIntPtr.Zero,IntPtr.Zero,2,2000,out result)==IntPtr.Zero)
                    throw new Exception("Button timeout");
                if (Caption(child)!=before) return;
            }
            throw new Exception("Button did not change state: "+before);
        }
    }
}
"@
}

# PrintWindow can omit a freshly repainted child. Keep any failed frames for diagnosis.
function Save-QueueFrame([string]$Path, [object]$Metrics, [object]$Colors) {
    $root = (Resolve-Path -LiteralPath $OutputDirectory).Path
    $out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
    if ([IO.Path]::GetDirectoryName($out) -ne $root -or (Test-Path -LiteralPath $out)) {throw 'Use a fresh capture path'}
    $dpi = [RustSkills.Fixture]::GetDpiForWindow($window)
    $scale = $dpi / 96
    for ($attempt=1; $attempt -le 3; $attempt++) {
        Start-Sleep -Milliseconds (45*$attempt)
        & "$ui/scripts/Save-Window.ps1" -ProcessId $app.Id -WindowHandle $window.ToInt64() -OutFile $out | Out-Null
        $bitmap = [Drawing.Bitmap]::new($out)
        try {
            # Sample both buttons inside the inset focus ring, clear of their text.
            $x = $bitmap.Width - [math]::Round(($Metrics.margin + 86) * $scale)
            $points = @(
                @{Y=$bitmap.Height - [math]::Round((24 + $Metrics.control - 7) * $scale); Color=$Colors.accent},
                @{Y=[math]::Round((41 - [math]::Floor($Metrics.control / 2) + 7) * $scale); Color=$Colors.tint}
            )
            $bad = $false
            foreach ($point in $points) {
                $expected = [Drawing.ColorTranslator]::FromHtml($point.Color)
                $pixel = $bitmap.GetPixel($x,$point.Y)
                foreach ($channel in 'R','G','B') {
                    # Capture can round one color channel by a step.
                    if ([math]::Abs([int]$pixel.$channel - [int]$expected.$channel) -gt 2) { $bad = $true }
                }
            }
        } finally { $bitmap.Dispose() }
        if (-not $bad) {return}
        if ($attempt -eq 3) {throw "Missing or incorrect button in $out after three captures"}
        $failed = Join-Path $root ("incomplete-" + [guid]::NewGuid().ToString("N"))
        $dir = New-Item -ItemType Directory -Path $failed
        Move-Item -LiteralPath $out -Destination $dir.FullName
        Write-Warning "Incomplete child render. Retained frame in $failed"
    }
}

if ($StyleLab) {
    $data = Get-Content "$ui/assets/transfer-queue/profiles.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    $app = Start-Process -FilePath $Exe -ArgumentList '--offscreen','--style=xp','--paused' -WindowStyle Hidden -PassThru
    try {
        if (-not $app.WaitForInputIdle(5000)) { throw 'Style lab startup timeout' }
        $window = [RustSkills.Fixture]::Find($app.Id)
        $app.Refresh()
        if ($window -eq [IntPtr]::Zero -or $app.MainWindowTitle -notlike 'Windows XP *') {throw 'Startup profile failed'}
        $hashes = @()
        for ($i=0; $i -lt $data.profiles.Count; $i++) {
            $p = $data.profiles[$i]
            [RustSkills.Fixture]::Choose($window,$i,$data.profiles.Count)
            $app.Refresh()
            if (-not $app.MainWindowTitle.StartsWith($p.name+' ')) {throw "Wrong title for $($p.id)"}
            foreach ($mode in 'light','dark') {
                $file = Join-Path $OutputDirectory "lab-$($p.id)-$mode.png"
                Save-QueueFrame $file $p.metrics $p.$mode
                $hashes += (Get-FileHash -LiteralPath $file).Hash
                [RustSkills.Fixture]::Click($window,102)
            }
        }
        if (($hashes | Sort-Object -Unique).Count -ne 2*$data.profiles.Count) {throw 'Expected a distinct render for every pair'}
        [void][RustSkills.Fixture]::PostMessage($window,16,[IntPtr]::Zero,[IntPtr]::Zero)
        if (-not $app.WaitForExit(3000) -or $app.ExitCode -ne 0) { throw 'Style lab shutdown failed' }
        Write-Host "Style lab passed with $($hashes.Count) distinct captures"
    } finally {
        if (-not $app.HasExited) { $app.Kill(); $app.WaitForExit() }
        $app.Dispose()
    }
    return
}

$baseColors = (Get-Content "$ui/assets/transfer-queue/palette.json" -Raw | ConvertFrom-Json).themes
foreach ($layout in @('wide','compact')) {
    $options = @('--offscreen')
    if ($layout -eq 'compact') { $options += '--compact' }
    $app = Start-Process -FilePath $Exe -ArgumentList $options -WindowStyle Hidden -PassThru
    $window = [IntPtr]::Zero
    try {
        if (-not $app.WaitForInputIdle(5000)) { throw 'Fixture startup timeout.' }
        $window = [RustSkills.Fixture]::Find($app.Id)
        if ($window -eq [IntPtr]::Zero) { throw 'Missing fixture window.' }
        Write-Host "Guest or host DPI $([RustSkills.Fixture]::GetDpiForWindow($window))"
        # Prime the same keyboard focus as the last click before byte comparison.
        [RustSkills.Fixture]::Click($window,102)
        [RustSkills.Fixture]::Click($window,102)
        $hashes = @()
        foreach ($state in @('light','paused','dark-paused','dark','reset')) {
            $file = Join-Path $OutputDirectory "$layout-$state.png"
            $mode = if ($state -like 'dark*') { 'dark' } else { 'light' }
            Save-QueueFrame $file @{margin=24;control=36} $baseColors.$mode
            $elements = @{}
            $anchors = @{ '#action'=101; '#theme'=102; '#progress'=201; '#pdf'=202; '#wav'=203; '#zip'=204 }
            foreach ($key in $anchors.Keys) {
                $elements[$key] = @{visible=$true; bounds=[RustSkills.Fixture]::Bounds($window,$anchors[$key])}
            }
            $metadata = @{scale=([RustSkills.Fixture]::GetDpiForWindow($window)/96.0); elements=$elements}
            $metadata | ConvertTo-Json -Depth 5 | Out-File -LiteralPath "$file.json" -Encoding utf8 -NoClobber
            $hashes += (Get-FileHash -LiteralPath $file).Hash
            if ($state -in @('light','dark-paused')) {[RustSkills.Fixture]::Click($window,101)}
            if ($state -in @('paused','dark')) {[RustSkills.Fixture]::Click($window,102)}
        }
        if (($hashes | Sort-Object -Unique).Count -ne 4 -or $hashes[0] -ne $hashes[4]) {
            throw 'Expected four different client renders and an exact return to the first.'
        }
        & "$dev/scripts/Measure-Process.ps1" -ProcessId $app.Id -Samples 2 -IntervalMs 100
    } finally {
        if ($window -ne [IntPtr]::Zero) {
            [void][RustSkills.Fixture]::PostMessage($window,16,[IntPtr]::Zero,[IntPtr]::Zero)
        }
        if (-not $app.WaitForExit(3000)) { $app.Kill(); throw 'Fixture shutdown timeout.' }
        if ($app.ExitCode -ne 0) { throw "Fixture error $($app.ExitCode)" }
        $app.Dispose()
    }
}
