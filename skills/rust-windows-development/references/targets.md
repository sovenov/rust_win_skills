# x64 and x86 delivery

## Decide which artifacts are needed

| Request | Build | Runtime evidence |
| --- | --- | --- |
| Standard 64-bit Windows | `x86_64-pc-windows-msvc`, PE 0x8664 | Start the x64 release on an x64 baseline and a newer OS |
| 32-bit build on 64-bit Windows | `i686-pc-windows-msvc`, PE 0x014C | Run the x86 EXE under [WOW64](https://learn.microsoft.com/en-us/windows/win32/winprog64/running-32-bit-applications). Verify file and registry views and matching DLLs. |
| Actual 32-bit Windows support | Same x86 build | Also test installation and operation on a 32-bit OS. Check address space pressure. |
| ARM64 | Separate product decision | Check [Rust target requirements](https://doc.rust-lang.org/rustc/platform-support/windows-msvc.html), dependencies, OS floor and physical or suitable virtual hardware before claiming it. |

Prefer `usize` and `isize` at pointer-sized FFI boundaries, `extern "system"` for Win32 callbacks and the exact locked binding for handles. Windows `LONG` stays 32 bits on x64. In windows-sys the x86 `GetWindowLongPtrW` and `SetWindowLongPtrW` bindings can alias the 32-bit APIs. Normalize to `isize` on read and infer the platform argument type at the final call on write. Never truncate a pointer through `i32` on x64. Verify struct sizes, alignment, cross-process protocols, library bitness and callbacks on both targets. Keep file formats fixed-width. Test the native build helper separately from the target executable.

## Build from the skill folder

Check `rustup show active-toolchain` and `rustup target list --installed` inside the project. If a target is missing, add only the required target to the selected toolchain when authorized, e.g. `rustup target add i686-pc-windows-msvc`. The host also needs the appropriate MSVC linker and SDK libraries. A Rust target alone does not supply these.

Use [Test-RustTargets.ps1](../scripts/Test-RustTargets.ps1) with a trusted Cargo application and reviewed lockfile. Build scripts, procedural macros and tests execute code. Choose the directory that contains Cargo.toml and discovers the intended `.cargo/config.toml`. The script runs formatting, strict Clippy, tests and a release build. It returns the executable paths, verified PE machine values and SHA-256 hashes. Use `-Architecture x64` for one target, `-Package` for a workspace member and `-Offline` for cached dependencies. `-BuildOnly` skips formatting, lint and tests. Check every shipping feature combination separately.

```powershell
$build = ./scripts/Test-RustTargets.ps1 -Project D:\src\catalog -Architecture x64,x86
$build | Format-Table Target,Binary,Machine,Tests
# Stage one named app in a new directory. Avoid filename collisions between targets.
$out = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString('N')))
$files = foreach ($item in $build | Where-Object Binary -eq 'catalog') {
    $arch = if ($item.Machine -eq '0x8664') {'x64'} else {'x86'}
    Copy-Item -LiteralPath $item.Path -Destination "$out\catalog-$arch.exe" -PassThru
}
```

## Optional VirtualBox run

For a trusted, self-contained GUI test app only. Agree on a dedicated running test VM with an unlocked interactive session and a narrowly scoped share via Guest Additions. Use a fresh standard account when possible. Replace the illustrative VM and share names. [New-VBoxRun.ps1](../scripts/New-VBoxRun.ps1) reads the existing mapping with VBoxManage, creates a unique child directory and copies only named EXEs, a hash manifest and [Test-DesktopLaunch.ps1](../scripts/Test-DesktopLaunch.ps1). Use different filenames for the two architectures. No snapshot changes, logins or remote execution occur here.

```powershell
# Host. Inspect the returned paths and match names and hashes to the build.
$run = ./scripts/New-VBoxRun.ps1 -VM 'test-1607' -ShareName 'stage' -Exe $files.FullName
$run
```

In the guest replace the example path with the parent of `GuestScript`. Copy locally to avoid measuring network startup. Review the script and hashes against the host. Hashes beside the binaries only detect accidental drift. Follow local script policy.

```powershell
# Guest. Use a fresh directory for every scale or retry.
$source = '\\VBOXSVR\stage\rust-0123456789'
$local = Join-Path $env:TEMP ([guid]::NewGuid().ToString('N'))
Copy-Item -LiteralPath $source -Destination $local -Recurse
Get-Content "$local\inputs.json"
Get-FileHash "$local\*.exe"
& "$local\Test-DesktopLaunch.ps1" -ExpectedBuild 14393
Copy-Item -LiteralPath "$local\results.json" -Destination $source
```

The guest script checks the build, executable hashes, responsive window, window DPI and clean exit. It writes `results.json` before raising a failed launch result. If execution stops, inspect the local report and any surviving dialog before retrying. Do not run this on services, singleton clients, splash-only programs or apps requiring sign-in or confirmation on close. For multi-file products stage the entire release separately. Keep both failure evidence and results outside the public repository. Compare the hashes, then follow [runtime tests](release.md). Remove only disposable copies after verifying their paths. Restore temporary display settings.

## Optional Inno Setup packaging

Copy [desktop.iss](../assets/desktop.iss) to a clean staging directory with `x64\catalog.exe` and `x86\catalog.exe`. Use Inno Setup 7 with `ISCC.exe .\desktop.iss` from that directory. Replace the example AppId, product name, executable, output name, version and resources. Keep AppId stable across upgrades. Include architecture-specific dependencies in the same checks. It is a per-user example without auto-start or a post-install launch.

Review [MinVersion](https://jrsoftware.org/ishelp/topic_setup_minversion.htm), [ArchitecturesAllowed](https://jrsoftware.org/ishelp/topic_setup_architecturesallowed.htm) and [ArchitecturesInstallIn64BitMode](https://jrsoftware.org/ishelp/topic_setup_architecturesinstallin64bitmode.htm). Compatible architecture predicates can include emulation. Use stricter predicates when the product excludes emulation. Validate the setup engine itself, chosen files, installed app, upgrade and uninstall on each promised system. A compiled installer alone leaves those checks open.
