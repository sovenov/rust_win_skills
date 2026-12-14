# Diagnose a crash and recover safely

## Preserve evidence

Identify the exact binary hashes, architecture, version, OS revision, startup arguments without secrets, state transition and last successful operation. Distinguish a loader failure from an exception, Rust panic, hang, resource exhaustion or a normal error return. Preserve an untouched copy of the failing input before any repair.

Keep a private symbol archive per release including application and DLL PDBs, binary hashes, source revision, Cargo.lock, compiler, features and build flags. Record CodeView GUID and age with [release inspection](distribution.md). Match both when resolving symbols. A rebuild with the same version may have different addresses. Strip personal build paths and exclude private symbols and source from a public package.

## Collect the minimum necessary diagnostics

1. Check existing application and Windows Application logs. Keep a bounded rotating log with operation ID, phase, durations, structured error domain and numeric code. Omit clipboard, keys, tokens, personal paths and document contents. Reproduce in an isolated profile with synthetic data.
2. If a dump is needed, prefer an authorized per-application [WER LocalDumps](https://learn.microsoft.com/en-us/windows/win32/wer/collecting-user-mode-dumps) configuration on a test PC. Record previous settings, scope by image name, choose a private writable directory, small retention limit and minidump first. Machine-level registry edits require separate authorization. Restore prior values after testing. Check conflicts with an existing crash reporter. A hung process may need separate capture.
3. Treat even a small dump as sensitive. Keep it local unless specifically authorized to transfer. In WinDbg configure the [symbol path](https://learn.microsoft.com/en-us/windows-hardware/drivers/debugger/symbol-path) for matching private files. Load trusted OS symbols when permitted. Inspect module versions and symbol status, exception context and the failing stack. For hangs compare multiple thread snapshots, locks and UI waits. Record hypotheses separately from reproduced causes.
4. For a controlled reproduction test the fixed build, the preceding operation and the failure path. A successful restart alone cannot prove that saved data is intact.

## Recovery drill

Validate schema, size and checksums before replacing the last good state. Keep unsupported future formats read-only. Write to a new same-directory file, flush and close, then use a filesystem-appropriate replace with failure handling. Preserve a known-good backup first. A rename alone gives no general power-loss guarantee. Use transactions and consistent backups for databases including WAL. See [cutover](migration.md).

Inject denial of access, disk full, truncated data, cancellation and interruption before and after committing on disposable copies. Reopen twice. Each run must produce a coherent old or new state, avoid duplicate external effects, keep recoverable work, and present a meaningful recovery action. Never reset the user's only profile to make a crash disappear.
