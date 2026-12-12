# Smooth rendering on fast and slow PCs

Choose a concrete interaction, a repeatable input or scroll trace and a target cadence. Keep content, bounds, DPI, theme, display mode, renderer and power mode fixed between comparable runs. Measure first usable frame, input-to-visible delay, active frame intervals and idle resource use separately. Preserve keyboard access, focus and readable error states at every quality level.

## Keep the idle path cheap

- A form with a native caption, menu and list can stay on native controls. Use the toolkit's event loop. Sleep between changes. Redraw the dirty area after committing a batch. Avoid permanent timers, busy waits, unconditional redraw requests and animations on static screens.
- For long tables, request the visible range plus limited overscan. Retain stable row IDs, selection and scroll anchors. Reuse text layouts and thumbnails with a memory limit and explicit invalidation on DPI, width, font, locale, data or theme changes. Avoid file reads, decoding, long locks and device creation in paint callbacks.
- During a flood of results, budget UI work per frame. Coalesce progress and intermediate visuals, preserve completion, errors and user commands, and discard stale generations. Use a bounded queue and backpressure. Compare the same scroll during indexing with fewer workers, especially on two-core PCs.
- Drive animation by elapsed monotonic time and the renderer's frame scheduling or vsync. Avoid queuing frames far ahead. Suspend decorative motion and periodic paints when minimized or occluded. Keep required background operations running. Redraw current state once when restored. Respect disabled animations and high contrast. Preserve non-animated status feedback.

## Choose and recover the renderer

Keep the current renderer if it meets the target. For a custom canvas, compare the existing path with [Direct2D](https://learn.microsoft.com/en-us/windows/win32/direct2d/direct2d-overview) and DirectWrite where appropriate. Reuse device resources, batch draws and avoid per-frame texture uploads, full-surface copies, synchronous readback and forced flushes. Profile CPU layout and GPU work independently. A GPU will not fix a blocked message loop.

1. Check actual creation, required feature level, formats, alpha mode, text quality and presentation in the shipping app. Record the adapter, session type, driver, backend and fallback reason when available. Do not classify machines by CPU brand, RAM alone or style profile.
2. Keep model, interaction state and CPU-side source data independent of device resources. When Direct2D reports `D2DERR_RECREATE_TARGET`, discard dependent resources and rebuild them on the next valid draw. For removed or reset D3D devices rebuild the complete dependent chain. Handle resize to zero, app shutdown and stale callbacks. Bound retries and avoid a tight loop.
3. Test software rendering explicitly. Options include a software Direct2D target, D3D [WARP](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/directx-warp) where supported or a native/GDI path. WARP consumes CPU. If necessary reduce blur, shadows, translucent layers, sample counts and decorative motion first. Preserve commands, selection, keyboard focus, hit targets, text contrast and DPI correctness. Provide a recoverable error if no supported renderer remains.
4. Exercise actual failure (or inject a failed creation and device loss into a test seam), resize, a DPI change and restore. Compare screenshots of equivalent states and repeat keyboard actions. Avoid changing production drivers or system graphics settings to force a failure.

## Check D3D11 availability

From the skill folder on Windows 10 1607+ in a trusted interactive session use [Test-D3D11.ps1](../scripts/Test-D3D11.ps1). It briefly requests a [D3D11 device](https://learn.microsoft.com/en-us/windows/win32/api/d3d11/nf-d3d11-d3d11createdevice) for the default hardware driver and separately for WARP. PowerShell 5.1 or 7 with Add-Type enabled is required. Use a shell matching the target bitness when checking a particular process architecture.

```powershell
./scripts/Test-D3D11.ps1 | Format-Table Driver,ProcessBits,Created,HResult,FeatureLevel
```

A failed request is recorded with its HRESULT and an empty feature level. A script or interop error leaves the check incomplete. Success covers device creation in that process only, up to the requested 11_1 level. It does not test presentation, a specific adapter, the app's actual renderer or physical GPU performance in a VM.

## Measure frame intervals

Use an existing trace or instrument one consistent event boundary. For example, timestamp consecutive presentations in the same window with a monotonic clock, buffer samples in memory and export adjacent differences after the run. Label the boundary precisely. CPU submission, displayed frames and time spent inside a paint callback are distinct metrics. Separate startup, idle, pauses and different surfaces from a continuous interaction. Do not infer input latency or the number of dropped frames from these intervals.

[frame_times.py](../scripts/frame_times.py) accepts UTF-8 comma-separated data, one finite positive interval in milliseconds per row. Use a decimal point. Extra named columns are ignored. Pass the intended animation rate explicitly. This tiny synthetic trace demonstrates the format.

```csv
interval_ms
43.0
15.5
16.1
18.0
36.0
```

```powershell
python scripts/frame_times.py ./scroll.csv --hz 60 --warmup 1
```

The first interval is excluded here. Four samples remain, two above 1000/60 ms and one above twice that budget. JSON includes the mean rate over total measured time, nearest-rank p50, p95, p99, maximum and the first peak's position (1-based after warmup). Invalid input exits with code 2. Use long enough traces for the tail, repeat runs and retain outliers. Small excesses can reflect jitter or quantization. Look for periodic spikes and match them with timestamps of batch updates, blocking reads or GPU stalls before attributing a cause.

Compare active, idle and minimized periods separately. Sample CPU time, GPU engine activity, memory and redraw counts over equal durations. In the report separate a detected capability, a measured application improvement and an untested hardware scenario.
