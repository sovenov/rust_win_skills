# Rust Windows Skills (for codex, claude code and other harness)

**English** · [Русский](README.ru.md) · **[Open the interactive gallery](https://sovenov.github.io/rust_win_skills/skills/rust-windows-ui-design/assets/gallery/)**

**Rust Windows Development `1.0.0` · Rust Windows UI Design `1.0.0`**

Two independent Codex skills for Rust desktop apps. For new projects targeting older Windows versions, the starting point is Windows 10 Enterprise 2016 LTSB, version 1607, build 14393. Existing projects keep their own requirements.

| Skill | Use it for |
| --- | --- |
| [Rust Windows Development](skills/rust-windows-development/SKILL.md) | Win32, Cargo, x64 and x86 MSVC builds, SIMD, parallelism, CPU and GPU acceleration, PE imports, process measurements, an Inno Setup template and VirtualBox tests |
| [Rust Windows UI Design](skills/rust-windows-ui-design/SKILL.md) | Window layout, classic menus, interaction states, themes, DPI, accessibility, contrast checks, frame intervals, D3D11 and native captures |

## Install from GitHub

Paste this into Codex with [Skill Installer](https://github.com/openai/skills#installation).

```text
$skill-installer Install both skills from sovenov/rust_win_skills on GitHub
using paths skills/rust-windows-development and skills/rust-windows-ui-design.
```

For a single skill use one of these prompts.

```text
$skill-installer Install https://github.com/sovenov/rust_win_skills/tree/main/skills/rust-windows-development
```

```text
$skill-installer Install https://github.com/sovenov/rust_win_skills/tree/main/skills/rust-windows-ui-design
```

Open a new conversation and check that the installed skills appear in Codex. If they are missing, restart Codex. Each skill folder is self-contained. Installation does not include compilers, Python or a virtual machine. See [Codex skills](https://developers.openai.com/codex/skills/).

## Update installed skills

[Skill Installer](https://github.com/openai/skills/blob/main/skills/.system/skill-installer/SKILL.md) copies the selected folders to your computer. It does not automatically pull changes from GitHub and stops if the destination already exists.

Paste this request into Codex to update the skills you already have. To update just one, keep only its path in the list.

```text
Use the main branch of sovenov/rust_win_skills on GitHub to update
only the skills from this list that I already have installed.

- skills/rust-windows-development
- skills/rust-windows-ui-design

Download the listed folders from a single commit into a temporary
directory. Compare their contents with the installed copies, even if
the version numbers match. Skip missing or identical installations.
If an update would overwrite local edits, show me the differences
and wait for my decision before replacing that skill.

Back up each skill being updated outside the directories Codex scans
for skills. Replace the whole folder and verify its contents, name
and metadata.version in SKILL.md. If verification fails, restore
the backup. Report the commit, old and new versions and backup paths.
```

To install a specific revision, replace `main` in the request with a published Git tag or commit SHA. Open a new Codex conversation after the update. If the old version still appears, restart Codex.

## Example prompts

```text
$rust-windows-development Investigate why this app exits before showing a
window on Windows 10 1607. Check the release EXE, DLLs and enabled Cargo
features. Fix the confirmed issue and distinguish static and runtime evidence.
```

```text
$rust-windows-ui-design Review the attached settings screen at 150% scale.
Suggest two layouts that keep Save accessible at 480 logical units.
Leave the code unchanged.
```

```text
$rust-windows-development $rust-windows-ui-design
Build a Rust file catalog for Windows 10 1607 x64 and x86. Use a native
title bar and File, Edit, View, Search, Tools and Help menus. Verify Ctrl+F,
F3, selection after sorting, the status bar and the empty state.
```

## Performance across older and newer PCs

[Development](skills/rust-windows-development/references/acceleration.md) helps identify bottlenecks, keep a portable release per architecture and select optional instructions at runtime. A build tuned globally to the developer's CPU can fail on other PCs. Check the precise CPU model, OS, compiler and libraries. Our Rust 1.100.0 MSVC toolchain enabled SSE2 for x86 and additionally SSE3 and CMPXCHG16B for x64. Family names like Core 2 Duo, Pentium or Athlon alone cannot establish support. Selecting a baseline path still requires the CPU features of the whole build.

| Build PC → user's PC | What to check |
| --- | --- |
| New PC → older dual-core PC | Keep startup and dependencies portable. Verify the baseline on the destination. |
| Older Xeon → current Intel or AMD | If the Xeon runs the build tools, include AVX2 functions regardless of the Xeon's own capabilities. Verify them on a machine with AVX2. |

[Get-CpuFeatures.ps1](skills/rust-windows-development/scripts/Get-CpuFeatures.ps1) compares target features of a selected Cargo binary with compiler defaults. Check dependencies and actual launches separately.

The [standalone Rust example](skills/rust-windows-development/assets/cpu-dispatch/src/scan.rs) counts line feeds in memory and verifies every result. From a checkout on Windows with Rust MSVC, MSVC build tools and the Windows SDK, try these four runs. No external crates are needed.

```powershell
Set-Location skills/rust-windows-development/assets/cpu-dispatch
cargo run --locked --offline --release -- base 1
cargo run --locked --offline --release -- sse2 1
cargo run --locked --offline --release -- auto 1
cargo run --locked --offline --release -- auto parallel
```

JSON includes the selected `path`, worker count and timings in nanoseconds (`median_ns` and `p95_ns`). Automatic selection prefers AVX2 if available, followed by SSE2 and ordinary Rust. The microbenchmark covers only in-memory counting. Validate the real application separately.

[UI Design](skills/rust-windows-ui-design/references/rendering-performance.md) covers scrolling, idle load and device loss. It includes a D3D11 hardware and WARP creation probe and an analyzer for frame intervals in a CSV trace.

```text
$rust-windows-development $rust-windows-ui-design
Scrolling stutters during indexing. Keep Windows 10 1607 x64 and x86
support including machines without AVX2. Diagnose the cause, compare
one and multiple workers, and test a software renderer. Report indexing
time and frame intervals before and after.
```

## Three runnable GUI examples

![Rust catalog with the native Search menu on Windows 10 1607](skills/rust-windows-ui-design/assets/previews/catalog-menu.png)

[Classic Windows](skills/rust-windows-ui-design/references/native-menu.md) uses the system frame, native menus and a report list. The example searches ten synthetic Russian records without indexing the disk. The [transfer queue](skills/rust-windows-ui-design/references/fixture.md) demonstrates light and dark themes, keyboard actions and narrow layouts with simulated transfers.

| Wide, light | Compact, paused |
| --- | --- |
| ![Wide queue](skills/rust-windows-ui-design/assets/previews/wide-light.png) | ![Compact queue](skills/rust-windows-ui-design/assets/previews/compact-dark-paused.png) |

Run inside the example directory on Windows with Rust MSVC, MSVC build tools and the Windows SDK. Cargo may need access to the registry on first use.

```powershell
Set-Location skills/rust-windows-ui-design/assets/transfer-queue
cargo run --locked --release --bin catalog
cargo run --locked --release --bin transfer-queue -- --compact --dark
cargo run --locked --release --bin style-lab -- --style=win7 --paused
```

## Compare appearances and layouts

[![Gallery with Windows 11 styling](docs/gallery.png)](https://sovenov.github.io/rust_win_skills/skills/rust-windows-ui-design/assets/gallery/)

Explore the [interactive gallery](https://sovenov.github.io/rust_win_skills/skills/rust-windows-ui-design/assets/gallery/) in your browser without installing either skill. The gallery is in Russian. For offline use, open `assets/gallery/index.html` in the installed `rust-windows-ui-design` folder. The Rust applications do not require a browser.

- Compare [12 visual profiles](skills/rust-windows-ui-design/references/styles.md) across [10 independent layouts](skills/rust-windows-ui-design/references/layouts.md). Start with Windows Classic, XP, 7, 10, 11, macOS, Bootstrap, Tailwind CSS, Material, Minimal, Professional Dark or Paper. The names describe visual inspiration. They do not set the target OS, change system chrome or require a web runtime.
- Use the [56 component patterns](skills/rust-windows-ui-design/references/components.md) to find a Win32 implementation path, behavior and acceptance check. The catalog is a reference for writing controls. It does not install a widget library.
- Choose **Настроить** to change a color or radius. Export both themes to JSON and [validate the profile](skills/rust-windows-ui-design/references/tokens.md) before building a disposable copy of `style-lab` with it.
- **Сравнить** compares two real Rust captures side by side in the same theme. **Высокий контраст** previews a contrast scheme in the mockup without changing exported colors.
- **Снимок Rust** shows actual 96 DPI captures of the example queue with the original profile. The layout selector controls the HTML study only. The [seven previous examples](https://sovenov.github.io/rust_win_skills/skills/rust-windows-ui-design/assets/gallery/examples.html) remain available separately.

| Windows XP | Professional Dark |
| --- | --- |
| ![Windows XP](skills/rust-windows-ui-design/assets/previews/lab-xp-light.png) | ![Studio](skills/rust-windows-ui-design/assets/previews/lab-studio-dark.png) |

## Verification and requirements

All three GUI programs launched and closed on Windows 10 1607 x64 (14393.2430) at 100% scale as x64 and x86 processes. Earlier builds of the catalog and transfer queue were also checked at 125%. The x86 runs used WOW64. The example setup was installed, upgraded and uninstalled in the same guest. Native 32-bit Windows and ARM64 remain untested. Check each real application with its own dependencies.

The console example passed all four cases on both architectures on Windows 11 and in the same 1607 guest. Both exposed AVX2. Physical older Intel and AMD systems remain untested. Both environments allowed D3D11 device creation with Hardware and WARP. The probe does not measure application rendering speed.

- [Build and packaging](skills/rust-windows-development/references/targets.md) covers target toolchains and the optional Inno Setup 7 and VirtualBox workflows.
- [Import analysis](skills/rust-windows-development/references/compatibility.md) uses Python 3.10+ and pefile. Reference DLLs must match the selected OS and architecture.
- [Process sampling](skills/rust-windows-development/references/performance.md) and [window captures](skills/rust-windows-ui-design/references/verification.md) use PowerShell on Windows. The color audit needs only Python 3.10+.

[Tests and coverage, in Russian](tests/README.md) · [MIT License](LICENSE) © 2026 sovenov
