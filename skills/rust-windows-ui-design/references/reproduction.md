# Preserve or reproduce an existing interface

## Establish what must match

For an existing app follow a real command to its state owner, renderer and persistence layer before changing the view. Keep the host toolkit, native title bar, identifiers, automation names, localization, shortcuts and navigation conventions unless a change is part of the task. For a redesign separate the intended differences from behaviors to preserve. For a port to Rust preserve the user's workflow even if the toolkit changes.

| Evidence | What it can establish | What to verify separately |
| --- | --- | --- |
| Source, resources and tests | Commands, conditional views, shortcuts, state model | Running layout with real fonts, settings, data and OS theme |
| Runnable app | Observed transitions with known input and initial state | Other versions, inaccessible screens, empty and error paths |
| Video | Ordering, intermediate states and relative timing | Key bindings, omitted interactions, edits, actual latency |
| Screenshot | Visible hierarchy, density, alignment, wording and control state | Hidden controls, actions, DPI, focus order, implementation language and data semantics |

For a functional equivalent with unknown internals, implement from the observable contract. Use independent code, synthetic content and original or authorized assets. Keep familiar OS conventions. Do not present guessed actions as observations. A cropped menu reference fixes its caption and menu treatment, leaving its client area unspecified. When only one screen is known, implement the requested interaction and state the assumptions behind unseen states. Avoid inventing a whole application from a styling cue.

## Record a reference journey

1. Pin OS theme, locale, zoom, monitor DPI, client dimensions and the input dataset. Separate the screen, frame including native menu, and client coordinate spaces. If DPI is known, convert physical pixels to 96-DPI units by multiplying by 96 / DPI. If unknown, anchor proportions to observable controls and verify at a second size. Browser zoom, remote scaling and image resampling can change pixels.
2. Sketch the layout constraints. Identify fixed edges, stretchable panes, separators, scroll owners, column minima, baselines and truncation priorities. For two sizes compare which anchors actually move. Use measured typography and system metrics. Do not embed a screenshot as a functional control.
3. For each key action record initial state → event → visible change → side effect → next focus. Preserve selection by identity through filtering, sorting, dialog cancellation and refresh. Map menu, mouse, context menu and keyboard actions to the same command with the same enabled condition. Check the [native menu](native-menu.md) when the reference uses system chrome.
4. Build a representative path before broad restyling. Port bound values, validation timing and keyboard handling together. For WPF test binding commit on focus loss. For Qt test queued completion after close. For Electron preserve navigation and input composition without depending on browser chrome. Keep original product storage separate in a standalone recreation.
5. Capture comparable states with [Save-Window.ps1](../scripts/Save-Window.ps1) or the renderer's own harness. Compare in the same coordinate space. Align client edges first, then layout, measured text extents, focus, contrast and details. Separate antialiasing, cursor blink and dynamic content from geometry regressions. Never mask a whole area that carries meaningful state.
6. Verify keyboard traversal, screen-reader names, small windows, long translations, high contrast and changed DPI following [verification](verification.md). Report matched, intentionally changed, inferred and untested behavior separately. Use the Development skill for data migration when available.

## Write testable acceptance criteria

For a small-screen recreation include a visual checkpoint at the reference client size and a second at the narrowest usable width. If DPI is unknown, label the assumed scale. Name measurable landmarks, such as distance from the query baseline to the table header and one row pitch. For keyboard support, specify the actual sequence and the expected focus or selection after the transition. In a localized catalog one test could be Ctrl+F → enter a known suffix → select the first result → sort descending. Verify that the same document remains the target of Open. Mark shortcuts as proposed when only hints are visible.

## Example acceptance rows

| Initial state | Event | Expected state | Evidence to collect |
| --- | --- | --- | --- |
| File list, item B selected | Sort descending | B stays selected, visible and targeted by Open | Row ID, scroll position, screenshot |
| Menu open over a filter | Escape | Menu closed, draft and caret restored | Focus owner and query |
| Dirty editor | Close, then cancel | Same document, unsaved mark and input retained | Window still open, no file write |
| Progress active | Transfer fails | Error names the failed item, Retry remains reachable | Keyboard route, error announcement, focus after retry |

Use the rows relevant to the request. For a localized patch, a before/after pair and the affected action often suffice.
