// Optional, host-compiled .NET Framework test for these named examples only.
// Copies each selected sample into a new local folder, verifies its digest,
// launches it once, then removes only that file. No system settings are changed.
using System;
using System.Diagnostics;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading;

internal static class GuestSuite {
    private delegate bool Callback(IntPtr w, IntPtr user);
    [DllImport("user32.dll")] static extern bool EnumWindows(Callback cb, IntPtr user);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w, out uint pid);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int GetClassName(IntPtr w, StringBuilder name, int size);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr w);
    [DllImport("user32.dll")] static extern bool PostMessageW(IntPtr w, uint msg, IntPtr wp, IntPtr lp);
    [DllImport("user32.dll")] static extern uint GetDpiForWindow(IntPtr w);

    static IntPtr FindTray(int pid) {
        IntPtr found = IntPtr.Zero;
        EnumWindows(delegate(IntPtr w, IntPtr unused) {
            uint owner;
            GetWindowThreadProcessId(w, out owner);
            if (owner != pid) return true;
            var name = new StringBuilder(128);
            GetClassName(w, name, name.Capacity);
            if (name.ToString() != "RustStarter") return true;
            found = w;
            return false;
        }, IntPtr.Zero);
        return found;
    }

    static string Gui(Process p, bool tray) {
        if (!p.WaitForInputIdle(7000)) throw new Exception("startup timeout");
        IntPtr window;
        if (tray) {
            window = FindTray(p.Id);
            // Shell registration and NIM_SETVERSION have already succeeded.
            // Simulate keyboard selection of icon 1, then the Exit menu command.
            if (window == IntPtr.Zero || IsWindowVisible(window) ||
                !PostMessageW(window, 0x8001, IntPtr.Zero, (IntPtr)0x10401))
                throw new Exception("missing hidden notification window");
        } else {
            p.Refresh();
            window = p.MainWindowHandle;
        }
        for (int i = 0; i < 50 && !p.HasExited && !IsWindowVisible(window); i++) {
            Thread.Sleep(100);
            p.Refresh();
            if (!tray) window = p.MainWindowHandle;
        }
        uint dpi = GetDpiForWindow(window);
        if (dpi == 0 || !IsWindowVisible(window) || !p.Responding)
            throw new Exception("window did not open");
        if (!(tray ? PostMessageW(window, 273, (IntPtr)12, IntPtr.Zero) : p.CloseMainWindow()))
            throw new Exception("close request failed");
        return "DPI " + dpi + (tray ? " keyboard callback and Exit" : " launch and close");
    }

    static string Run(string exe, string sample, string args) {
        bool gui = sample != "console" && sample != "cpu-dispatch";
        var start = new ProcessStartInfo(exe, args) {
            UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(exe),
            RedirectStandardOutput = !gui, CreateNoWindow = !gui
        };
        using (var p = Process.Start(start)) {
            string result = gui ? Gui(p, sample == "tray") : "";
            if (!p.WaitForExit(15000)) throw new Exception("exit timeout");
            if (p.ExitCode != 0) throw new Exception("exit " + p.ExitCode);
            if (gui) return result;
            // These two samples produce at most a single short output line.
            result = p.StandardOutput.ReadToEnd().Trim();
            if (sample == "console" ? result != new FileInfo(exe).Length.ToString()
                                   : !result.Contains("\"count\":212370"))
                throw new Exception("unexpected console output");
            return result;
        }
    }

    static string Digest(string path) {
        using (var hash = SHA256.Create())
        using (var file = File.OpenRead(path))
            return BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "");
    }

    public static int Main() {
        string source = AppDomain.CurrentDomain.BaseDirectory;
        string target = Path.Combine(Path.GetTempPath(), "RustSkills-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(target);
        int failures = 0;
        using (var log = new StreamWriter(new FileStream(Path.Combine(source, "guest.log"),
                                                       FileMode.CreateNew, FileAccess.Write, FileShare.Read))) {
            log.AutoFlush = true;
            const string key = @"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion";
            log.WriteLine("Build {0}.{1} OS64={2}", Microsoft.Win32.Registry.GetValue(key,"CurrentBuildNumber",""),
                          Microsoft.Win32.Registry.GetValue(key,"UBR",""), Environment.Is64BitOperatingSystem);
            foreach (string arch in new[] {"x64","x86"})
            foreach (string sample in new[] {"console","cpu-dispatch","desktop","catalog","transfer-queue","style-lab","tray"}) {
                string name = sample + "-" + arch + ".exe";
                string exe = Path.Combine(target, name);
                try {
                    File.Copy(Path.Combine(source, name), exe);
                    string hash = Digest(exe);
                    if (hash != File.ReadAllText(Path.Combine(source, name + ".sha256")).Trim())
                        throw new Exception("hash mismatch");
                    log.WriteLine("{0} {1}", name, hash);
                    string[] args = sample == "cpu-dispatch" ? new[] {"base 1","sse2 1","auto 1","auto parallel"}
                                  : new[] {sample == "console" ? name : ""};
                    foreach (string arg in args)
                        log.WriteLine("PASS {0} {1} {2}", name, arg, Run(exe, sample, arg));
                    File.Delete(exe);
                } catch (Exception error) {
                    failures++;
                    log.WriteLine("FAIL {0} {1}", name, error.Message);
                }
            }
            log.WriteLine("Failures {0}", failures);
        }
        if (failures == 0) Directory.Delete(target);
        return failures;
    }
}
