# From task to window

## Pick the composition before styling

Write down what the user should see first, what they need to do next, and what must stay visible while they do it. Read representative records, including the longest name and a failure. Start from the user's reference or existing application. Choose one primary arrangement.

| Work pattern | Starting composition | Narrow or busy case |
| --- | --- | --- |
| Single operation, e.g. conversion | Source, destination, summary, action and progress in reading order | Stack fields. Keep cancel and error recovery reachable. |
| Continuous monitoring | Key reading with unit and timestamp, history, inspectable event list | Retain current state and unit. Reduce chart annotations and secondary columns. |
| Reviewing many records | Search and filters above a dense list, optional details pane | Collapse details into a drill-in view. Preserve query, scroll and selection on return. |
| Editing or creative tool | Give the canvas the largest continuous area, group related tools, place properties near selection | Allow panes to collapse. Keep undo and the active tool discoverable. |
| Settings or setup | Short groups organized by user goal with labels and dependencies | Reflow labels above inputs. Scroll the body independently of dialog actions when needed. |

Use small previews for substantially different compositions when exploring a direction. Evaluate all options against the same content, minimum size, repeated actions and keyboard route. For an established app, preserve shortcuts and familiar positions unless a change solves an observed problem.

## Build a visual system

Use the existing theme's values first. For a new compact mouse-and-keyboard tool, these numbers in 96 DPI logical units are a starting point. Adjust by measured text and target device.

| Role | Starting point | Intent |
| --- | --- | --- |
| Inline gaps / related fields / sections | 4–8 / 12–16 / 20–24 | Proximity should make grouping clear before adding chrome |
| Body / secondary / heading | 14 regular / 12–13 regular / 20–26 semibold | Prefer a limited type scale with explicit line heights |
| Desktop action | 32–36 high with 12–16 inset | Expand for touch, translation and text scaling |
| Table row | 28–36 for one line | Align numeric values right and units consistently. Reserve stable status width |
| Icons | 16 or 20 in a larger hit region | Use one family and optical weight. Supply a name and a text label for unfamiliar actions |

Set a small set of semantic roles such as paper, surface, primary text, muted text, accent, on-accent, focus, outline, success and danger. Define them once per theme, including selected and disabled combinations. Let one strong accent signal the main action. Use decoration where it communicates structure. If every group has the same elevation, remove a layer and see whether alignment and spacing suffice.

Consider a distinct product identity through typography, content, icon geometry, chart treatment or layout rhythm. A record editor and an audio workstation need different density. Repeated marketing cards, giant headings and generic dashboard statistics rarely help an operator reading an event table.

## Make states and actions legible

- **Commands** — Name the result, e.g. “Export CSV”. Distinguish normal, hover, pressed, keyboard focus, disabled and busy. Keep focus visible even over selection. Reserve space for progress so actions stay put. Explain why an unavailable command cannot run. Prevent repeated submission. Keep a recovery path.
- **Forms** — Keep labels visible after entry. Put units beside values and a specific fix beside invalid input. Retain the entered value after errors. Choose immediate toggles for instantly reversible changes, checkboxes for staged choices, radio groups for mutually exclusive options. Keep save semantics consistent.
- **Lists** — Treat selection, hover, keyboard focus and sort direction as independent states. Show when filters removed all results and provide a reset. After refresh or sort, track the selected record by stable key. Keep safe access to full truncated values through keyboard and pointer.
- **Progress and errors** — Use determinate progress only with a valid denominator. Show pending, working, completed, cancelled, failed and retrying distinctly. Explain scope and consequence for a destructive action. Offer undo or confirmation proportional to the cost.
- **Dialogs** — Keep Tab inside a modal, focus a sensible first control, make Escape cancel when safe and restore prior focus on close. Do not turn Enter into an accidental destructive default.
- **Motion** — Show the relationship between states. Keep transitions interruptible, respect system animation preferences and stop idle timers. Do not make an animation a prerequisite for action.

## Example review

In an export dialog at 150%, the long folder path pushes “Start export” below the work area. Move the action into a stable footer, let the path consume only remaining width and allow full-path copy. Test a Cyrillic path with spaces, a denied destination, keyboard-only retry, a short window and restored focus. Compare both the final image and actual click targets.
