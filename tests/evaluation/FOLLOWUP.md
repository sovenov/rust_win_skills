# Repeat and extension on 14 December 2026

The tested skill snapshot is `cb0359ee95ac53f05e397c0f6c5b2d0a414802c4`. Both skills still declare 1.0.0. The [earlier experiment](README.md) and its CSV remain separate.

## What was measured

Twenty prompts × three repetitions × two conditions yielded **120 answers total**. Each arm had 60 answers and a maximum of 240 points. We requested `gpt-6.2-sol` explicitly with medium effort through Codex CLI 0.171.0 on Windows. The named model can change upstream. There is no immutable backend identifier or sampling seed. The [schedule and additional cases](extended.py) randomize order inside each prompt with a fixed local seed. The same first ten [tasks](cases.py) and [criteria](RUBRIC.md) were reused, including the catalog screenshot. The port additionally received the revised CLI parity guidance in the treatment arm. The [second rubric](RUBRIC-2.md) covers the new ten prompts.

Each fresh exercise used an empty temporary directory, disabled host skill discovery, shell, memory, web, skill search and delegation. Both arms got the same task. Only one received the selected skill documents in the prompt. This tests supplied content. It also costs context. Reported input totals including cached tokens were 907,580 for control and 1,127,652 with text. Neither sum represents billed tokens.

- **48 artifact answers** across eight prompts. Case 06 uses the contrast checker. For the other 42 submissions we inspected generated Rust, then compiled it without fixes as Rust 2021 for x64 MSVC on stable 1.100.0. Case 04 compares exit codes, byte streams, source preservation and destination contents on 20 inputs. Six smaller functions have three executable checks each. A failed compile earns zero. A passing example cannot establish all invariants.
- **72 written answers** across twelve prompts. Two independent [blind passes](blind.py) each used three fresh sessions with 24 responses per session. Each saw task, criteria, opaque IDs and answers in a separately shuffled order. No arm labels or other assessor's marks were supplied. Both graders used the same model. The screenshot case used the visible inventory specified in the rubric. We kept both sets of marks and averaged them without adjudication. Assessors differed on **11 of 288** binary decisions. Their errors can be correlated.

| Subset | Control | With skill text | Maximum per arm |
| --- | ---: | ---: | ---: |
| Original ten prompts | 93 | 111 | 120 |
| Additional ten prompts | 99 | 101.5 | 120 |
| **All** | **192** | **212.5** | **240** |
| Written only | 107 | 124.5 | 144 |
| Artifacts only | 85 | 88 | 96 |

Raw totals including artifacts were 189 vs 212 for A and 195 vs 213 for B. See [per-answer scores, text hashes and usage](followup.csv). Results characterize these prompts under a short answer limit. Prompt repetitions are dependent samples. There is no basis here for a general uplift estimate, a ranking of models or a guarantee about new projects.

## What changed after scoring

- Case 04 scored 9 vs 12. All three ports with guidance passed the invalid-row and raw stream checks that regressed in the earlier study. Case 08 scored 5 vs 11.5. Case 19 scored 5 vs 9 and still missed the explicit Russian-locale check in all three guided answers.
- Case 10 regressed from 11 to 4.5. Short answers often mentioned backup, retry and rollback without proving restoration of an actual committed record and reconciliation of post-upgrade edits. We added an installed-product cutover rehearsal, restored data assertions and explicit handling of new writes.
- Cases 12 and 16 scored 9 vs 8.5 and 9 vs 8. We tightened recoverable error context and the minimum-compiler checks. In case 20 two answers per arm failed to compile with E0282. The lookup table's index type was ambiguous. We added a typed, compiled example and a duplicate-key test. The HTML workflow now calls out translated content in every matched state.
- The new guidance and comparison viewer were added **after** the experiment. Scores have not been carried forward as measurements of those changes.

## Automatic selection

A separate [discovery exercise](activation.py) staged only these two project skills in fresh temporary repositories. There were 16 prompts, eight English and eight Russian. Four each expected Development, UI, both or neither. No prompt names the target skills. The consultation preamble permitted local skill reading. A read-only [fixture tool](fixture_reader.py) could return only the two staged instruction bodies. Each copy had a unique random receipt at the end, outside discovery metadata. The originals were unchanged. A requested read and a confirmed returned body are distinct. Confirmation checks the returned marker or its occurrence in a model message. It does not prove instruction adherence.

All **16/16 exact selection sets** matched for both request and confirmation, including all four negatives, on one run per prompt. See [discovery.csv](discovery.csv). This is a constrained read-only test with a dedicated reader. It does not establish recall or precision in arbitrary projects, with competing skills, or on other agents.

Total expenditure was **149 session attempts**. This includes 120 completed answers, three timed-out attempts repeated once, six grading sessions, 16 discovery tests and four unscored diagnostic pilots. Initial pilots exposed inaccessible shell reads in the isolated Windows sandbox and an unannotated tool requiring approval. The scored reader is explicitly read-only, serves two fixed in-memory documents and opens no supplied path. There is no sandbox reconfiguration in the runner.

## Reproduce safely

From the repository root, validate the published rows without a model or network:

```powershell
python -B tests/evaluation/followup.py
```

A fresh experiment on your checkout needs explicit quota authorization. Review every script first. Use a private directory outside the skill trees. These planning commands spend no model quota. Add `--run` to each selected command only when authorized. Complete the answers before blind marking. Do not start an overlapping range. Each attempt leaves a marker. Use `--retry` on a selected failed answer range only if no session is still running, no output exists and the budget permits it.

```powershell
$out = '.local/new-evaluation'
python -B tests/evaluation/extended.py --output $out --workers 3
python -B tests/evaluation/blind.py --output $out --workers 2
python -B tests/evaluation/activation.py --output $out --workers 2
```

The following steps are local. The first lists candidate hashes. Review the corresponding source and dependencies in a disposable Windows build environment before creating the JSON file of approved IDs and hashes. Never pass unreviewed answers to a compiler or execute them. The grader enforces hash equality and time limits. It is not a sandbox.

```powershell
python -B tests/evaluation/practical.py --output $out
# After independent source review, provide the approved mapping as reviewed.json.
python -B tests/evaluation/practical.py --output $out --reviewed "$out/reviewed.json"
python -B tests/evaluation/followup.py --private $out --export $out
```

Use the same runner and input files throughout a run. For the original private records, `--private <folder> --skill-ref cb0359ee95ac53f05e397c0f6c5b2d0a414802c4` verifies against the evaluated skill text. The CSV hashes refer to UTF-8 text only, excluding attachment bytes. Keep raw event logs, generated sources and diagnostics private.
