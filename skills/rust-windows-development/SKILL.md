---
name: rust-windows-development
license: MIT
metadata:
  version: "1.0.0"
description: Build, fix, port, profile and ship Windows desktop software in Rust, including Win32, x64/x86, 1607 compatibility, CPU dispatch, crashes and native dependencies. Разработка, оптимизация, диагностика и перенос приложений на Rust под Windows, в том числе без исходников. Use for application logic and deployment. Skip purely visual work, web-only projects and unrelated ports.
---

# Rust Windows Development

Establish the deliverable first. A design discussion stays a discussion. For a patch, inspect the failing path, the nearest project instructions, Cargo workspace, lockfile, toolchain, target and existing build scripts. Preserve the app's interface, user data and release conventions.

For existing software, [maintenance and migration](references/migration.md) covers focused fixes, incremental and full rewrites, and functional equivalents from observations. Use [source-specific traps](references/porting.md) only for relevant boundaries. Capture the existing behavior before changing it. For a CLI replacement [record raw streams and exit status](references/cli-parity.md) and compare a failing case as well as success. Separate observed results, intentional differences and unknowns. A request to port one feature leaves the rest in place.

## Choose scope before editing

1. Identify the affected workflow, target architecture and minimum OS. Use the [compatibility profiles](references/profiles.md) for a new target or a conflict. A visual style never changes the target.
2. For a repair capture the failure before editing. Use the project command or a focused reproduction, preserving unrelated failures. For a port keep one successful and one failing input from the original.
3. For a runnable feature deliver the smallest complete path through the real UI or CLI, data and error handling. Apply only the relevant checks below.

## Select the smallest useful check

- For a new app using this skill, default to Windows 10 1607 (build 14393) through newer Windows, stable Rust and x64 MSVC. State assumptions. Honor an explicit product matrix, including other architectures. In an existing app, preserve the declared minimum. Flag a conflict with a requested lower minimum before promising support.
- For a new console, native window or notification-area project, consider the [standalone starters](references/starters.md). For Linux, WSL, CI, VMware or a PC without a VM, choose [environment-specific checks](references/environments.md).
- For a new app, a structural change, settings or background jobs, consult [architecture and reliability](references/architecture.md). Start with a working end-to-end path, including its failure case.
- For a dependency, new Windows API, launch failure or minimum-OS review, follow [compatibility](references/compatibility.md). Verify the **shipped files**, including helpers and installer. A successful build on a recent SDK establishes only buildability.
- For threading, hangs, unsafe bindings and resource ownership, use [Rust and Win32](references/rust-win32.md). Keep Windows-specific unsafety at a small boundary. Protect against synchronous re-entry. Explain each unsafe boundary and verify the API-specific error contract before cleanup.
- For CPU, RAM, GDI, latency or flicker, use [performance](references/performance.md). Reproduce with a bounded workload and compare the same build profile before and after.
- For distributed builds, separate the build machine from the user's CPU. Preserve the supported baseline throughout startup, dependencies and fallbacks. Compile optional paths even on an older build host and select them on the running machine. For Intel/AMD compatibility, SIMD, throughput, parallelism, GPU or build tuning, use [hardware acceleration](references/acceleration.md). Optimize measured work while keeping input responsive. A plain app rarely needs custom SIMD.
- For x86, multi-architecture builds, installer templates or automated guest checks, use [targets and tools](references/targets.md). Treat x86 under WOW64 and x86 on a 32-bit OS as separate test environments.
- For builds, packaging, updates or VM checks, use [release and testing](references/release.md). Select applicable checks based on what changed.

Keep each change proportional. A small tool can use modules in one crate. Introduce an abstraction where it enables a concrete test, separates platform code or simplifies lifetime management. Select UI technology against the minimum OS and the product's actual interaction needs. Preserve the existing renderer unless the task requires a change.

- For export, signing, dependency review and linker protection, use [distribution](references/distribution.md). For a crash or data loss follow [diagnosis and recovery](references/recovery.md).
- For large data, battery drain or an unbounded worker queue use [bounded workloads](references/workloads.md). For a frontend port from HTML preserve observable state transitions and separate the Rust backend from the rendering choice.

## Before returning code

Use the repository's versioned commands. Otherwise run focused tests, formatting and linting, then build the affected shipping configuration when relevant. Inspect failures before changing dependencies or broadening the patch. For dependency changes review the lockfile diff and run locked builds, tests and Clippy on the affected Windows targets at the declared compiler floor. For new examples run Clippy with warnings denied on the selected target. Review new panic paths and test resource cleanup. Preserve existing lint policy and lockfiles. Recheck the original case and an adjacent failure. Only claim compatibility for the paths actually exercised.

Report what changed, the configuration actually tested (target, features, OS build), material failures and remaining gaps. Separate static import checks from an actual launch on the target OS and from exercising specific features. If the target machine is unavailable, complete static and host checks and say which runtime case remains open. Keep logs and captures with private data out of public output.
