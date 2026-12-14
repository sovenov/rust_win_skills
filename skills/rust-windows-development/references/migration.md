# Maintaining, porting and reproducing Windows apps

## Pick the boundary

| Input and request | First action | Keep stable |
| --- | --- | --- |
| Existing Rust app, localized bug or feature | Reproduce on a named revision. Trace entry → state owner → side effect → consumer. Add a failing example before the smallest change. | Unrelated work, toolchain, public interfaces, product defaults, data and installer identity |
| Source in another language, incremental port | Run its normal tests with disposable inputs. Choose a call, command, codec or screen with a measurable contract. | Leave a working path back to the old implementation while both exist |
| Complete rewrite | Inventory entry points, generated sources, workers, plugins, resources, storage, integrations and distribution. Order work by dependencies and user journeys. | Keep the original build reproducible. Separate intentional redesigns and format changes from parity work |
| Runnable reference, unknown stack | Work from normal controls, documented interfaces, public formats, and outputs on synthetic data. Record version, locale, environment and the exact sequence tried. | Observable behavior. No dependency on the original app unless requested |
| Screenshots or recording only | Map visible states and transitions, then implement the demonstrated slice. Identify one high-impact unknown if it blocks progress. | Distinguish observations, user requirements, inferred behavior and untested paths |

For ambiguous “copy this app”, use the supplied target and scope. A visual study, a working equivalent and file-level interoperability require different evidence. Do not guess the implementation language from the UI. Use original code and assets or materials the user can reuse. Keep identity and icons distinct unless the user is maintaining the product or supplies authorized assets. An unknown executable need not be run to start. Prefer supplied recordings and fixtures if its provenance, data access or side effects are unclear.

## Make a behavioral contract

Use one row per independently testable action. For a small patch a unit test and one sentence can suffice. For a replacement keep a matrix in the project or test suite. Example for an importer:

| ID | Initial state and stimulus | Observable result and side effects | Source | Rust status |
| --- | --- | --- | --- | --- |
| open-ok | Empty profile, open a Cyrillic CSV with BOM | Two records in source order, dirty flag clear, file unchanged | Captured run | Untested |
| open-error | Existing list, malformed row at line 3 | Report line 3, keep selection and previous list, no save | Existing test | Untested |
| abort | Cancel at final confirmation | Whether a temporary file remains is unknown | Only a dialog screenshot | Needs observation |

Track the applicable dimensions. Include CLI quoting, stdin, stdout vs stderr, exit code, encoding, line endings and bytes. For APIs include method, version, serialization, error mapping, retries, idempotency and timeouts. For Windows include file associations, protocol handlers, registry view, IPC framing, working directory, single-instance activation and shutdown. Tie GUI states to the same commands, including keyboard routes, focus, persisted sort order and close-with-unsaved-work. For UI-only fidelity use the UI Design skill when available. This guide also works alone.

1. Capture a known baseline before changing behavior. Seed two separate temporary profiles from the same sanitized input. Freeze clock, random seed, locale, timezone, network responses and order only where allowed. Preserve meaningful differences such as whitespace, null versus absent, and errors after a partial write.
2. Build one end-to-end slice and compare it against the source. Include at least one failure relevant to the change. Use [language boundaries](porting.md) to choose a safe interop point. For simultaneous implementations make the shadow path read-only, with one writer for any user-visible effect. Use a stub for external writes, never replay live actions twice.
3. Feed observations into tests. For a CLI use [binary captures](cli-parity.md) before comparing. [compare_runs.py](../scripts/compare_runs.py) compares two JSON case maps or two directories of regular output files. It executes neither product. Include environment-sensitive inputs in the case id or recorded outputs. Keep logs, captures and original user files outside published fixtures.
4. For each discrepancy classify a regression, a deliberate deviation with justification, an unstable observation, or missing evidence. Preserve original tests for review. Add expected changes as explicit test cases. Do not convert unknowns or defects into a silent success. Repeat key journeys on the promised OS and architecture.
5. Finish the requested scope. A vertical slice is a checkpoint. For a full rewrite continue through the inventory, including packaging, upgrades and removal of unintended runtime dependencies. Report compared versions, covered cases, intentional differences, outstanding unknowns and how to revert.

## Ordered records

Before replacing a dictionary, settings file or indexed view, determine the exact key rules, which duplicate wins and whether replacement moves the entry. [HashMap iteration](https://doc.rust-lang.org/std/collections/struct.HashMap.html) has arbitrary order. When order is observable, keep a Vec for presentation and a separate lookup index. Give the position map an explicit value type such as `HashMap<String, usize>` where slice indexing could leave inference ambiguous. The [standalone Rust example](../assets/ordered-import.rs) tests replacement, ordering and spelling. Adapt normalization only after checking the original behavior. Compile the generated function and run the smallest duplicate-key case before scaling up.

## Compare snapshots

Use Python 3.10+ from this skill directory. Each JSON input is a nonempty object of unique case IDs mapped to nonempty observation objects. Record a missing observation by leaving the case out of the candidate. The example is a valid **single input**, not a completed comparison.

```json
{
  "open-ok": {"exit": 0, "rows": ["Книга", "Alpha"], "dirty": false},
  "open-error": {"exit": 2, "line": 3, "saved": false}
}
```

```powershell
python scripts/compare_runs.py baseline.json candidate.json
python scripts/compare_runs.py old-output new-output --json
```

Exit 0 means equal observed data, 1 differences, 2 invalid or unreadable inputs. Values are withheld from findings. Identifiers, field paths and filenames may be sensitive. JSON object order is immaterial. Lists are ordered, strings exact, decimals compare numerically, and booleans are distinct from numbers. Compare raw directories for exact serialization, padding, whitespace, or binary contracts. Files are compared by relative path and SHA-256, excluding timestamps and empty directories. Use separate checks for ACLs, alternate streams, metadata or link semantics. Compare stable, closed outputs. Normalize only named, documented sources of nondeterminism in the recording adapter. Two identically incomplete snapshots cannot establish coverage.

## Data migration and cutover

For a short migration plan, budget space for the restore test and the first new write. A concrete rollback rehearsal matters even when no production changes are requested.

1. On a disposable profile seed an identifiable committed edit in the [SQLite WAL](https://sqlite.org/wal.html) and a separate uncommitted change. Coordinate writers and take a supported [online backup](https://sqlite.org/backup.html). Restore it to a third path, open it with the previous app, and assert that only the committed edit is present. Compare IDs, values, relationships, [integrity and foreign keys](https://www.sqlite.org/pragma.html) separately. A copy of a live main file alone can lose committed data.
2. Migrate a copy and switch a versioned location only after validation. Inject interruption before and after switching. Test the **installed** package, including activation through a file association, an actual helper request and the native library call. Run a keyboard edit and verify focus and selection after cancellation.
3. Save a new record in the upgraded app. Stop writers. Rehearse the reverse migration or replay a versioned change journal into a restored copy, deduplicating by stable ID. Reopen it with the old build and verify both records exactly once, user settings, shortcuts and file associations. If edits cannot be represented, block rollback that would discard them. Retain both stores and provide a recoverable export. Test a failed restore without sacrificing the last good copy.

- Locate all stores before writing. Preserve existing edition, portable versus installed paths, user scope, schema version, unknown fields, IDs, time units, nulls and encryption context. Protect future schemas from older writers. Use a consistent database snapshot or documented export including pending transactions. A live database file alone may omit committed data.
- Trial import on copies into a new destination. Compare keys, counts, relationships and meaningful values. Exercise malformed input, read-only destination, disk failure, cancellation, retry and interrupted restart. Rerunning must avoid duplication. Keep the only good source untouched. See [atomic persistence](architecture.md).
- For an in-place upgrade first verify a recoverable backup, define the point of no return, and test rollback on copies. A binary rollback can fail on a newer schema. Preserve or reconcile writes made after cutover. Avoid sharing a mutable store across incompatible versions. For a separate equivalent use independent storage by default.
- Verify [release behavior](release.md) from the final installation under a standard account. Check what remains after uninstall. Remove the original program, runtime, or user data only when explicitly in scope.
