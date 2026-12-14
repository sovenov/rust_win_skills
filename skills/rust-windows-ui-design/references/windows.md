# Windows rendering and interaction

## Preserve compatibility while choosing a renderer

Identify the pinned versions, enabled features, runtime, oldest OS, deployment model, input methods and expected content. Before committing to a new framework, build the smallest representative screen with real text, one interactive control and the hardest content. Compare startup, idle behavior, keyboard access, resizing and packaging on the target.

| Approach | Good fit | Evidence to require |
| --- | --- | --- |
| Win32 native controls via [windows-rs](https://github.com/microsoft/windows-rs) | System dialogs, forms, menus, keyboard and assistive technology | Manifest, tab order, font metrics, DPI and theme behavior of each control |
| Native window with custom GDI, Direct2D or DirectWrite areas | Dense tables, graphics, branded views | Resource ownership, device loss or software fallback, text shaping, UI Automation, hit tests |
| Rust toolkit such as egui, iced or Slint | Existing app or reusable cross-platform UI | Exact renderer, window backend, features, runtime and licensing. Demonstrate with the chosen version and target image |
| Web-based surface | Explicit web reuse with an accepted runtime | Verify offline runtime installation, keyboard integration and memory cost on the target edition |

A general Windows badge cannot establish support for build 14393. [WinUI 3](https://learn.microsoft.com/en-us/windows/apps/winui/winui3/) starts at 1809. Use compatible drawing and native controls to express a Fluent-inspired design when the floor is 1607. Treat DWM effects and newer window chrome as optional. Retain native title-bar behavior unless custom chrome is required, including Alt+Space, drag, resize, double click, system menu and high contrast.

## DPI and text

1. Identify the owner of scaling. A toolkit may already supply logical units and monitor scale. Keep a single conversion boundary for layout, drawing, clipping, input and accessibility bounds. Avoid a second scale factor in the renderer.
2. For raw Win32, [declare awareness in the manifest](https://learn.microsoft.com/en-us/windows/win32/sbscs/application-manifests). Under the 2016 WindowsSettings namespace use `<dpiAwareness>PerMonitorV2, PerMonitor</dpiAwareness>`. Windows 1607 uses the second recognized option. V2 starts at 1703. Avoid a direct import of SetProcessDpiAwarenessContext on 1607.
3. At creation use the actual window DPI (GetDpiForWindow on 1607+). For nonnegative logical edges use `(edge * dpi + 48) / 96` with a sufficiently wide intermediate. Compute widths from adjacent rounded edges to avoid cumulative drift. Handle signed monitor coordinates separately. Keep source units unchanged across repeated moves.
4. On [WM_DPICHANGED](https://learn.microsoft.com/en-us/windows/win32/hidpi/wm-dpichanged), copy the suggested rectangle while valid. Apply it with SetWindowPos, refresh metrics and cached resources, reflow children and update hit regions. Anticipate nested resize messages. In v1 the top-level window must drive child layout. Respect existing framework behavior.
5. On 1607 prefer available fonts such as Segoe UI. Check glyph coverage and fallback for variable fonts, private icon glyphs and non-Latin scripts. Measure shaped strings using actual font, locale and available width. Handle grapheme boundaries, ellipsis, bidi text, IME and text scaling. Keep native editable controls unless the product requires a custom editor.

## Map the design to Rust

- Separate an owned view model from painting and system handles. A layout function can take content metrics, viewport and density and return named rectangles. Use the same result to place children and calculate hit targets. Test non-overlap, minimum sizes and keyboard order at fractional scales.
- Release mutable borrows and locks before focus, control updates, SendMessage or other re-entrant calls. Keep painting side-effect free. Apply asynchronous results on the UI thread and reject stale results. Preserve selection when data refreshes. A static view should sleep between events.
- Pair BeginPaint with EndPaint. Paint invalidated regions, cache hot resources by DPI and theme where measured, restore prior GDI selections and release owned objects. On Direct2D recreate device-dependent resources when required. Stress resize and close while rendering.
- Prefer native controls with actual text and roles. Inspect the accessibility tree, including label association, name, role, state, value, action and bounds. For custom content expose the relevant [UI Automation providers](https://learn.microsoft.com/en-us/windows/win32/winauto/uiauto-providersoverview) or the toolkit's accessibility bridge. Painting text does not make it available to a screen reader.
- Keep keyboard focus visible, tab order logical and mnemonics unique. Respect system high contrast, animation and theme changes during execution. Use system brushes in high contrast. Preserve meaning with labels or geometry in addition to color.

For details, see [high DPI on desktop](https://learn.microsoft.com/en-us/windows/win32/hidpi/high-dpi-desktop-application-development-on-windows), [keyboard interactions](https://learn.microsoft.com/en-us/windows/apps/develop/input/keyboard-interactions) and [Windows typography](https://learn.microsoft.com/en-us/windows/apps/design/signature-experiences/typography).

## Select the minimum build before choosing the renderer

Use the product matrix first. Default a new Rust Windows project to Legacy (Windows 10 1607, build 14393). With Extended (1809, 17763) consider newer controls after checking the exact framework version. Modern (22H2, 19045) still needs a Windows 10 fallback for Windows 11 effects. Windows 11 begins at 22000 and the system backdrop attribute requires 22621+. Custom means the specified OS build and architecture. A mockup styled as XP, 7, macOS or Tailwind never changes the target.

For a million records use [virtual list view](https://learn.microsoft.com/en-us/windows/win32/controls/list-view-controls-overview), a page cache bounded in bytes, prefetch near the viewport and a stable ID for focus and selection. Never wait for disk reads in display callbacks. Verify fast scrolling, sort, cancellation, stale-page discard, accessible names, end-of-list navigation and idle wake-ups. Measure on battery and AC with equal work. Stop hidden animations and throttle progress. Long Russian names, CJK, combining marks, emoji and RTL can change both measured width and ordering. Exercise IME composition before committing searches. Use the system locale for displayed dates and numbers while preserving file formats.

Apply [the Win32 interface contracts](https://learn.microsoft.com/en-us/windows/win32/api/errhandlingapi/nf-errhandlingapi-getlasterror) to changed UI bindings. Explain each unsafe block with a specific SAFETY comment, keep foreign buffers valid through the call, snapshot errors immediately when documented, and release all borrows before a call that can synchronously deliver messages. Test failure paths and never let a callback panic across the ABI.
