# Three Rust desktop examples

The same Cargo project builds three programs. Use [the style lab](tokens.md) to compare twelve profiles on the same data. For a Win32 menu bar, see [the catalog guide](native-menu.md) and [catalog.rs](../assets/transfer-queue/src/bin/catalog.rs).

## Transfer queue

The [Rust example](../assets/transfer-queue/Cargo.toml) shows the same synthetic three-file transfer queue in a wide and a narrow client area. It uses native Win32 owner-drawn buttons, a DPI-aware manifest, a small GDI view and a shared [color file](../assets/transfer-queue/palette.json). No file or network operation is performed by the queue.

Copy the `assets/transfer-queue` directory including `.cargo` into a disposable work folder. Run **inside the copy** so Cargo sees its local x64 and x86 MSVC CRT setting. Use a Windows x64 host with Rust stable MSVC, the linker and the Windows SDK. Cargo needs the locked crates available locally or via an approved registry.

```powershell
cargo test --locked
cargo build --release --locked
cargo run --locked --release --bin transfer-queue -- --compact --dark --paused
cargo run --locked --release --bin catalog
cargo run --locked --release --bin style-lab -- --style=win7 --paused
```

For `transfer-queue` use any subset of `--compact`, `--dark` and `--paused`. Run without them to start wide and light. Move focus with Tab or Shift+Tab. Space or Enter activates the focused button. Hold Enter and verify only one change until the next press. The destination stays visible while paused. Resize across 480 logical units and compare [wide](../assets/previews/wide-light.png) with [compact](../assets/previews/compact-dark-paused.png). File sizes yield to the status column, the primary action stays anchored, and text remains alongside status color. The images show the client area at 96 DPI. The operating system paints the title bar.

Read [view.rs](../assets/transfer-queue/src/view.rs) for metrics, labels and GDI ownership. [main.rs](../assets/transfer-queue/src/main.rs) launches the queue. The shared [lib.rs](../assets/transfer-queue/src/lib.rs) handles per-window state, commands and DPI events. [build.rs](../assets/transfer-queue/build.rs) links the manifest and maps the same opaque color tokens that the contrast script tests to Win32 COLORREF values. The demo's `--offscreen` flag is for a test harness on an interactive desktop. It keeps the window outside the visible work area until closed by the harness.

## Accessibility and painting

The summary and three read-only rows are individual native STATIC controls. Their accessible names include the status and the size even when the compact view hides the size. The same view supplies the painted content. Check the names, bounds, native text roles and updated Pause/Resume state with an accessibility inspector. Real buttons keep tab stops and focus rings. For selectable or editable rows choose appropriate list or grid semantics.

System high contrast switches to the user's window and text colors, outlines the progress track and disables the theme override. Use [the system palette preview](../assets/previews/system-colors.png) via `--contrast-preview` to exercise the code path without changing system settings. The preview uses current system colors, so it does not emulate a particular contrast theme. Test actual theme transitions and screen-reader announcements separately.

The GDI view caches up to 32 fonts on the UI thread and drops them on DPI, font or system setting changes. Offscreen painting restores selected objects and has a direct fallback if a compatible surface fails. To test leaks, compare settled GDI counts across repeated transitions after warming the cache. Monitor memory during resize. The example has fixed English strings, a fixed progress value and no transfer engine. For production localization and assistive technology testing see [Windows rendering](windows.md).
