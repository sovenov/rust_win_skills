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

Scope is deliberately small. The rows are static illustrations with English text and fixed progress. There is no transfer engine, full UI Automation tree for painted rows, system high-contrast adaptation or production font cache. For a real product measure translated content, expose semantics, support system preferences and profile before caching. See [implementation guidance](windows.md).
