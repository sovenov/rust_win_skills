# Testing a Windows floor

## Start with the binary that fails

Record the exact Windows edition, build including revision, process architecture, packaging mode and artifact hash. Reproduce with an ordinary local account in a clean environment. Keep development PATH entries and unrelated runtimes out of the test. Distinguish a failure before the first application log from a failure opening a particular feature.

For a new 1607 product use 14393 as the compatibility floor. [Enterprise 2016 LTSB](https://learn.microsoft.com/en-us/lifecycle/products/windows-10-2016-ltsb) reached the end of extended support on 13 October 2026. Check the actual edition and [ESU enrollment](https://learn.microsoft.com/en-us/windows/whats-new/ltsc/enable-extended-security-updates-windows-10-ltsb-2016) separately from binary compatibility. Preserve a different product floor. The oldest release media and a serviced installation may have different exports. Record which you used. The target Rust version, the crate's Rust minimum (MSRV), Windows SDK version and oldest working OS answer different questions. A Cargo Windows target or a supportedOS manifest alone cannot enforce the OS floor.

| Decision | Consequence for build 14393 |
| --- | --- |
| [SetThreadDescription](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-setthreaddescription) | On 1607 use runtime linking from KernelBase.dll. Skip thread naming on failure. Even an optional direct import can prevent startup. |
| [DWM window attributes](https://learn.microsoft.com/en-us/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute) | Check the individual attribute. Windows 11 corner preferences and the system backdrop (build 22621+) need a normal frame and opaque fill fallback. Handle failure even on recent builds. |
| OpenGL via glow | Attempt the requested context and check the actual GL version and extensions. A VM or remote session can lack the required driver. Offer a tested software or alternate backend before constructing the main UI. |
| [GetDpiForWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getdpiforwindow) | Available on 1607 for desktop apps. Handle zero for invalid windows. |
| [GetDpiForSystem](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getdpiforsystem) | Available on 1607. A system DPI value alone does not identify the active awareness mode. |
| [SetProcessDpiAwarenessContext](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setprocessdpiawarenesscontext) | Requires 1703. Prefer a DPI manifest with `PerMonitorV2, PerMonitor` and handle per-monitor v1. |
| [WinUI 3](https://learn.microsoft.com/en-us/windows/apps/winui/winui3/) | Requires 1809 or later. For a single 1607 build, choose a different supported UI path. |
| Web runtime, custom fonts, GPU, codecs, optional OS features | Verify availability, packaging, offline startup and fallback independently on the actual edition. |

Check Microsoft's **Minimum supported client** for each new function and its options. An old function can accept flags introduced much later. A direct import of a missing symbol can fail before `main`, even behind a runtime version test. A `cfg(windows)` guard selects the platform at compile time.

For an optional newer function, prefer an existing compatible wrapper. Otherwise resolve the documented named export at runtime with a trusted system module and [GetProcAddress](https://learn.microsoft.com/en-us/windows/win32/api/libloaderapi/nf-libloaderapi-getprocaddress). Preserve the module lifetime, exact ABI and function signature. Test the unavailable path and the call-failed path separately. Avoid guessed ordinals, undocumented attributes and loading DLLs from the working directory. If the feature is mandatory, report the conflict and give a concrete compatible alternative.

For an EXE with a DPI manifest, verify resource #1 in the linked file. In a Developer PowerShell use `mt.exe "-inputresource:app.exe;#1" "-out:extracted.manifest"` in a disposable folder. Check the actual thread or window awareness context as well. A bitmap-scaled window and a per-monitor window can both report 96 DPI at 100%.

For illegal instruction (`0xC000001D`), identify the faulting module and instruction in a trusted crash trace. Check global flags, prebuilt libraries and startup code against the [CPU baseline](acceleration.md). A PE import audit cannot see an instruction-set mismatch.

## Dependencies and triage

1. Compare the known-good lockfile, compiler and linker with the failing release. Use [cargo tree](https://doc.rust-lang.org/cargo/commands/cargo-tree.html) with the actual target, package and features, for example `cargo tree --locked --target x86_64-pc-windows-msvc -e features -i windows-sys@0.61.2` when that version is present. Inspect build scripts, runtime backends, prebuilt native code and external tools.
2. Check the [Rust target requirements](https://doc.rust-lang.org/rustc/platform-support/windows-msvc.html). Review the exact version of any new crate. A successful cross-build leaves host tools and the runtime untested. Remove unused features or choose a maintained compatible option before pinning. Document the reason and conditions for revisiting any necessary pin.
3. On a Visual Studio developer prompt, `dumpbin /imports path\app.exe` gives a quick inventory. For each shipped image, match **function names or ordinals** against architecture-matched exports. A DLL on disk with only an ordinal export will not satisfy a by-name import. Check side-by-side common controls against the version selected by the application manifest. For an x86 process on x64 Windows use the x86 system files (normally SysWOW64). Avoid filesystem redirection by inspecting with 64-bit tools.
4. If imports look good, reproduce from the shipped directory. Investigate missing resources, forwarded exports, DLL selection, COM registration, runtime initialization and code paths reached on first use.

## Optional offline comparison

[scripts/check_imports.py](../scripts/check_imports.py) reads PE files as data. It requires Python 3.10+ and `pefile` (tested with 2024.8.26). Use a trusted isolated environment on the analysis machine. Install no tooling in the clean guest. If needed and authorized, install the package with `python -m pip install pefile==2024.8.26` in that environment.

Run from the skill folder, replacing example paths. Use directories from an authorized local Windows installation or mounted image. Never distribute system files. Supply each shipping EXE and DLL as an input, including any bundled runtime. `--dll-dir` is repeatable, non-recursive and ordered. Put the directory for the selected side-by-side assembly before System32. Use `--label` to record provenance.

```powershell
python scripts/check_imports.py D:\release\app.exe D:\release\helper.dll --dll-dir D:\image\Windows\System32 --label '1607 x64 14393.0'
```

Without directories the tool inventories direct and delayed imports. With directories it compares symbols case-sensitively and modules case-insensitively. The default is conservative. For a known complete set use the following CI check with a matching API schema. Select one architecture at a time and supply only the files expected in this deployment.

```powershell
python scripts/check_imports.py D:\release\app.exe --bundle-dir D:\release --dll-dir D:\image\Windows\System32 --api-set-schema D:\image\Windows\System32\apisetschema.dll --strict --json --label '1607 x64 14393.0' > imports.json
$code = $LASTEXITCODE
```

| Finding | Default | Strict |
| --- | --- | --- |
| Direct symbol absent or wrong machine | 1 error | 1 error |
| Direct ordinary DLL absent, including VCRUNTIME140.dll | 2 review | 1 error |
| API contract without a proven host, cycle, malformed forward or depth limit | 2 review | 2 review |
| Resolved contract or forwarded export | Verify final DLL, machine and symbol | Same, missing required DLL is an error |
| Unresolved delay load or no imports | 2 review | 2 review |
| All checks within scope completed | 0 | 0 |

Errors take precedence over review. An unreadable file or invalid analysis returns 2 with JSON status `invalid`. Check the report's mode, status, label, counts and symbol sources. Use `--verbose` for text paths. Both modes retain every hop in JSON. A missing schema for a contract is a review even in strict mode. Verify the actual release on the target OS. Treat reports as local artifacts because they include paths.

`--bundle-dir` gives flat application DLLs first priority and audits each one's own imports. Pass nested plugin directories and helpers separately with the appropriate search order. Use a separate run for optional plugins with different requirements. A missing file in a partial snapshot only tells you what the snapshot lacks.

The optional schema is the specific **target** [API set](https://learn.microsoft.com/en-us/windows/win32/apiindex/windows-apisets) map read offline from the v6 .apiset section. Use the image's System32 schema with its SysWOW64 libraries for WOW64. Never borrow the host map for an older guest. Unsupported or malformed schemas return 2. Prefer an exact key. For a versioned contract accept a single matching v6 hashed-name prefix with an equal or newer revision and record the resolved key. Honor importer aliases before the default host. Treat ambiguous, newer-than-known or empty mappings as unresolved. This is a conservative approximation of one snapshot.

Follow named and ordinal [export forwarders](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) for at most 32 hops, including forwards back through contracts. Inspect the recorded chain when a final module is missing. Delay-loaded failures remain review items. To test a partial snapshot omit strict mode. Never run a DLL to read its exports.

Directory order represents one chosen baseline. The Windows loader uses additional rules. Validate module selection before changing code. The tool does not evaluate activation contexts, model ARM64 emulation, detect dynamic loads or inspect unlisted dependencies recursively. Never substitute a host inventory for a baseline or a runtime check.

Sources include [Windows release information](https://learn.microsoft.com/en-us/windows/release-health/release-information), [SDK and OS versioning](https://learn.microsoft.com/en-us/windows/apps/get-started/versioning-overview), [DPI manifests](https://learn.microsoft.com/en-us/windows/win32/sbscs/application-manifests) and [run-time linking](https://learn.microsoft.com/en-us/windows/win32/dlls/using-run-time-dynamic-linking).
