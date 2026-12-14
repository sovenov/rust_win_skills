# Building and testing the delivered app

## Reproduce the build

Use existing repository tasks first. Inspect `rust-toolchain.toml`, `.cargo/config.toml`, profiles, target-specific dependencies and CI. Record `rustc -Vv`, `cargo -V` and the chosen target. Verify MSVC linker and SDK availability for that architecture. Build on a supported host. Keep compiler, SDK and package manager out of clean test guests.

Example for a locked single-package desktop app on an x64 MSVC host, from its workspace. Adapt the package, target, features and offline policy to the project. Stop on a nonzero native command exit code. In Windows PowerShell check `$LASTEXITCODE` explicitly.

```powershell
cargo fmt --all -- --check
cargo clippy --locked --all-targets --target x86_64-pc-windows-msvc
cargo test --locked --target x86_64-pc-windows-msvc
cargo build --locked --release --target x86_64-pc-windows-msvc
```

For new applications generate and review Cargo.lock first. In a workspace test the affected packages and dependents. Use `--offline` only with an available cache. Keep mutually exclusive backends separate. Compare default and shipping features when they differ. Cross-building for x86 or ARM64 adds no runtime coverage by itself.

See [x64 and x86 delivery](targets.md) for automated builds, a per-user installer template and guest launch checks.

## Package the actual deliverable

- Stage only requested deliverables in a fresh output folder. Include resources, native libraries and notices as required by their licenses. Verify subsystem, icon, version, architecture, manifest and required runtimes. Inspect [MSVC CRT linkage](https://doc.rust-lang.org/reference/linkage.html#static-and-dynamic-c-runtimes) across native dependencies before changing linkage. A static CRT setting cannot remove other runtime requirements.
- For portable builds, launch outside the source tree from a different working directory and a path with spaces and non-ASCII characters. Verify writable locations and behaviour in a read-only install directory. Test on a clean user account.
- If an installer is requested, follow the existing format, scope and upgrade identity. Check its own OS floor, launch the installed app, upgrade a disposable older install with sentinel settings, verify a running instance, then uninstall only the test instance. Check retained data against the stated policy. Keep signing, publication, live upgrades and deletion of user data outside a build-only request.
- For a distributed binary, record the [CPU baseline and optional paths](acceleration.md) for each architecture. Check compiler and native build flags in the actual release job. Exercise the oldest supported path and report which backend ran.
- [Inspect imports](compatibility.md) of the exact staged images. Hash the final artifact with `Get-FileHash`. Use that artifact in the runtime test.

## MSVC runtime decision

For a missing `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll` or `MSVCP140.dll`, identify the importing EXE **or DLL** first. Audit helpers, plugins and their native dependencies. Check the process architecture and inspect the installed package on a clean image, including paths used on first feature activation.

- For a self-contained MSVC build use target-scoped `-C target-feature=+crt-static` like the [CPU example](../assets/cpu-dispatch/.cargo/config.toml) when the dependency graph supports it. Build from the directory that discovers this config. Keep allocation and deallocation in the same module across FFI. Verify final imports even when the main EXE uses a static CRT.
- For dynamic CRT arrange a compatible [Microsoft Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist) for **each process architecture**, at least as recent as the toolset used, with a supported OS range. Test missing, existing and newer runtime cases including offline installation if promised. Never replace a newer system runtime.
- For permitted [application-local deployment](https://learn.microsoft.com/en-us/cpp/windows/deployment-in-visual-cpp) use the matching redistributable files from the toolchain, document servicing, and verify under a clean account. Never copy DLLs from System32 or ship debug CRTs.

## Target run

Use a disposable VM or designated test machine with the requested build. Confirm the environment is ready before using it. Stay within the authorized test instance. Restoring a snapshot discards later state. Use a clone or explicit approval for that operation. Keep credentials out of chat, command lines, screenshots and the repository. A narrow guest transfer works without sharing the host project or enabling network access.

1. In the guest, check `winver` or read `CurrentBuildNumber` and `UBR` from `HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion`. Record edition, architecture, updates, installed runtimes and virtual display driver. Test the oldest available floor and a newer OS separately.
2. Launch as a standard user with no developer PATH. Capture exit status or a reachable interactive control and any loader dialog. Exercise an actual workflow, an optional feature's fallback, an error path and a normal shutdown. Relaunch to verify persisted state if relevant.
3. For a GUI, use an unlocked interactive test desktop. Exercise focus, keyboard, resizing and at least one non-100% guest scale. Changing the VM viewer zoom does not change guest DPI. On VirtualBox, [Guest Control](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/vboxmanage.html) requires matching guest credentials for program execution. Confirm the foreground session before claiming UI coverage.
4. Report each row with artifact, OS build, architecture, action, observation and status (passed, failed, blocked or untested). Name missing evidence such as an untested installer or lack of GPU access. Do not infer results for intermediate builds.

Use [Cargo command documentation](https://doc.rust-lang.org/cargo/commands/cargo-build.html) and the [Windows release table](https://learn.microsoft.com/en-us/windows/release-health/release-information) for version-sensitive decisions.
