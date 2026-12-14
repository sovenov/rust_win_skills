# Changes by revision

[Русский](CHANGELOG.ru.md) · [Installation and updates](README.md)

Both skills keep **1.0.0**. Use a full Git commit ID to identify the exact content. After fetching, inspect changes with `git log --oneline -- skills` and compare the recorded revision with `git diff <old-sha> HEAD -- skills`. A commit mentioning one skill can leave the other unchanged.

## 2026-12-14 · after bbaea1c

- **Development** retains the Windows 10 1607 x64 MSVC default with explicit profiles for other products. New guidance covers safe Win32 error and resource handling, locked dependencies, energy and large inputs, shipping, signing, crash evidence and data recovery. The offline import checker follows export forwarders and maps API contracts when given a matching v6 snapshot.
- **Examples** have explicit FFI boundaries, stricter lints, control-flow guard and private symbols. The release checks verify PE metadata and PDB identity. Portable CPU checks include emulated processors without AVX2.
- **UI Design** now supports the whole journey from an approved HTML/CSS/JS prototype to an interactive Rust window. It includes a working sample, a capture plan, responsive and keyboard tests and local pixel and geometry comparisons. The optional offline report shows both images, a split view, overlay and difference mask.
- **Evidence** includes a [repeat and extension](tests/evaluation/FOLLOWUP.md) and English/Russian routing probes. Later fixes address rollback, compiler gates, user-visible errors, ordered imports and localization. These edits have no new model score.
- **Updates** can preview a local Git snapshot and replace recognized unmodified installed folders with backups using the [repository helper](tools/update_skills.py). A fresh conversation loads the revised skills.

No tag or automatic distribution is implied by this entry.
