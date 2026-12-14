# Visual and interaction regression

Keep separate evidence for client appearance, behavior, accessibility and the target OS. Preserve the original references. Capture private data only with authorization. Store outputs locally outside the skill.

## Establish a baseline

Use the same data, viewport in logical units, zoom, DPI, theme, fonts, OS, locale and state on both sides. Log the exact runtime and revision. Capture the first stable paint, a keyboard-only path, a non-default state, failure and recovery. Test both sides of breakpoints, narrow and wide windows, 100/125/150%, long translated strings and relevant system settings. Compare high contrast against the expected accessible state. Test motion and reduced motion separately.

For an inspected, trusted local prototype use [capture_html.cjs](../scripts/capture_html.cjs) with Node, [Playwright](https://playwright.dev/docs/api/class-browsercontext) and its Chromium installed in an isolated test environment. The helper resolves the playwright package from its location or NODE_PATH. Example from the skill directory with a fresh output directory under an existing private parent:

```powershell
node scripts/capture_html.cjs assets/html-reference/index.html assets/html-reference/plan.json D:\qa\web
```

The [example plan](../assets/html-reference/plan.json) specifies named viewports, device scale factors, CSS selectors and **sequential** states. Start each viewport and scale with a fresh context. Actions are arrays such as `["key","Escape"]`, `["fill","#query",".pdf"]`, `["click","#sort"]`, `["hover","#row"]`, `["visible","#ready"]` and `["hidden","#busy"]`. Prefer observable readiness over sleeps. Assert focus and exact text using measured selectors. Adapt locale, colorScheme, resources and the test clock to the product. Use stable CSS selectors with one match each. The fixture tests two widths, 479/480, three scales, four unique states and a return to the initial state.

The helper reads the local entry directory as a synthetic HTTPS origin. It blocks external routes, WebSockets and service workers, uses offline mode, reduces motion, waits for fonts and images, and records PNGs and selected DOM data. Use only a reviewed static folder with no secrets. This is not isolation for hostile JS or a general dev server. Test external data through reviewed local fixtures. Browser device scale emulates one part of DPI. It cannot test Windows DPI transitions, mixed displays, native input or the actual application runtime.

## Compare against Rust

Use [Save-Window.ps1](../scripts/Save-Window.ps1) on the same client state. Ensure capture dimensions match. Record native rectangles with GetWindowRect and MapWindowPoints or equivalent toolkit instrumentation in physical client pixels. For native metadata use JSON such as `{"scale":1.25,"elements":{"#action":{"visible":true,"bounds":[535,425,145,45]}}}`. Bounds are x, y, width, height. Pass matching selectors. By default every reference selector is required. Optional native text, focus and overflow fields are compared when present in both. Inspect truncation, overlap, layering and missing glyphs visually. A matching rectangle is insufficient.

Run [compare_ui.py](../scripts/compare_ui.py) with Python 3.10+ and Pillow. Use different output names for each diff. The first command requires exact equality. The second demonstrates a **geometry** check for selected controls, allowing all pixel differences and reporting their count. Run additional region checks for small critical items.

```powershell
python scripts/compare_ui.py D:\qa\web\wide-light@1.png D:\qa\wide-light.png --diff D:\qa\changes.png
python scripts/compare_ui.py D:\qa\web\wide-light@1.png D:\qa\wide-light.png --layout D:\qa\web\wide-light@1.json D:\qa\wide-light.png.json --anchors '#theme' '#action' --max-ratio 1
```

Add `--report D:\qa\review.html` for an offline [split view](../assets/comparison.html) with an opacity slider, original images, difference mask and measurements. Open the generated report, not its unfilled template. It embeds both captures and selected selectors. Treat it as sensitive and keep it out of the public repository.

Exit 0 meets the selected thresholds, 1 means differences exceed them, 2 means invalid evidence or inputs. Channel tolerance, maximum fraction of changed pixels and geometry slack default to zero. White pixels in the difference mask mark any channel beyond tolerance. Use `--region X Y W H` for a physical-pixel crop of both equal-size inputs. Bounds in the report are relative to that crop. No resizing, registration, text masking or arbitrary exclusions. Compare stable repeated captures first. Set any justified thresholds before evaluating new changes and retain exact measurements. Report the largest affected regions and all geometry or text failures even if the total fraction is small. Never update expected images as part of a failing comparison.

Finally replay actions using mouse and keyboard. Check order, selection, focus, accessible names, values, enabled state, real persistence and error recovery. Include the exact configurations tested and remaining differences in the handoff.
