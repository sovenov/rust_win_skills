# Rust Windows Skills for Codex, Claude Code and other agents

**English** · [Русский](README.ru.md) · **[Open the interactive gallery](https://sovenov.github.io/rust_win_skills/skills/rust-windows-ui-design/assets/gallery/)**

**Rust Windows Development `1.0.0` · Rust Windows UI Design `1.0.0`**

Two independent skills for building, repairing and porting Windows software in Rust. Use either on its own or combine them for a desktop project. Both work without VirtualBox.

For a new project the Development skill assumes Windows 10 version 1607 (build 14393) or later and x64 MSVC unless you specify another target. Existing projects keep their requirements. [Windows 10 Enterprise 2016 LTSB](https://learn.microsoft.com/en-us/lifecycle/products/windows-10-2016-ltsb) reached the end of extended support on 13 October 2026. Choose the minimum OS for your audience and check [security update eligibility](https://learn.microsoft.com/en-us/windows/whats-new/ltsc/enable-extended-security-updates-windows-10-ltsb-2016) separately.

| Skill | Use it for |
| --- | --- |
| [Rust Windows Development](skills/rust-windows-development/SKILL.md) | Win32, Cargo, x64 and x86 MSVC builds, SIMD, parallelism, CPU and GPU acceleration, PE imports, process measurements, an Inno Setup template and VirtualBox tests |
| [Rust Windows UI Design](skills/rust-windows-ui-design/SKILL.md) | Window layout, classic menus, interaction states, themes, DPI, accessibility, contrast checks, frame intervals, D3D11 and native captures |

## Pick a starting point

- **New application** · Build one of the [console, desktop and tray starters](skills/rust-windows-development/references/starters.md) with its own Cargo configuration, Windows resources and manifest. Select an [environment](skills/rust-windows-development/references/environments.md) for Windows, Linux, WSL or CI.
- **Existing Rust project** · Reproduce the defect on the current revision. Keep the toolchain, renderer, project conventions and stored data intact during a [focused fix](skills/rust-windows-development/references/migration.md).
- **Rewrite in Rust** · Use the [C#, Python, C++, Java and Node.js notes](skills/rust-windows-development/references/porting.md) to choose a boundary. Compare the original and new behavior on disposable inputs. [Record exact CLI output](skills/rust-windows-development/references/cli-parity.md), compare files and plan for rollback.
- **Reference app without source** · [Reproduce the visible workflow](skills/rust-windows-ui-design/references/reproduction.md) from a working reference, screenshot or recording. Mark inferred behavior and verify keyboard actions, dimensions at matching DPI, selection and failure states.

## Install from GitHub in Codex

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

## Update installed skills in Codex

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

## Install and update in Claude Code

[Claude Code skills](https://code.claude.com/docs/en/skills) use whole folders in `~/.claude/skills/` for one user or `.claude/skills/` inside a project. For a personal installation, run this in PowerShell in a fresh parent directory. For just one skill, keep only its name in `$names`. The checks stop before copying if a destination already exists.

```powershell
git clone --depth 1 https://github.com/sovenov/rust_win_skills.git
if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
Set-Location -LiteralPath ./rust_win_skills -ErrorAction Stop
$names = 'rust-windows-development', 'rust-windows-ui-design'
$dest = Join-Path $HOME '.claude/skills'
foreach ($name in $names) {
    if (!(Test-Path -LiteralPath "skills/$name/SKILL.md" -PathType Leaf)) { throw "Missing source $name" }
    if (Test-Path -LiteralPath (Join-Path $dest $name)) { throw "Already installed $name" }
}
New-Item -ItemType Directory -Force -Path $dest -ErrorAction Stop | Out-Null
foreach ($name in $names) {
    Copy-Item -LiteralPath "skills/$name" -Destination $dest -Recurse -Force -ErrorAction Stop
}
```

Open a new regular Claude Code session and try `/rust-windows-development` or `/rust-windows-ui-design`. Use these slash commands instead of the Codex dollar prefix in the prompts below. We verified both commands in Claude Code 2.1.346 with a local test endpoint. The same user skills did not load in our `--bare` check.

To update, get a fresh checkout in another directory. Compare each installed folder with the same revision of the repository, even when both versions say `1.0.0`. Preserve local edits and back up the old folders outside all skill directories. Once the destinations are clear, copy the complete folders, including `.cargo`. Check each `SKILL.md` and command in a new session. Restore the backups if verification fails.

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

```text
$rust-windows-development Port only the TSV importer from Python to Rust.
Keep duplicate-key ordering, rounding and stderr bytes on Windows.
Compare valid and malformed inputs on copies. Keep the previous file
when a row fails and leave the rest of the app unchanged.
```

```text
$rust-windows-development $rust-windows-ui-design
Recreate the search workflow from this recording in Rust. The source
language is unknown. Preserve selection when sorting. Separate visible
behavior from assumptions and test the keyboard path at 100% and 150%.
```

## Performance across older and newer PCs

[Development](skills/rust-windows-development/references/acceleration.md) helps identify bottlenecks, keep a portable release per architecture and select optional instructions at runtime. A build tuned globally to the developer's CPU can fail on other PCs. Check the precise CPU model, OS, compiler and libraries. Our Rust 1.100.0 MSVC toolchain enabled SSE2 for x86 and additionally SSE3 and CMPXCHG16B for x64. Family names like Core 2 Duo, Pentium or Athlon alone cannot establish support. Selecting a baseline path still requires the CPU features of the whole build.

| Build PC → user's PC | What to check |
| --- | --- |
| New PC → older dual-core PC | Keep startup and dependencies portable. Verify the baseline on the destination. |
| Older Xeon → current Intel or AMD | If the Xeon runs the build tools, include AVX2 functions regardless of the Xeon's own capabilities. Verify them on a machine with AVX2. |

[Get-CpuFeatures.ps1](skills/rust-windows-development/scripts/Get-CpuFeatures.ps1) compares target features of a selected Cargo binary with compiler defaults. Check dependencies and actual launches separately.

The [standalone Rust example](skills/rust-windows-development/assets/cpu-dispatch/src/scan.rs) counts line feeds in memory and verifies every result. From a checkout on Windows with Rust 1.88+ MSVC, MSVC build tools and the Windows SDK, try these four runs. No external crates are needed.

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

[Classic Windows](skills/rust-windows-ui-design/references/native-menu.md) uses the system frame, native menus and a report list. The example searches ten synthetic Russian records without indexing the disk. The [transfer queue](skills/rust-windows-ui-design/references/fixture.md) demonstrates light and dark themes, keyboard actions and narrow layouts with simulated transfers. The summary and rows expose native text to accessibility tools. Use `--contrast-preview` to [inspect the system palette](skills/rust-windows-ui-design/assets/previews/system-colors.png) without changing Windows settings.

| Wide, light | Compact, paused |
| --- | --- |
| ![Wide queue](skills/rust-windows-ui-design/assets/previews/wide-light.png) | ![Compact queue](skills/rust-windows-ui-design/assets/previews/compact-dark-paused.png) |

Run inside the example directory on Windows with Rust 1.88+ MSVC, MSVC build tools and the Windows SDK. Cargo may need access to the registry on first use.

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

Rust 1.88.0 and 1.100.0 MSVC each built the seven examples for x64 and x86. In an administrator session on Windows 10 1607 x64 (14393.2430), all 14 staged binaries matched their hashes and passed 20 checks at 100% scale. The x86 runs used WOW64. The tray test used a simulated callback. Earlier catalog and queue builds were also checked at 125%. The example setup was installed, upgraded and uninstalled in the same guest. Native 32-bit Windows, ARM64 and standard-user testing on this guest remain open.

In [60 Codex trials](tests/evaluation/README.md), providing selected skill text scored 111/120 versus 105/120 without it. Four tasks improved, five tied and a Python port regressed. Later guidance addresses the failures. The trial did not measure those edits or automatic skill activation.

The CPU dispatch example passed all four cases on both architectures on Windows 11 and in the same 1607 guest. Both exposed AVX2. Physical older Intel and AMD systems remain untested. Both environments allowed D3D11 device creation with Hardware and WARP. The probe does not measure application rendering speed.

- [Build and packaging](skills/rust-windows-development/references/targets.md) covers target toolchains and the optional Inno Setup 7 and VirtualBox workflows.
- [Import analysis](skills/rust-windows-development/references/compatibility.md) uses Python 3.10+ and pefile. Use `--bundle-dir` to inspect bundled DLLs and `--strict` with a complete matching reference set to flag missing direct dependencies such as VCRUNTIME140.dll. Check the runtime needs of every native library, even with a statically linked CRT in the Rust executable.
- [Process sampling](skills/rust-windows-development/references/performance.md) and [window captures](skills/rust-windows-ui-design/references/verification.md) use PowerShell on Windows. The color audit needs only Python 3.10+.

[Tests and coverage, in Russian](tests/README.md) · [MIT License](LICENSE) © 2026 sovenov
