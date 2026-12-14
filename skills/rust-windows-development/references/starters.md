# Starting a new Windows application

Use the [standalone Cargo package](../assets/windows-starters/Cargo.toml) only for new apps or isolated experiments. In an existing product use its own targets and preserve its manifest, identity, storage, resources and update channel. The package deliberately shares the build script, manifest and GUI lifecycle. No other skill is needed.

Copy `assets/windows-starters` including the hidden `.cargo` directory to a new empty location. Start a terminal inside it. Use Rust 1.88+ MSVC, an appropriate linker and Windows SDK with the resource compiler. Use the locked dependencies and an explicit target. An x64 host can run these x86 tests under WOW64.

```powershell
cargo build --locked --release --bins --target x86_64-pc-windows-msvc
$bin = ".\target\x86_64-pc-windows-msvc\release"
& "$bin\console.exe" Cargo.toml
& "$bin\desktop.exe"
& "$bin\tray.exe"
```

| Starting point | First verification | Before shipping |
| --- | --- | --- |
| [Console](../assets/windows-starters/src/bin/console.rs) | Byte size on stdout, invalid input on stderr, distinct exit codes. Try a path containing spaces and Cyrillic. | Specify the stream format, pipe behavior and failure codes. For a console-only project drop the GUI binaries, lib.rs and unused GUI dependency. |
| [Desktop](../assets/windows-starters/src/bin/desktop.rs) | Resize, change DPI and close with Alt+F4. | Replace the painted placeholder with accessible controls, implement navigation and measure localized text. |
| [Tray](../assets/windows-starters/src/bin/tray.rs) | Look in the overflow area. Open by keyboard or click. Check Open and Exit from the context menu. Closing the window exits this example. | Decide close versus hide, first-run discovery, focus restoration, background work cancellation and recovery after Explorer restart. Verify on a disposable desktop. No automatic registration at login. |

For either GUI start with [the shared window lifecycle](../assets/windows-starters/src/lib.rs). The tray requests version 4 callbacks and handles [notification area messages](https://learn.microsoft.com/en-us/windows/win32/api/shellapi/nf-shellapi-shell_notifyiconw). Both GUI binaries accept `--smoke` for window creation, message dispatch and clean teardown without showing a window or adding a notification icon. This leaves actual shell interaction untested.

Retain only the requested target(s). Replace product, crate, class and binary names, version, [manifest identity](../assets/windows-starters/app.manifest) and the sample [icon and version resources](../assets/windows-starters/build.rs). Regenerate and review Cargo.lock after changing package metadata. The supportedOS GUID identifies the Windows 10/11 family. It does not enforce build 14393. Review the target-scoped [CRT config](../assets/windows-starters/.cargo/config.toml), then use [release checks](release.md) on the resulting package.
