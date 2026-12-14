# Distribution and release evidence

Apply to a release, installer, audit or security-sensitive change. Use trusted project tools. Keep signing, publishing, certificate access and changes to live machines separate from building or verifying files.

## Dependencies

- Preserve the project's stable compiler, MSRV and locked dependencies. Use stable releases by default. Explain any unavoidable preview dependency and its support cost. Check exact `windows` or `windows-sys` feature definitions and signatures against the selected version. Verify the **resolved** graph with `cargo tree --locked -e features --target <triple>`. Build with the minimum supported compiler and current stable separately. Include build dependencies and procedural macros.
- For an advisory review run [cargo audit](https://rustsec.org/) on the shipping lockfile and [cargo deny](https://embarkstudios.github.io/cargo-deny/) for advisories, sources, licenses and bans under the project's policy. Record tool versions, database revision or retrieval time, target and features. Check native dependencies outside Cargo separately. A stale or failed database update is an unknown result. Document each exception with an owner, reason, scope and review date. Preserve existing license choices.
- Never use a blind dependency upgrade as a compatibility fix. Test the smallest supported change in a fresh locked build, assess the MSRV and OS floor again, and stage exactly the files being shipped.

## Inspect the linked image

Run [inspect_release.py](../scripts/inspect_release.py) with Python 3.10+ and pefile on the actual x86/x64 MSVC EXE and DLL files. Without policy switches it reports. Use `--require-hardening` to require ASLR with relocation data, NX, high entropy on x64 and evidence of CFG instrumentation and a function table. Use `--symbols DIR` to verify matching private PDBs for binaries built by your own pipeline. Keep different architectures in separate directories.

```powershell
python scripts/inspect_release.py --require-hardening --symbols D:\private\x64 D:\stage\app.exe
```

Read the [PE format](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) and [CFG checks](https://learn.microsoft.com/en-us/cpp/build/reference/guard-enable-control-flow-guard). Check both compiler instrumentation and final link. The examples use target-scoped [Rust control-flow-guard](https://doc.rust-lang.org/rustc/codegen-options/index.html#control-flow-guard) and MSVC /GUARD:CF. Audit /DYNAMICBASE, /NXCOMPAT and /HIGHENTROPYVA for x64. Inspect native objects and libraries separately. Metadata alone cannot prove every indirect call is protected. Re-run [import checks](compatibility.md) and minimum OS tests after changes.

Load application plugins from a controlled directory with explicit paths and suitable [DLL search flags](https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-search-order) including transitive dependencies. Avoid a writable working directory on the search path. Run asInvoker by default, separate privileged steps and verify standard-user operation.

## Signing, download and updates

1. Finish manifests, resources, versioning and packaging inputs. For an authorized signing job use the organization's protected signing service or certificate store and a verified publisher identity. Never request a private key or password in chat. Use SHA-256 file digest and a trusted RFC 3161 timestamp with SHA-256. Sign inner deliverables before constructing and signing the installer. Any edit afterwards requires fresh verification.
2. For Authenticode use [SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool) `signtool verify /pa /all /v /tw <file>` on the final files. Check the exit code, timestamp, expected publisher, trust chain and revocation conditions. Record the SHA-256 **after** signing. A PE certificate entry or hash alone cannot verify signer trust.
3. Reproduce a real authorized download on a clean minimum OS. Keep Mark of the Web intact. Test [SmartScreen](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation) with the normal distribution channel. Signing cannot guarantee a particular reputation result. Do not disable protections or remove download metadata to make the test pass.
4. For self-update authenticate release metadata and payload, validate publisher and version before replacing anything, reject unexpected downgrade or architecture, stage with limited privileges, and test corrupt downloads, interruption, locked files and rollback after new data has been written. Retain the last working package and matching [symbols](recovery.md).
