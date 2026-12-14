---
name: rust-windows-ui-design
license: MIT
metadata:
  version: "1.0.0"
description: Design, implement or reproduce a Rust Windows desktop UI from HTML/CSS/JavaScript prototypes, screenshots, video or existing applications. Перенос макета в окно Windows на Rust, дизайн по скриншоту, меню, темы, масштабирование и доступность. Includes Win32, keyboard, DPI and rendering performance. Skip website-only work and nonvisual code.
---

# Rust Windows UI Design

Respect the requested deliverable. For a critique, report concrete findings without editing. For implementation, inspect the real renderer, project constraints, existing styles, focus paths, locale and representative content. Capture a non-sensitive before state when helpful. Keep scope proportional to the change.

When modifying or reproducing a UI, follow [reference and interaction parity](references/reproduction.md). Keep observed commands and state transitions separate from inferred behavior. A visual restyle preserves the app's workflow. A request for a working equivalent includes interaction and recovery. Even a short fidelity specification should name one matched-scale visual comparison and a keyboard path with its expected focus or selection.

For an existing HTML/CSS/JS mockup, **capture the reference before implementation** using [HTML to Rust](references/html-to-rust.md). Preserve the actual assets, states, interactions and breakpoints. For a request to first prototype and later implement, deliver a runnable prototype with stable selectors and a reproducible state map. Do not ship the prototype as the finished application without a working Rust backend.

## Choose the design

1. Identify the main task, the action the user repeats and the information that must survive a small window, failure or increased DPI. For a visual reference, preserve its defining features. For a broad request such as “сделай красиво” use the product's own conventions. For a new app without references start with a quiet Windows profile and choose density by task. Make a reasonable choice and state it. Only ask about consequential conflicts.
2. Decide **layout** and **appearance** separately. Use [layouts](references/layouts.md) for navigation and reflow, [style profiles](references/styles.md) for visual rules and [reference analysis](references/directions.md) for screenshots or comparisons. A style name is a visual goal unless the user requests a specific dependency. Preserve the project's OS floor and framework. A Windows 7 look does not imply a Windows 7 target.
3. Use the relevant rows of [component patterns](references/components.md) and [composition](references/composition.md) for specific controls and states. For a standard caption and menu bar, follow [Classic Windows](references/native-menu.md). Keep focus, selection, timing and command IDs consistent across themes. For alternatives compare the same content and workflow.

## Build and verify

- For implementation use [Windows rendering](references/windows.md) for Rust bindings, text measurement, accessibility and DPI. For a new Windows app default to 1607 (14393), unless the user or the product specifies another floor. Check the [target matrix](references/windows.md) separately from the style. Keep system chrome and shortcuts unless the request requires changes.
- For new interactive views, keep static windows idle and limit work to visible changes. For stutter, animation, large lists, GPU acceleration or weak hardware, use [rendering performance](references/rendering-performance.md). Keep the same actions, focus and legibility on the fallback renderer.
- For theme values or a custom profile use [design tokens](references/tokens.md). The [offline gallery](assets/gallery/index.html) compares the same task across styles and layouts. The [Rust examples](references/fixture.md) show a real menu, an interactive queue and a style selector. Load only what helps the task. Never add the browser gallery to a native product.
- Use [verification](references/verification.md) to test affected states, narrow or translated content, keyboard input and relevant DPI settings. [check_contrast.py](scripts/check_contrast.py) audits supplied color pairs. [Save-Window.ps1](scripts/Save-Window.ps1) captures a test window with optional `-IncludeFrame`. Inspect results visually when possible.

## Acceptance for implemented changes

1. Reproduce the reference operation with the same content and client area. For a fidelity request [compare screenshots and layout](references/visual-checks.md), including a narrow window and a non-default state.
2. Check keyboard focus, scaling, long labels and recovery after failure on the changed path. For large tables or background work include an idle sample and a loaded interaction.
3. Report the user-visible changes, tested actions and limitations. Distinguish an HTML study, a captured Rust window, a token audit and a real target-OS run. Never claim the library or OS behind a style was installed just because the result resembles it.
