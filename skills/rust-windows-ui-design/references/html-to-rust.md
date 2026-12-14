# From a working web prototype to Rust on Windows

Use the supplied design as the reference. A request for “как в этом HTML”, “один в один”, pixel parity or a faithful port rules out opportunistic redesign. Do not replace the design with a gallery preset, flatten controls into a screenshot or quietly turn a native requirement into a browser dependency.

## 1. Establish the source of truth

- If the user wants a prototype first, deliver a working, self-contained HTML/CSS/JS folder. Include local permitted fonts, icons and sample data, stable control IDs, state transitions, a [capture plan](../assets/html-reference/plan.json) and keyboard navigation. Separate demo data and view logic. Stop at the agreed prototype stage when that is the deliverable. Keep its approved revision and reference captures unchanged during the port.
- If supplied files and a screenshot disagree, check viewport, zoom, font availability, theme, state and revision first. Record which reference governs each conflict. With screenshots only, use [observable behavior](reproduction.md). Never infer hidden commands as facts.
- Review the source as untrusted input. Inspect scripts, local dependencies, network access, build hooks and file permissions before execution. Use authorized materials and synthetic data. Avoid unreviewed installs, remote requests, credentials and production endpoints. For an unsafe or incomplete prototype work from static files and supplied renders. Name missing assets and unobserved states.
- Inspect the existing Rust project or agree the delivery constraints for a new one. Record minimum Windows build, architecture, renderer, install/offline policy and whether embedding a browser is acceptable. A requirement for Rust specifies the application language. A requirement for native rendering excludes shipping a web runtime.

## 2. Freeze appearance and behavior

Use [matched captures](visual-checks.md) before implementing. Preserve the actual document viewport, client area, DPI, browser zoom, font files and weights, locale, color scheme and selected state. At 100% browser zoom and 120 DPI, 720 logical units occupy 900 physical pixels. Compare content against the client, recording system chrome separately. A fake title bar in a mockup plus another system title bar in the application is usually an error.

Read the live DOM **after** fonts, data and layout settle. Inspect the cascade, CSS variables and computed values, pseudo-elements, SVG view boxes, raster density, transforms, sticky layers, scroll containers, clipping, focus rings and text baselines. Record which rules actually apply in each state. Inspect animation timing separately from frozen frames. Inspect canvas, shadow DOM and embedded content explicitly when present. A selector inventory alone misses these.

Build a small mapping for each meaningful component. The [queue prototype](../assets/html-reference/index.html) pairs with the [native view](../assets/transfer-queue/src/view.rs) and [event handlers](../assets/transfer-queue/src/lib.rs).

| Reference | Rust target | Invariant or acceptance action |
| --- | --- | --- |
| #progress, #pdf, #wav, #zip | Summary and three named child windows, IDs 201–204 | Same client-relative rectangles, status and accessible row content |
| Grid with size column at 480 CSS px | Conditional column in logical layout | At 479 hide only size, at 480 restore it, keep row order and status |
| #action and #theme | Native buttons 101 and 102 | Tab and Space pause, change theme while paused, resume, return to initial colors and focus |
| CSS variables and fonts | Palette, role and DPI-specific font cache | Preserve weight, line height, contrast and fallback fonts for Cyrillic |

Trace each JS handler through state and side effects. Record input, precondition, resulting order, selection, focus, scroll, emitted command, loading, cancellation, error, retry and persistence. Distinguish test toggles from real work. The sample queue demonstrates state transitions only. A real transfer requires Rust I/O, progress, cancellation and errors.

## 3. Select a path explicitly

**Native Rust.** Prefer the existing toolkit if it can implement the design. Convert design values to logical units, then scale once at the renderer boundary. Map flex grow/shrink, min/max and grid tracks to layout constraints. Preserve natural text sizes and wrapping. Derive a breakpoint from the actual CSS query, including inclusive edges. Compute shared edges before rounding to avoid seams at fractional DPI. Reflow on resize, language, font or DPI changes. Use measured glyph runs, matching weights and vector paths for icons. Check line breaks, truncation, selection and hit rectangles separately. GDI, DirectWrite and Chromium can rasterize the same font differently. For demanding typography test a small DirectWrite sample before porting every screen. Keep system menus, dialogs, IME and accessible controls where compatible with the design. For drawn controls implement keyboard and UI Automation behavior. See [Windows rendering](windows.md).

**Rust host with HTML when explicitly acceptable.** Reusing the reviewed markup and CSS can preserve complex layout. Check runtime availability, offline servicing, startup, memory and renderer version on every target. Microsoft lists [Enterprise 2016 LTSC](https://learn.microsoft.com/en-us/microsoft-edge/webview2/) separately. Confirm the exact OS edition, servicing level, chosen SDK and Runtime, distribution license, supported installation and first launch on the actual minimum image. Do not assume WebView2 is installed or equate every 1607 SKU. Decide on [distribution](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) and handle unavailable runtimes explicitly. Test a complete local install and recovery. Do not silently raise the minimum OS.

Bundle [trusted local assets](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/working-with-local-content) under a dedicated origin. Keep mutable files out of that root. Restrict navigation, popups, frames and downloads. Follow [WebView2 security guidance](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/security). Validate sender origin and every message in Rust, with a small typed command allowlist, bounded inputs, request IDs and explicit permission for file operations. Never expose arbitrary shell, filesystem or script evaluation. Treat rendered strings as data. Keep credentials and authoritative state in Rust. Test navigation away, malformed messages, duplicate replies, browser loss, offline startup and actual tab order between host and content.

## 4. Transfer one complete slice at a time

Port a distinguishing interaction first, including its failure path. Wire Rust commands and state before repeating the layout. Keep stable identities across sorting and filtering, discard stale async replies, avoid blocking the UI thread and restore focus when a modal closes. Preserve existing storage and shortcuts unless a change was requested. Apply the original sequence to both implementations with identical inputs. Carry the requested locale through every check. For example, for Russian set ru-RU in the capture plan and app, use Cyrillic fixture text in both, and check fallback glyphs and truncation on both sides of each breakpoint. For browserless delivery verify that runtime assets and processes are absent from the release.

For each mismatch fix the rule that caused it. Work from viewport and fonts through tracks and edges to spacing, color and decoration. Rerun neighboring widths and states after each change. List remaining deviations with their extent, cause and user impact. “Pixel-identical” requires zero mismatches at the stated dimensions, renderer and state. Report functional equivalence and gaps separately.
