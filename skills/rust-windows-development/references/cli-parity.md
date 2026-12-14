# Compare a CLI before and after a rewrite

For an existing program first identify which outputs consumers parse. Save a known-good build, the interpreter or runtime version, target architecture and lockfiles. Capture tests in a disposable directory outside both projects. Use the same small synthetic input, locale, timezone, encoding, working directory and pre-existing destination bytes on both sides. Include a successful run, a malformed input after valid data, a permission failure and an interrupted operation where relevant.

Use [record_cli.py](../scripts/record_cli.py) with Python 3.10+ to run **one reviewed local command** per invocation. It inherits the current working directory and environment, with no sandbox. Choose trusted executable paths. Keep credentials and sensitive data out of arguments and recordings. Use mocks for external writes. It redirects stdout and stderr to binary files without a shell. Stdin defaults to EOF. `--stdin file` supplies raw bytes. The default 30-second timeout covers the direct child only. Use a supervised test environment for process trees or unbounded output.

Example in PowerShell inside an empty disposable folder. Replace the skill and program locations. The two invocations below are equivalent stand-ins. Use the actual baseline and candidate for a migration.

```powershell
$skill = 'C:\path\to\rust-windows-development'
$python = (Get-Command python -CommandType Application | Select-Object -First 1).Source
$fixture = 'import sys; sys.stderr.buffer.write(bytes([69,13,10])); sys.exit(2)'
& $python "$skill/scripts/record_cli.py" before -- $python -c $fixture
if ($LASTEXITCODE -ne 0) { throw 'Baseline capture failed' }
& $python "$skill/scripts/record_cli.py" after -- $python -c $fixture
if ($LASTEXITCODE -ne 0) { throw 'Candidate capture failed' }
& $python "$skill/scripts/compare_runs.py" before after
```

A successful recording exits 0 even when the program fails. Inspect `exit.json`, `stdout.bin` and `stderr.bin`. Capture failure returns 2. The comparator rejects folders containing the reserved marker `.record-cli.incomplete`, even inside a larger collection. Use a new folder for every attempt. Compare generated files and state transitions separately, including whether an old destination survived. Run the [snapshot comparison](migration.md) over complete collections with the same case names. A terminal, a file and a pipe can select different behavior. Exercise the actual transport clients use.

## Mistakes a text diff can hide

- A redirected Python diagnostic on Windows can end in CRLF where Rust's `eprintln!` writes LF. Read bytes before decoding. Avoid text mode, `.strip()`, line splitting and shell redirection when checking an exact wire format. If and only if CRLF is contractual, write explicit bytes, for example `std::io::Write::write_all(&mut std::io::stderr().lock(), b"invalid row\r\n")?`. Keep binary output separate from human diagnostics.
- Decide whether a Python dictionary represents ordered output, keyed lookup or both. To preserve insertion order with last-value-wins updates, keep a `Vec<(String, Value)>` and an explicitly typed `HashMap<String, usize>` from key to position. Check first insertion, repeated keys, and stable order. Build a small case on the target compiler before expanding the port. Type inference through indexing can fail even when the algorithm is correct.
- Test decimal ties, negative zero and values near the maximum supported magnitude. Preserve the chosen rounding policy before formatting. Validate every row before truncating an existing destination. Exercise malformed input after a good prefix, including the original line numbers across blank lines.
