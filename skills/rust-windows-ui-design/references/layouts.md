# Choose a task layout independently of a style

The [gallery](../assets/gallery/index.html) applies each layout to the same fictional photo library. Use the selector to isolate changes to the composition. For a production app, choose by the operation the user repeats. Custom and combined layouts are valid.

| Layout | Choose when | Wide layout | Narrow or busy fallback | Regression check |
| --- | --- | --- | --- | --- |
| List and detail | Inspect items repeatedly | Stable collection and resizable detail, visible current record | Move list above detail, collapse to drill-in for long records | Back restores the key, scroll and filter after insertions |
| Classic menu | Many commands and keyboard shortcuts | System caption, [native menus](native-menu.md), search, content, optional status | Let menus wrap and remeasure the client. Reduce secondary columns first. | F10, mnemonics and accelerators reach the same command with correct focus |
| Sidebar | Navigate independent sections | Persistent navigation with a clear current section and titled body | Collapse into a row or named navigation button with focus return | Switching views preserves unfinished edits and the current section |
| Dashboard | Compare a changing measurement | Primary reading, period selector, chart and inspectable values | Replace crowded chart labels with summary and data table | Period, units, denominator and update time change together. Distinguish missing values from zero. |
| Data grid | Repeated comparison or bulk editing | Search and filters, stable headers, right-aligned numbers, selection summary | Freeze key column if supported or provide horizontal scroll and a detail view | Sort numerically. Keep selection by ID, including after refresh. |
| Editor | Long text or code input | Document title, editing surface, local commands, unsaved state | Collapse outline, let the text use the full available width | Undo, IME and caret survive theme changes. Handle unsaved close. |
| Workspace | A canvas dominates the task | Dock tools beside an uninterrupted view, keep active tool and scale visible | Collapse inspectors before sacrificing the main work area | Resize and change DPI during a drag. Check coordinate conversion and capture loss. |
| Single operation | Conversion or short one-step job | Source, parameters, destination, progress, action | Stack labels above values and retain a stable footer | Retry after failure keeps the source, settings and editable values |
| Wizard | Staged choices with dependencies | Step title, visible current choices, validation, back and next | Make only the body scroll. Show a concise review before commit. | Back preserves data, upstream changes invalidate stale dependent choices, finish runs once |
| Tray | Occasional control of background activity | Small status panel near the taskbar with a route to the full app and quit | Clamp to monitor work area and handle different taskbar edges | Check keyboard access, Esc, explicit exit and icon recovery after a shell restart |

## Combining patterns

- File manager with a Windows 7 look. Combine native menus, a resizable tree and a report list. Style the toolbar with `win7`. Preserve Ctrl+F and use stable record keys after sorting. At a smaller width collapse the tree before obscuring file names.
- Password manager with macOS styling. Keep Windows chrome, apply `macos` to sidebar and grouped content and keep sensitive values masked in the detail view. Test with synthetic credentials. Check focus return when switching from detail back to the collection.
- Dense log viewer with a Tailwind reference. Use `tailwind` for token choices, a virtual list for scale, and a detail inspector for long records. Keep severity text in addition to color. Disable auto-scroll while inspecting an older entry.
- Bootstrap-style settings. Choose a sidebar for unrelated sections and a single form for one task. Distinguish immediate toggles from staged form changes. Support Enter only where it is safe to submit.

Measure minimum width from real content. Add the minimum widths and gaps of elements that must coexist, then measure the longest localized labels and the available client height. Use that breakpoint for reflow in logical units. In a toolkit, prefer intrinsic measurement. Test one step on each side at a second DPI. Keep sizing and hit targets driven by the same layout result.
