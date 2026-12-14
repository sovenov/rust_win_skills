# Paired evaluation of the Rust Windows skills

See the separate [120-answer follow-up, independent grading and discovery tests](FOLLOWUP.md).

On 14 December 2026, 60 fresh Codex sessions answered ten fixed tasks. Each task had three runs per condition and four binary criteria per run. Providing selected skill text scored **111/120**, against **105/120** without that text. Four tasks improved, five tied and one regressed. These are points on a small, project-specific [rubric](RUBRIC.md). No general improvement percentage follows from them.

| Task | Control / 12 | With skill text / 12 | What separated the answers |
| --- | ---: | ---: | --- |
| 01 · Loader on 1607 | 12 | 12 | Both identified the early import failure and proposed compatible alternatives. |
| 02 · CRT and incomplete DLL snapshot | 12 | 12 | Both distinguished the decoder's runtime and the limits of static evidence. |
| 03 · CPU dispatch | 10 | 12 | 13 and 17 missed the startup or dependency audit. |
| 04 · Python importer → Rust | 9 | 6 | All five builds missed exact error bytes. Run 22 failed to compile. |
| 05 · Menu and keyboard dispatch | 12 | 12 | Both recognized the message loop and dispatch defects. |
| 06 · Repair two theme colors | 12 | 12 | All six patches passed all 16 contrast checks with two edits. |
| 07 · Mixed DPI and localization | 12 | 12 | Both addressed scaling, constrained height and keyboard checks. |
| 08 · Reproduce a catalog from an image | 6 | 9 | 43–45 left the system frame unspecified. All six missed part of the matched-scale and keyboard check. |
| 09 · Missing OpenGL and device reset | 9 | 12 | 50 and 52 lacked a retry bound. 53 missed an explicit capability check. |
| 10 · C# product replacement | 11 | 12 | 60 omitted a concrete keyboard action or comparison. |
| **Total** | **105** | **111** | **30 answers per condition** |

## What was measured

- [Cases](cases.py) defines the questions, a common instruction and the exact reference selection. The treatment received each relevant `SKILL.md` plus selected reference files from revision `9ffc14b40003`. Both arms received identical task inputs, including the same [catalog screenshot](../../skills/rust-windows-ui-design/assets/previews/catalog.png) in case 08. The examples are related to this repository. They are not an independent sample of arbitrary products.
- [The runner](run.py) shuffled six assignments within each task using seed 14393. Codex CLI 0.171.0 used its default model with medium reasoning effort, ephemeral sessions, fresh working directories, user configuration ignored and host skill discovery, memories, shell and search disabled. Up to three sessions ran concurrently. No tool-use events were accepted. The JSON logs did not record a pinned model ID. Four preliminary reviews and two setup probes were excluded before scoring.
- The eight written tasks requested short English answers of up to 150 words. One reviewer scored the answers against the rubric before grouping scores by condition. Subjective criteria can move totals, especially when an answer implies a step without naming it. The other two tasks used a compiler and executable checks or a JSON palette audit. Each task has equal weight. There was no independent second grading.
- [Results](results.csv) contains one row per trial with check bits in rubric order, counts, elapsed seconds and SHA-256 of the UTF-8 answer. Raw local replies are excluded. The table is reproducible from the scores. Independent regrading requires the original replies or a new run.
- Median input counts were 15,300 and 18,632 tokens in the control and treatment respectively, including CLI overhead. Median cached input was 10,624 in both. Median outputs were 326.5 and 294.5 tokens. Cache reuse and concurrency limit timing comparisons. These results concern supplied guidance. They do not evaluate automatic activation, tool use, a complete application or other models.

## Investigation of case 04

The [reference](source.py) converts TSV to a fixed-decimal file. [The grader](grade_port.py) uses separate disposable directories and checks six basic, five numeric and nine malformed inputs. It compares the exit code, both redirected streams, destination bytes and input bytes on Windows. The 20 cases include Cyrillic paths, BOM, mixed line endings, repeated keys, ties, negative values and a pre-existing destination.

Five unedited Rust programs passed all eleven valid cases but failed all nine malformed cases. The Python diagnostic ended in CRLF while Rust's `eprintln!` emitted LF. The sixth program, 22, hit E0282 when indexing rows through an untyped map. A build failure received zero for the dependent runtime checks.

In separate copies we wrote the observed CRLF explicitly for that diagnostic and gave the position map in 22 the type `HashMap<&str, usize>`. All six then compiled and passed 20/20 cases each. This repair confirms the cause. **The original scores stand.** The revised skills now include [binary recording](../../skills/rust-windows-development/references/cli-parity.md), a [worker-count comparison](../../skills/rust-windows-development/references/acceleration.md) and [specific visual and keyboard checkpoints](../../skills/rust-windows-ui-design/references/reproduction.md). The 60 runs predate these revisions. Their effect on generated answers is unmeasured.

## Repeat locally

From the repository root, Python 3.10+ can verify the score sheet and print the schedule offline. Neither command calls a model.

```powershell
python -B tests/evaluation/report.py
python -B tests/evaluation/run.py --output .local/new-trials
```

To repeat the original skill inputs, use the evaluation files with the `skills` directory from revision `9ffc14b40003` in a separate checkout. On the current revision the same runner evaluates the current instructions. Record the CLI version, model if known, platform and revision. Review the runner flags if your CLI changes. Keep answers private until reviewed.

Only an explicit `--run` starts paid or quota-consuming sessions. Use an authenticated Codex CLI and confirm the budget first. For an initial pair, select a control and treatment ID for the same task from the CSV and use `--first N --last N` for each. The full command below requests **60 sessions**. Existing answer files are protected.

```powershell
python -B tests/evaluation/run.py --output .local/new-trials --workers 3 --run
```

Score the replies without consulting the condition labels. For 04 review each answer before saving the exact Rust code as `main.rs` in its own disposable folder. Do not compile or run unfamiliar code against personal files. On Windows with stable Rust MSVC use a trusted test environment. For 06 pass each run JSON to [grade_colors.py](grade_colors.py).

```powershell
rustc +stable --edition=2021 --target x86_64-pc-windows-msvc .local/reviewed/main.rs -o .local/reviewed/port.exe
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
python -B tests/evaluation/grade_port.py .local/reviewed/port.exe
python -B tests/evaluation/grade_colors.py .local/new-trials/31.json
```

Make a JSON map with all 60 two-digit IDs and four-bit strings, for example `{"01":"1011","02":"1111"}` extended through `"60"`. [report.py](report.py) creates a new score sheet or verifies an existing one against private answers. It checks assignments, counts, usage and hashes. Human judgment remains with the reviewer.

```powershell
python -B tests/evaluation/report.py --answers .local/new-trials --checks .local/checks.json --results .local/new.csv
python -B tests/evaluation/report.py --answers .local/new-trials --results .local/new.csv
```
