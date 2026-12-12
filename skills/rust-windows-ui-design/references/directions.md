# Existing design studies and reference review

These [seven studies](../assets/gallery/examples.html) demonstrate combinations. For a new request, choose [appearance](styles.md) independently of [layout](layouts.md). The catalog and queue images come from actual Rust programs. The other five studies are local HTML illustrations. Never ship the gallery as a runtime dependency or assume a browser is available on the target.

| Direction | Use it when | Starting layout in logical units at 96 DPI | Protect under pressure |
| --- | --- | --- | --- |
| [Classic Windows](native-menu.md) | The user requests standard title buttons, a menu bar, keyboard commands or a familiar file utility | Native frame, actual menu, 8–12 inset, query, resizable report list, status | Retain menu navigation and the query. Verify wrapping and popup placement. |
| [Fluent](../assets/previews/study-fluent.png) | Preferences, onboarding or a short sequence of choices | Quiet neutral background, 24 inset, 16 group gap, one accent, labeled switches or select controls | Move control below label on narrow screens. Keep dependencies and save semantics clear. |
| [Minimal](fixture.md) | A single focused task, such as a transfer or conversion | 20–24 inset, one status line, concise rows, one visually strong action | Keep destination, progress and recovery visible. Drop optional metadata first. |
| [Professional](../assets/previews/study-professional.png) | Long editing or review sessions with a persistent collection | 200–260 navigation pane, adjustable divider, detail plus local commands, unsaved indicator | Collapse one pane and retain the last item, scroll, selection and unsaved input. |
| [Dark Studio](../assets/previews/study-studio.png) | A visual or audio canvas with instruments | Deep neutral base, moderate surface contrast, thin grid, one playhead accent and numeric readout | Preserve tool labels, time range and focus. Do not let the display rely on color alone. |
| [Compact](../assets/previews/study-compact.png) | Fast scanning and repeated operations on many rows | 24–30 measured rows, stable headers, tabular numbers, restrained separators | Keep full values accessible. Provide column resize or horizontal scroll before squeezing text. |
| [Dashboard](../assets/previews/study-dashboard.png) | The user needs trend, unit, time range and exception handling together | Main value with unit, chart with named axes, summary and inspectable values | Keep last update and period explicit. Replace a crowded plot with a table or summary. |

## Translate a reference into an implementation

1. Identify the invariant. In a screenshot it may be the native frame and menu order, a recurring column alignment, a large canvas or one-click recovery. Preserve that first. Match density using the intended DPI and real localized strings. Keep one base composition. A Classic menu can sit above a Compact table.
2. Map roles to the existing renderer. Use standard system controls where they already handle accessibility and keyboard behavior. For custom controls define the layout, text measurement, drawing, hit testing, focus, accessible role and keyboard action from the same model. Share action IDs across menus and buttons. See [Windows implementation](windows.md).
3. Establish spacing, typography, icons, color and [state handling](composition.md) on one representative view. Add a second state that changes geometry or meaning. Inspect both at minimum size. Pin only controls that must remain reachable. Let content scroll. Favor measured text over guessed character counts.
4. Check the failure case specific to the direction. For a Classic list restore focus after a popup. For settings show a dependent option becoming unavailable. For a queue retain retry after failure. For an editor cancel navigation with unsaved changes. For a studio test keyboard scrubbing. For a dense grid compare the longest rows. For monitoring distinguish zero, stale, partial and missing data.
5. If the user requests options, compare two or three using **the same task and data**. State the trade-off in visible rows, steps, keyboard access or working area. Do not substitute an accent change for a different composition. When given a clear reference, implement it directly.

## Detail pass

- **Icons.** Use one licensed family or original geometry. A 16-unit glyph can live inside a 32-unit target. Inspect optical centering, baseline, stroke weight and clipping at 100%, 125% and 150%. Keep a visible text fallback for unfamiliar commands and for symbols missing from the oldest system font. Expose names independent of tooltips.
- **Selection and focus.** Use a persistent selection mark plus a separate focus outline. Test inactive windows and simultaneous hover, selection and keyboard focus. Keep a current tool recognizable without relying on a subtle tint.
- **Color.** Use system colors for native chrome. Define semantic tokens for custom surfaces. In dark themes test disabled labels, quiet gridlines and bright status badges on adjacent surfaces. In high contrast use system roles and visible boundaries. See [verification](verification.md).
- **Remove clutter.** If every row has a panel, collapse a layer. If the first screen shows only a title, give space back to the task. If the only way to discover a command is hover, add a menu or label. If a progress animation keeps waking the app after completion, stop the timer.
