# Architecture and reliability for Rust on Windows

## Choose the smallest testable structure

For a small executable, start with a binary crate and focused modules. Keep argument parsing or GUI state at the edge. A second binary, a reusable core or a real isolation requirement can justify separate crates. Avoid imposing a workspace on an existing application. For a new repository honor its edition, locked toolchain and offline policy. Commit Cargo.lock for an application. Separate the app's MSRV from its runtime operating system requirement.

| Responsibility | One practical boundary | Evidence |
| --- | --- | --- |
| Domain logic | Inputs, state transitions and typed errors without HWNDs or a live filesystem | Unit test happy, empty, invalid and retry cases |
| Windows adapter | A small safe interface owns handles and converts OS responses into domain results | Contract tests for denied access, missing feature and cleanup |
| Background work | Owned requests with an ID, cancellation and bounded result delivery | Reorder two completions, cancel the first, close mid-task |
| Presentation | Map user actions to commands. Reduce completions into state. Render after mutations finish | No blocking I/O or nested mutable borrow in paint, input or resize |
| Persistent storage | An explicit data root and a versioned on-disk format | Upgrade an older fixture, inject a failed write, reopen from another working directory |

Start with one real interaction such as opening a file and showing its contents or a recoverable error. Wire it through the selected boundaries. Test the path before adding global services or extending the data model. Keep a CLI's machine output on stdout and diagnostics on stderr. A GUI subsystem binary needs a visible recovery path if startup fails before the main window.

## Ownership decisions

- Borrow slices for local inspection. Keep paths as `PathBuf` when ownership crosses a queue or thread. Prefer returning an owned result over tying a view to a temporary buffer. Clone when it buys independent lifetime or an immutable snapshot. Measure before replacing a clear ownership model with manual pooling.
- For one UI thread, let it own the model. For cross-thread data prefer a message or immutable snapshot. Use a mutex only for truly shared mutation. Plan lock order and a response to poisoning. Never hold a guard across user callbacks, blocking requests or long awaits.
- A bounded worker can serve an occasional blocking operation. Reuse an existing async runtime if appropriate. Keep blocking file or COM work off an async executor's core threads. On shutdown, stop admission, signal cancellation, disconnect producers and drain or discard late completions. Join only when workers no longer need the UI to make progress.
- Keep error types actionable where callers need to distinguish retry, permission denied, malformed data, cancellation or unsupported OS. Add operation and non-sensitive context at boundaries. Preserve the source error and native status. Avoid making a missing optional feature fatal to the whole app. Do not swallow a failure that affects user data.

## Paths and persistence

Use the product's configured storage locations. Resolve installed resources relative to their defined location, never an assumed launch directory. For a new per-user app consider [Windows Known Folders](https://learn.microsoft.com/en-us/windows/win32/shell/knownfolderid) for local state. Keep machine-specific caches out of roaming settings. For portable mode define behavior when the chosen location is read-only. Do not silently switch to a different profile and give the appearance of data loss.

For a settings change or migration:

1. Parse into a versioned value and reject unsupported future schemas without overwriting them. Keep a corrupt original available for recovery. Avoid logging payloads, credentials, absolute personal paths and private document names.
2. Validate and serialize a candidate before replacing existing settings. Use a uniquely created sibling file on the same volume. Check writes and flushing. If durability matters, define and test synchronization requirements for that filesystem.
3. Use a suitable replacement primitive with explicit first-create and existing-file semantics. Consider file sharing, open handles, ACLs and concurrent writers. On failure retain a recoverable copy and tell the user what is safe to retry. Test the actual replace semantics on the supported filesystem. For a database prefer its transaction mechanism.
4. Test round-trip and upgrade with a disposable data root, spaces and non-ASCII paths. Simulate a denied write and restart. The last valid settings must remain readable. Never use the developer's real profile as a test fixture.

## Concrete regression case

Start a directory scan for A, then start B before A finishes. Let B finish first. The view, title and action target must all refer to B after A eventually reports progress or an error. Add a deterministic test that feeds these messages in that order without sleeping. Close during a third scan and verify that no completion accesses a destroyed window. See [Rust and Win32](rust-win32.md) for callback ownership and teardown.
