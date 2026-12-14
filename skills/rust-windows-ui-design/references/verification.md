# Verify the interface the user receives

Use a repeatable, non-sensitive fixture. Capture the affected state before and after with the same dataset, locale, state, window bounds and font settings. Identify a user outcome and its observable checks. Choose cases by risk. Avoid a full cross-product for a small change.

| Change | Useful cases | Check |
| --- | --- | --- |
| Spacing or typography | Minimum width and height, default, long Russian text, 100% and 150% | Baselines, reading order, no collisions, intended truncation with access to full values |
| Layout engine or DPI | 96, 120, 144, 168, 192, 240 and 288 DPI geometry tests, then a real mixed-DPI move in both directions | Stable bounds, sharp text, no drift, working edge clicks and popups |
| Theme | Light, dark, system high contrast, active and inactive windows | Contrast in selected, hovered and pressed states, distinguishable focus and errors |
| Commands and dialogs | Mouse, Tab, Shift+Tab, arrows, Space, Enter, Escape, close and reopen | Intentional focus, no double activation, retained edits and accessible names |
| Lists, charts or async work | Empty, loading, partial failure, large data, repeated updates and cancel during close | Stable selection and scroll, no stale writes, responsiveness and idle after completion |

For changes to scrolling, paints, animation or backends, follow [rendering performance](rendering-performance.md). Compare the same interaction and record idle behavior separately.

### Color pair audit

From the skill directory run `python scripts/check_contrast.py assets/transfer-queue/palette.json` with Python 3.10+ (standard library). To check a project, use its own exported or resolved values in a JSON file like this.

```json
{
  "themes": {"light": {"text": "#17223B", "surface": "#F8F9FB"}},
  "pairs": [["text", "surface", 4.5]]
}
```

Each pair lists two token names and a minimum ratio. Specify every foreground plus its **actual adjacent background**, including selected and pressed states. Composite opacity first. Check the least favorable regions of gradients or images separately. Exit 0 passes the listed pairs, 1 means a contrast failure, 2 means invalid input. Compare unrounded values. The script cannot infer which colors the app paints.

Use [WCAG 2.2 contrast](https://www.w3.org/TR/WCAG22/#contrast-minimum) as a design benchmark for desktop tools. Aim for 4.5:1 for ordinary text and 3:1 for qualifying large text and [meaningful non-text information](https://www.w3.org/TR/WCAG22/#non-text-contrast). Verify focus separately. A passing palette alone cannot establish accessibility compliance.

### Window capture

From the skill directory in Windows PowerShell 5.1 or PowerShell 7 on Windows 10 1607+, target the test process you own. Use an unlocked test session, a responsive, non-minimized window and a new output filename. Confirm the window contains only shareable information.

```powershell
# $app is the specific running process under test.
./scripts/Save-Window.ps1 -ProcessId $app.Id -OutFile ./before.png
```

Pass `-WindowHandle` with a decimal HWND for a specific dialog. The owner PID must match. By default the script requests a client-only PNG. Add `-IncludeFrame` for the title bar and attached menu. Popups can be separate windows. Check them interactively. The script uses temporary thread DPI awareness and rejects apparently blank imagery. It never falls back to the whole desktop. [PrintWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-printwindow) is synchronous. Run it in a bounded subprocess for automated tests. Some GPU, occluded or hidden surfaces return blank or partial content. Inspect the image for actual text and controls. Use the application's own capture or a scoped guest screenshot when appropriate. A full desktop can expose unrelated material.

Check hit testing in the actual visible window with unobstructed targets. Programmatic button messages bypass pointer hit testing. Keep focus, caret, animation time and test data stable for pixel comparisons. Use exact equality only within a deterministic environment. Different rasterizers can shift glyph edges.

Report observed results by OS, DPI and action. State whether a check used geometry, a color calculation, window capture, keyboard automation or manual observation. Never describe a rendered mock-up as an executed application.
