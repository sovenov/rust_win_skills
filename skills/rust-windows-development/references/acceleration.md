# Hardware acceleration for a portable Windows release

Choose [a repeatable workload](performance.md) and a user outcome, such as time to first search result, jobs per second at a fixed quality or p95 input latency during export. Track CPU time, memory, idle power where available and correctness alongside it. Higher utilization alone does not establish a win.

## Separate the build PC from the user's PC

| Build PC → user's PC | What to ship | Check |
| --- | --- | --- |
| Current Intel or AMD → older dual-core PC | Use an explicit portable target. Keep optional instructions out of startup and ordinary dependencies. | Launch the shipped files on the older CPU and exercise the fallback under load. |
| Older Xeon → newer Intel or AMD | If the host can run the toolchain, compile the same baseline and include specialized functions regardless of the build CPU. | On a capable destination, confirm the fast path executes and agrees with the baseline. A build host without AVX2 can compile that path but cannot run it. |
| Same release → many machines | Determine CPU extensions, worker budget and GPU/device availability on each destination. | Retest after moving a portable installation. Avoid persisting a machine-specific backend decision as a requirement. |

Use [Cargo target variables](https://doc.rust-lang.org/cargo/reference/build-scripts.html) such as `TARGET` and `CARGO_CFG_TARGET_ARCH` to choose architecture-specific sources. Never generate a list of allowed kernels from a probe of the builder's CPU in `build.rs`, a procedural macro, CMake, CI or the packaging script. Avoid `#[cfg(target_feature = "avx2")]` on an optional [runtime-dispatched function](https://doc.rust-lang.org/std/arch/index.html). It can remove that function from a baseline build. Keep this distinction when cross-building x86 on x64. Run native tests on capable machines separately from build-only jobs.

## Establish the floor

Separate the OS build and bitness, mandatory CPU instructions, optional extensions, parallelism and GPU capabilities. Verify Windows itself runs on the proposed machine. Core 2 Duo, Pentium and Athlon span different configurations. Family names, vendors, core counts and EXE bitness cannot establish support. Get a precise model or target run when the guarantee depends on it.

Check the selected toolchain and [MSVC targets](https://doc.rust-lang.org/rustc/platform-support/windows-msvc.html) inside the project. For example, stable 1.100.0 here reported SSE2 on i686 and additionally SSE3 and CMPXCHG16B on x64. Recheck after upgrades. Do not promise pre-SSE2 machines by switching to x86 or lowering flags under a precompiled standard library.

```powershell
rustc -Vv
foreach ($target in 'i686-pc-windows-msvc','x86_64-pc-windows-msvc') {
    rustc --print cfg --target $target | Select-String '^target_feature='
    if ($LASTEXITCODE -ne 0) { throw "Cannot inspect $target" }
}
```

Compare these rustc defaults with the actual build. Review Cargo config discovery, CI, `RUSTFLAGS`, `CARGO_ENCODED_RUSTFLAGS`, target overrides, build scripts, C/C++ flags, assembly, static libraries, runtimes, DLLs and helpers. Inspect a fresh verbose release build in a scratch target directory when needed. Keep private paths and environment values out of reports.

From the skill folder run [Get-CpuFeatures.ps1](../scripts/Get-CpuFeatures.ps1) on a trusted locked Cargo project. It uses [cargo rustc](https://doc.rust-lang.org/cargo/commands/cargo-rustc.html) to query the selected release binary crate. Build scripts and procedural macros may execute. The app is not started.

```powershell
./scripts/Get-CpuFeatures.ps1 -Project ./assets/cpu-dispatch -Binary cpu-dispatch -Architecture x64 -Offline
```

Set `-Package`, `-Features`, `-NoDefaultFeatures` and `-TargetDirectory` to match the build as needed. Review `Added` and `Removed`. Use `-FailOnChange` only if CI expects the compiler defaults. CRT linkage is reported separately. Clean results cannot rule out host tuning that happens to match those defaults, a changed toolchain baseline, flags passed by another build command, optional functions, dependency-specific instructions or prebuilt DLLs.

Avoid global [`target-cpu=native`](https://doc.rust-lang.org/rustc/codegen-options/index.html#target-cpu), `target-feature=+avx2` and `/arch:AVX2` for mixed fleets. They can raise requirements throughout startup, the detector and the fallback. Keep one portable executable per supported architecture where possible. Label any explicitly requested machine-specific build separately. If the baseline exceeds a required device, qualify a compatible toolchain and dependencies or resolve the product matrix before claiming support.

## Pick the right bottleneck

| Observation | First experiment | Guardrail |
| --- | --- | --- |
| File search waits on storage | Stream bounded buffers, batch metadata work and prioritize first results. Compare cold and warm cache. | Limit outstanding reads. More readers may hurt a hard drive. Preserve matches across buffer boundaries. |
| Scanning, filtering or decoding dominates CPU | Improve the algorithm and locality. Try contiguous slices, fewer copies and an audited library with runtime dispatch before writing intrinsics. | Include short inputs, unaligned slices, tails, invalid input and saturated memory bandwidth. |
| Independent large jobs | Compare serial, small pool and larger pool. Try scoped threads for infrequent batches or a reusable pool such as Rayon for repeated work. | Bound queue length and bytes in flight. Reduce locally. Include cancellation, shutdown and UI latency. |
| Allocation or memory pressure | Stream results and reuse measured hot buffers with a size limit. | Recheck peak private bytes, x86 address space, stacks, overflow and worst-case expansion. |
| Interactive or audio deadlines | Move heavy work off the critical thread, coalesce progress and reject stale jobs. | Measure each deadline separately. A smoother meter does not demonstrate faster audio processing. |

Use [available_parallelism](https://doc.rust-lang.org/std/thread/fn.available_parallelism.html) as an estimate with a one-worker fallback. Choose granularity by job size and memory budget. Compare one worker on a two-core machine and several on a modern one. Leave hybrid-core placement to the OS by default. Avoid fixed affinity, elevated priority, nested pools and one thread per file. Coordinate async runtimes, codecs and parallel iterators. Recheck sustained performance under power limits.

## Safe runtime selection on Intel and AMD

- Retain a correct ordinary Rust path and make it independently selectable. Let the compiler optimize it for the baseline. Gate architecture imports with `cfg(target_arch)`. Test each optional feature with [`is_x86_feature_detected!`](https://doc.rust-lang.org/std/macro.is_x86_feature_detected.html). Compile-time `cfg(target_feature)` cannot discover the user's machine. Globally enabled features can fold a detection check to true.
- Restrict [`#[target_feature]`](https://doc.rust-lang.org/reference/attributes/codegen.html#the-target_feature-attribute) to a small kernel. Call it only from a checked boundary. Detect once per job or cache a checked function. Check FMA separately where used. For AVX-512 require every subset used and compiler support. Compare narrower vectors too. Use the capabilities exposed by the OS, including in guests. Avoid probing by executing an unsupported instruction.
- Limits may disable acceleration. Never allow a setting, test mask or CPU name to enable unsupported instructions. Simulate features in a pure selector only. Compare actual kernels on capable hardware. Define numeric tolerances before floating-point changes, including NaN, infinity, rounding and determinism.

## Run the example

From this skill directory, with stable Rust MSVC and matching linker and SDK, inspect the [project](../assets/cpu-dispatch/Cargo.toml), [build checks](../assets/cpu-dispatch/build.rs), [dispatch and tests](../assets/cpu-dispatch/src/scan.rs) and [driver](../assets/cpu-dispatch/src/main.rs). It needs no external crates. Use a trusted copy and one or both installed [targets](targets.md).

```powershell
$bins = ./scripts/Test-RustTargets.ps1 -Project ./assets/cpu-dispatch -Architecture x64,x86 -Offline
foreach ($bin in $bins) {
    foreach ($mode in 'base','sse2','auto') {
        & $bin.Path $mode 1
        if ($LASTEXITCODE -ne 0) { throw "Failed $mode for $($bin.Target)" }
    }
    & $bin.Path auto parallel
    if ($LASTEXITCODE -ne 0) { throw "Failed parallel run for $($bin.Target)" }
}
```

Each run scans 16 MiB + 13 bytes in memory. It checks 212370 LF bytes after every scan, skips three warmups and emits JSON with 31 samples summarized in nanoseconds (nearest rank). `base` uses ordinary Rust, `sse2` caps explicit kernels at SSE2 and `auto` prefers AVX2 when detected. `parallel` uses up to eight workers and includes thread creation. These are experiment settings. Profile the real size distribution, vary run order and measure complete work before adopting a threshold or pool.

The build script rejects unexpected Cargo target features for this example. It cannot inspect arbitrary libraries or all per-crate overrides. A limited path on a new CPU exercises the implementation while the machine still accepts newer instructions. For launch compatibility run the same hashed release on an eligible older device or dedicated validated guest exposing the required floor. Record actual features. Keep physical Intel and AMD checks open if unavailable.

## Choose kernel and worker count independently

SSE4.1, SSE4.2, AVX, AVX2 and FMA answer separate questions. For example, an SSE4.2 CRC32 instruction computes CRC-32C. Substituting it for a different polynomial silently changes the file format. Test fast paths against known bytes, and preserve the intended numeric tolerance when fused operations change rounding. Include AVX-512 only when the selected toolchain supports the exact intrinsics and the workload justifies it.

Measure the same backend with 1, 2, 4 and a sensible upper bound of workers. Include scheduling, partitioning and merging. A small memory scan may get slower with more workers even on a recent CPU. Sweep the input size to find where splitting pays off, cap concurrency during interactive work, and re-evaluate when running inside a VM. Compare peak memory and input latency as well as throughput.

## Exercise machines without AVX2

Run [verify_cpu.py](../scripts/verify_cpu.py) on a reviewed copy of this demo. It checks both the features and the result for auto single-worker, auto parallel, forced base and forced SSE2. On a native older Windows test PC use the shipping file with `python scripts/verify_cpu.py path/to/cpu-dispatch.exe --require-no-avx2`. The flag rejects AVX2-capable environments even if the fallback returns correct results.

On x86-64 Linux with Rust 1.88+, the musl target and [QEMU user-mode emulation](https://www.qemu.org/docs/master/user/main.html), compile the **same** scan module and driver. From a fresh copy of this skill use these commands.

```sh
BUILD_FEATURES=linux-portability-probe rustc --edition 2021 --target x86_64-unknown-linux-musl -C linker=rust-lld -C link-self-contained=yes -C opt-level=3 assets/cpu-dispatch/src/main.rs -o dispatch-elf
python3 scripts/verify_cpu.py ./dispatch-elf --qemu "$(command -v qemu-x86_64)"
```

Require no AVX on core2duo, AVX without AVX2 on SandyBridge and AVX2 on Haswell. Keep the digest identical across models. This isolates the algorithm in a Linux executable. Windows startup, MSVC libraries, x86, real CPU support and throughput require separate runs. Ignore emulator timings.

## GPU and other accelerators

For native UI start with invalidation and visible rows. For complex 2D consider Direct2D with DirectWrite and a tested software renderer. For compute evaluate the project's D3D11/12, Vulkan, OpenCL, CUDA or DirectML path only where the exact runtime, architecture, driver, operator set and 1607 support are verified. For video test the precise codec, profile, format, resolution and quality with the available Quick Sync, NVENC or AMF implementation. A GPU model or successful device creation alone establishes none of these.

Keep optional dependencies off the mandatory [loader path](compatibility.md). Check initialization, a representative operation, output validity and cleanup. Handle missing runtimes, insufficient capability, out-of-memory and device removal. Release resources, retry only when safe and bounded, and resume on a tested CPU or software path where possible. Avoid duplicate writes or silent quality changes. Report the selected backend and fallback reason. Include upload, synchronization, readback, cold initialization and memory use in end-to-end timings. Compare at equivalent quality with the CPU path.

## Release experiments and evidence

Compare [Cargo profiles](https://doc.rust-lang.org/cargo/reference/profiles.html) one setting at a time, including `opt-level`, thin LTO and codegen units. Track build cost, binary size, startup and steady work. For [PGO](https://doc.rust-lang.org/rustc/profile-guided-optimization.html), collect representative instrumented runs, merge with matching LLVM tools and evaluate a rebuilt binary on held-out workloads. Keep shipping target flags consistent. Recheck older paths after optimization.

Report release hash, target and flags, observed CPU features or device, backend, workers, workload and output check, timings with units and any regression. Keep the simpler path when improvement falls within noise. Separate tested cases from simulated masks, absent hardware and unsupported configurations.
