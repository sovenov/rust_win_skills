# What can this environment prove?

Use the lightest available environment for each claim. A VM is optional. Always identify the OS and architecture that actually ran the binary.

| Environment | Useful work | Evidence still needed |
| --- | --- | --- |
| Linux, WSL or cloud Linux worker | Parse manifests and snapshots, run portable model tests, check target-specific dependency graph, inspect PE files against supplied DLLs. Cross-compile only with a working target toolchain and SDK. | Real Windows loader, per-user paths, shell, DPI, IME, COM, installer and graphics behavior |
| Windows with no VM | Build, lint, run host tests, inspect output, use synthetic profiles and an isolated temporary installation when appropriate | Older floor needs a named machine, guest or runner with that exact build. A compatibility flag does not supply an older loader. |
| VMware, Hyper-V, VirtualBox or physical test PC | Stage the same files and hashes. Run the guest checks in a local writable folder after verifying build, bitness, driver and session. | A virtual adapter does not establish physical GPU performance. Record CPU features available to the guest. |
| Windows CI without interactive desktop | Test portable logic, linking, manifest resources, imports and noninteractive commands | Foreground input, tray, actual rendering, assistive technologies, RDP transitions and release installation |

From a trusted repository on Linux or WSL, use applicable commands with the actual package and features.

```sh
cargo metadata --locked --no-deps --format-version 1
cargo tree --locked --target x86_64-pc-windows-msvc -e features
cargo test --locked -p portable_core
python3 /path/to/skill/scripts/check_imports.py release/app.exe
```

Replace `portable_core` with a host-compatible package. A Windows-only build script can reject a Linux target by design. Do not weaken that check to obtain a passing build. A Rust target alone does not supply MSVC tools. Do not silently switch a release to GNU. Keep host tools, target libraries and paths separate. WSL interoperability may launch an EXE on the Windows host. Record that host build and use a local Windows path before claiming a Windows test. Wine can help explore behavior but cannot certify a Windows floor.

For VMware or a physical machine use the same [guest procedure](targets.md) with the approved transfer method. The optional VBoxManage staging helper is specific to VirtualBox. For other environments copy only the reviewed binaries and [launch script](../scripts/Test-DesktopLaunch.ps1) to a new test folder. Generate its companion file from the exact staged selection in PowerShell:

```powershell
# Run inside a fresh staging directory. Name each self-contained GUI sample explicitly.
$records = foreach ($name in 'desktop-x64.exe','desktop-x86.exe') {
    [pscustomobject]@{Name=$name; SHA256=(Get-FileHash -LiteralPath $name -ErrorAction Stop).Hash}
}
ConvertTo-Json -InputObject @($records) | Out-File inputs.json -Encoding ascii -NoClobber
```

For a multi-file product use the actual package and its setup flow. Report untested rows with a repeatable command or action. Avoid requiring a VM for a source-only question, normal host development or a scoped UI change.
