# Choose a Windows compatibility profile

These are project shorthand for minimum builds. Treat the product's documented baseline, actual edition and CPU requirements as separate inputs. If a user explicitly changes a target, evaluate the new constraint and any conflicts before rewriting the application. When the OS floor is unspecified for a new app, use **Legacy**. Do not silently raise it to resolve a dependency.

| Selection | First build to test | Decisions that change |
| --- | --- | --- |
| Legacy (default) | Windows 10 1607, 14393 | Native Win32, common controls, D3D11 with fallback. Use per-monitor v1 on 1607, allow v2 on newer builds. Avoid static imports added in 1703+. |
| Extended | Windows 10 1809, 17763 | Per-monitor v2 available. Check exact Windows App SDK version, runtime and distribution before adopting WinUI 3. |
| Modern | Windows 10 22H2, 19045 | Check edition and serviced revision. Verify graphics, codecs and web runtime on the actual clean machine. Keep Windows 11-only UI optional. |
| Windows 11 | 21H2, 22000 unless a later build is specified | Check individual DWM attributes. System backdrop requires 22621+. Keep a solid fallback. Check native architectures separately from emulated processes. |
| Custom | Named edition, build, architecture and revision | Use the actual public API contracts, loader, SDK, CRT, CPU and deployment constraints. State feasibility for earlier systems before promising a port. |

Record one compact row per shipping configuration, for example `Legacy / 14393.2430 / i686-pc-windows-msvc on WOW64 / static CRT / native UI / 96 DPI`. Style names, SDK installation, Rust edition and manifest GUID do not select the minimum build. A compatibility target is independent of the [Windows lifecycle](https://learn.microsoft.com/en-us/windows/release-health/release-information). Check [2016 LTSB servicing](https://learn.microsoft.com/en-us/windows/whats-new/ltsc/enable-extended-security-updates-windows-10-ltsb-2016) with the deployment owner.

For each profile check [loader compatibility](compatibility.md) and at least one [launch on the actual minimum](release.md). Treat a newer OS run and an untested intermediate build as separate results.
