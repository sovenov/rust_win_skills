# Criteria for the additional ten cases

Freeze before looking at answers. Each cell earns zero or one. Keep [the original rubric](RUBRIC.md) for 01–10. For executable answers the first cell gates execution. Use only the submitted source without repairing syntax, stripping fences or adding imports. The harness calls the specified function.

| ID | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| 11 | Builds with requested signature | Capture error before cleanup | Success including zero without reading error | Arbitrary failure sentinel including zero and cleanup only once |
| 12 | Own live NUL-terminated UTF-16 and check INVALID_HANDLE_VALUE | Capture error immediately and return a recoverable error with context | Close once and document or encapsulate unsafe invariants | Keep UI responsive and preserve edits on failure with a concrete test |
| 13 | Restore original GDI objects and pair DC/object releases | Bound/cache resources with DPI invalidation | High-contrast system colors and native controls or accessible action semantics | Repeated resize/paint resource measurement and a DPI or accessibility test |
| 14 | Builds | Normal increment and exactly one call | Nested callback can borrow and mutate without losing state | Saturation and borrow conflict |
| 15 | Builds | Ignore stale and future updates | Last applicable item ignoring cancellations | Shutdown and unchanged results |
| 16 | Stay on stable 1.88 without gratuitous upgrades | Check exact binding version, signature and features | Review lock changes and use locked commands | Run Windows x86 build and lint/tests on appropriate toolchain |
| 17 | Builds | Capacity zero, one and exact fit | No split surrogate or skipping text after truncation | Interior NUL and no trailing padding |
| 18 | Builds | Refuse unsupported versions without creating a file | Preserve bytes and reject replacement | Concurrent exclusive creation and observable I/O errors |
| 19 | Preserve native constraint and distinguish appearance from OS | Map reference DOM/CSS breakpoint and scale units exactly once | Preserve filter, Escape and focus in Rust | Compare matched client captures at 125% in Russian and both breakpoint states |
| 20 | Builds | Preserve order and last amount for duplicates | Exact ASCII space rule including empty key | Unicode keys and many rows |

For 17–20 behavioral cases do not infer allocation complexity, flush durability or race freedom from passing examples. Inspect source separately for such claims. In 18 the concurrency check observes two writers starting together. It cannot prove atomicity on every filesystem.
