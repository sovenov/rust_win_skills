# Find a bottleneck and prove the change

Start with one user-visible symptom. Define the build, backend, OS build, DPI, dataset, power mode, number of windows and duration. Keep these fixed between runs. A guest VM is useful for functional comparisons. Scheduling and virtual graphics can distort latency and throughput. Measure a GPU or physical-device claim on representative hardware.

| Symptom | Experiment | Investigate first |
| --- | --- | --- |
| CPU while idle | Warm up, then compare 30 s idle, minimized and active | Unconditional repaint, polling, timers, animated placeholders |
| Slow launch | Time process creation to the first usable action, record cold and warm separately | Synchronous disk, network, font scans, blocking COM, shaders |
| Resize or scroll stalls | Trace frame time at the same viewport and row count | Repeated text measurement, full list replacement, lock contention |
| Memory growth | Warm up and repeat create/use/destroy for several batches, sample after quiescence | Retained ownership cycles, unbounded channel/cache, handle leaks |
| Audio or real-time glitches | Measure deadline misses separately from meter/UI frame timing | Blocking work and allocation on the critical thread, producer/consumer imbalance |

For workload-specific choices, use [CPU dispatch, parallelism and GPU acceleration](acceleration.md). Record both elapsed time and resource use. Higher utilization alone says little about time to completion or input latency.

## Collect a bounded sample

From the skill directory in Windows PowerShell 5.1 or PowerShell 7, use [Measure-Process.ps1](../scripts/Measure-Process.ps1) on the test app's own PID. It samples an existing process and emits objects. Example with `$app` already holding your test process:

```powershell
$rows = ./scripts/Measure-Process.ps1 -ProcessId $app.Id -Samples 30 -IntervalMs 1000
$rows | Format-Table
$rows | Export-Csv -NoTypeInformation -Path ./idle-before.csv -NoClobber
```

The first row is the baseline. For aggregate CPU use `100 * (last.CpuMs - first.CpuMs) / (last.ElapsedMs - first.ElapsedMs)`. One saturated logical CPU is 100%. Compare private committed bytes with resident working set separately. Counts from [GetGuiResources](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getguiresources) can return zero when unavailable. Check permissions and session before interpreting zero. The script samples one PID only. Account separately for child processes and GPU allocations.

## Isolate the cause

- Profile release builds with symbols as needed. Look at stacks, message counts, allocations and queues before tuning Cargo settings. If timing a workload, report repetitions, median and tail variation. Keep instrumentation identical.
- For a live table, update changed rows by stable ID. Preserve selection, scroll and focus. Coalesce notifications and invalidate once after committing a batch. If suppressing redraw, restore it on failure and avoid showing hidden controls. Avoid forcing synchronous paint while borrowing the model.
- Stop work when hidden where safe. Bound queues and caches by an explicit workload. Recheck correctness under bursts and shutdown. A single higher working-set sample does not establish a leak.
- Record the measured delta with units, workload and remaining confounders. Keep a targeted regression case. If measurements are noisy, label the result inconclusive.
