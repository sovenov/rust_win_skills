---
name: rust-windows-development
license: MIT
metadata:
  version: "1.0.0"
description: Build, maintain, port or reproduce Windows apps in Rust. Use for existing Rust fixes, rewrites from C#, Python, C++, Java, Node.js or other stacks, behavior matching without source, Win32, Windows 10 1607, x86/x64, acceleration, packaging and compatibility. Skip visual-only work and unrelated rewrites.
---

# Rust Windows Development

Establish the deliverable first. A design discussion stays a discussion. For a patch, inspect the failing path, the nearest project instructions, Cargo workspace, lockfile, toolchain, target and existing build scripts. Preserve the app's interface, user data and release conventions.

For existing software, [maintenance and migration](references/migration.md) covers focused fixes, incremental and full rewrites, and functional equivalents from observations. Use [source-specific traps](references/porting.md) only for relevant boundaries. Capture the existing behavior before changing it. For a CLI replacement [record raw streams and exit status](references/cli-parity.md) and compare a failing case as well as success. Separate observed results, intentional differences and unknowns. A request to port one feature leaves the rest in place.

## Select the smallest useful check

- For a new app using this skill, default to Windows 10 1607 (build 14393) through newer Windows, stable Rust and x64 MSVC. State assumptions. Honor an explicit product matrix, including other architectures. In an existing app, preserve the declared minimum. Flag a conflict with a requested lower minimum before promising support.
- For a new console, native window or notification-area project, consider the [standalone starters](references/starters.md). For Linux, WSL, CI, VMware or a PC without a VM, choose [environment-specific checks](references/environments.md).
- For a new app, a structural change, settings or background jobs, consult [architecture and reliability](references/architecture.md). Start with a working end-to-end path, including its failure case.
- For a dependency, new Windows API, launch failure or minimum-OS review, follow [compatibility](references/compatibility.md). Verify the **shipped files**, including helpers and installer. A successful build on a recent SDK establishes only buildability.
- For threading, hangs, unsafe bindings and resource ownership, use [Rust and Win32](references/rust-win32.md). Keep Windows-specific unsafety at a small boundary. Protect against synchronous re-entry.
- For CPU, RAM, GDI, latency or flicker, use [performance](references/performance.md). Reproduce with a bounded workload and compare the same build profile before and after.
- For distributed builds, separate the build machine from the user's CPU. Preserve the supported baseline throughout startup, dependencies and fallbacks. Compile optional paths even on an older build host and select them on the running machine. For Intel/AMD compatibility, SIMD, throughput, parallelism, GPU or build tuning, use [hardware acceleration](references/acceleration.md). Optimize measured work while keeping input responsive. A plain app rarely needs custom SIMD.
- For x86, multi-architecture builds, installer templates or automated guest checks, use [targets and tools](references/targets.md). Treat x86 under WOW64 and x86 on a 32-bit OS as separate test environments.
- For builds, packaging, updates or VM checks, use [release and testing](references/release.md). Select applicable checks based on what changed.

Keep each change proportional. A small tool can use modules in one crate. Introduce an abstraction where it enables a concrete test, separates platform code or simplifies lifetime management. Select UI technology against the minimum OS and the product's actual interaction needs. Preserve the existing renderer unless the task requires a change.

## Close the loop

Use the repository's versioned commands. Otherwise run focused tests, formatting and linting, then build the affected shipping configuration when relevant. Inspect failures before changing dependencies or broadening the patch. Do not discard lockfiles, soften warnings or silence real errors to get a green result.

Report what changed, the configuration actually tested (target, features, OS build), material failures and remaining gaps. Separate static import checks from an actual launch on the target OS and from exercising specific features. If the target machine is unavailable, complete static and host checks and say which runtime case remains open. Keep logs and captures with private data out of public output.
