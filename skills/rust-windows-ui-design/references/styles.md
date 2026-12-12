# Style profiles and reference matching

Pick a base by evidence. Existing product conventions and explicit instructions outrank these presets. Each profile is an original interpretation. The numbers in [profiles.json](../assets/transfer-queue/profiles.json) are starting values in 96-DPI units, not official platform specifications. See [theme workflow](tokens.md) for validation and a runnable sample.

## Clarify the layer by reading the request

- “Like Everything, File / Edit / View” usually specifies [system chrome and a command menu](native-menu.md). Keep the actual title bar and the requested headings. Reproduce the user's workflow with their own actions and content.
- “Looks like XP / Windows 7” identifies an era. Ask about runtime support only if ambiguous and consequential. Styling on Windows 10 does not install historical system themes. A stock control follows the running OS. For closer resemblance style selected client areas, retain correct semantics and explain which surfaces remain system-owned.
- “Windows 11 look on 1607” keeps the 1607 API floor. Use restrained rounding, opaque layers, light borders and a selection marker. Keep DWM effects optional. A request for WinUI 3 itself conflicts with 1607. Explain the constraint and offer a compatible rendering path in the existing stack.
- “Bootstrap / Tailwind style” alone does not authorize a WebView, new runtime, Node pipeline or framework rewrite. [Bootstrap variables](https://getbootstrap.com/docs/5.3/customize/css-variables/) can inspire semantic roles. [Tailwind utilities](https://tailwindcss.com/docs/styling-with-utility-classes) allow many visual outcomes. Ask for a reference only when exact matching matters. When actual web technology is requested, check the existing web surface, deployment and offline runtime separately.
- A macOS reference can determine content hierarchy and surface treatment on Windows. Preserve Windows key bindings, native system menu and caption by default. Discuss the trade-offs if exact custom chrome is essential. The mock gallery's controls operate inside the example only.

## Recipes

| Profile and ID | Defining treatment | Retain when adapting to Windows |
| --- | --- | --- |
| Windows Classic · `classic` | Square grouped controls, system colors, compact menu and status strip, clear borders. Use a selection highlight plus keyboard focus. | Prefer actual Win32 controls for familiar behavior. Keep system metrics if the visual theme differs. |
| Windows XP · `xp` | Saturated blue band, warm neutral task area, narrow gaps and a restrained bevel on primary actions. | Keep the bright band in client content when using system chrome. Avoid stacking a second caption. A dark theme is a modern interpretation. |
| Windows 7 · `win7` | Subtle cool gradient on command surfaces, square report rows, restrained tint and a thin selection outline. | Use an opaque alternative to glass. Preserve selection and menu wrapping at 125% and 150%. |
| Windows 10 · `win10` | Flat square fields, left-aligned headings, sections separated by spacing, narrow accent bar for current navigation. | Retain distinct input edges, focus outlines and active versus inactive rows. |
| Windows 11 · `win11` | Layered neutral surfaces, small control corners, somewhat larger panel corners, accent on the repeated action. See [geometry guidance](https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/geometry). | Group related settings into one surface. Use solid colors on 1607. Do not assume a modern font or title-bar API. |
| macOS inspired · `macos` | Quiet sidebar, compact grouped actions, centered document title where appropriate, short separators and subtle depth. | Use available Windows fonts. Keep Ctrl shortcuts and a discoverable Windows close action. |
| Bootstrap inspired · `bootstrap` | Aligned labels, outlined fields, strong primary button, contextual feedback near the field, clear table headers. | Map meaning to native control states. Show errors in words. Cap maximum form width and stack labels on narrow screens. |
| Tailwind inspired · `tailwind` | In this preset, slate neutrals, indigo active states, a four-unit rhythm, deliberate border and type-weight steps. | Map spacing and colors to shared roles. If a supplied screenshot differs, match that visual system instead of forcing indigo. |
| Material inspired · `material` | Tonal surfaces, prominent active indicator, rounded primary action, explicit supporting text. | Use roundness selectively. Keep dense table cells square and editable. Check keyboard access to all commands. |
| Minimal · `minimal` | One main action and one status, whitespace between groups, very few outlines except inputs and focus. | Preserve progress, recovery, units and secondary commands even if labels must move. |
| Professional Dark · `studio` | Start with dark mode for a studio brief. Muted tools, tabular readouts, one bright active accent and a low-contrast grid. | Reserve color for important signals. Verify cursor visibility, focus and legibility of secondary labels. |
| Paper · `paper` | Warm paper surface, restrained serif heading, terracotta accent, a comfortable reading column. | Keep system typography in fields. Use the serif only where the script and installed fonts support it. |

## A custom reference

Identify the fixed features at a known DPI. Record client versus non-client regions, type roles, row pitch, inset, alignments, radius, border and state colors. Infer missing hover, pressed, focus, disabled, busy and error states using the existing application. Mark inferences. Pick the nearest profile as a starting point or build a new one. Keep tokens by role so dark mode can change contrast without changing geometry.

For an ambiguous request select a low-risk default. A dense file utility starts with a native menu and report list. A consumer settings tool starts with grouped settings and immediate toggles. If the user wants alternatives show the same screen under two approaches and state which gives more visible rows, fewer actions or easier scanning. Always evaluate a long label, a selected item and a recoverable failure.

A screenshot match cannot establish behavior. Use [interaction checks](verification.md) in the actual app. Do not infer that a named style requires exact platform fonts, proprietary assets or nonstandard window controls.
