# From theme values to a Rust view

The [profile source](../assets/transfer-queue/profiles.json) stores twelve independent profiles. Each has an `id`, display name, Russian description, shared metrics and complete light and dark roles. The [offline gallery](../assets/gallery/index.html) uses a generated local bundle. No browser or JSON parser is needed at runtime by the Rust examples. Use only the relevant profile. Keep a product's existing token names if it has a theme system.

## Inspect and export

Open the local HTML in a recent browser with JavaScript. Pick a style, a layout and a theme. Change the selected record, then try another style without losing it. Choose **Снимок Rust** to see the original queue rendered at 96 DPI. These PNGs show the unmodified presets on the same paused task. They do not track edits to the HTML mock-up.

In **Макет → Настроить** choose a role, edit its color for the current theme or change the shared radius. **Скачать JSON** exports both themes and the pair rules. **Сбросить** clears the active override. Custom changes live only in memory until downloaded. Export is disabled for failed pairs. An export preserves its base ID to keep profile-specific drawing such as the XP header. Use a new ID when adding another profile beside the original. The fixed-size demo limits dimensions to keep labels and focus inside its bounds.

From the installed skill directory run [style_profiles.py](../scripts/style_profiles.py) with Python 3.10+ and the standard library. The first command checks all profiles and the gallery bundle. The second prints one profile to stdout. The third reads a downloaded file.

```powershell
python scripts/style_profiles.py
python scripts/style_profiles.py --export win7
python scripts/style_profiles.py --input D:\design\custom-win11.json
```

Exit 0 means the specified checks passed, 1 indicates failed color pairs, 2 indicates invalid input, unknown profile or a stale bundle. The checker requires the full baseline pair list including thresholds. It compares unrounded ratios. For an arbitrary application's palette use [check_contrast.py](../scripts/check_contrast.py) with the separate format described in [verification](verification.md). Check actual gradients, overlay colors and system high contrast in the app.

## Use tokens by role

| Role | Purpose |
| --- | --- |
| `paper` / `surface` | Surrounding work area and primary content. Reserve `line` for decorative separation. |
| `ink` / `muted` | Main text and secondary labels. Muted text still needs sufficient contrast. |
| `accent` / `on_accent` / `pressed` | Active controls and their text. Verify the same foreground against the pressed fill. |
| `tint` / `outline` | Selection and input boundary. Add a separate visible focus treatment. |
| `success` / `danger` / `track` | State plus text or icon, and the unfilled part of a progress bar. |
| `font` / `control` / `radius` / `margin` / `gap` | Base text size, control height, corner radius, outer inset and spacing in logical units at 96 DPI. Scale once. Limit corner radius to half the smaller dimension when drawing. |

Use a typed immutable theme value per window. Resolve style and light/dark choice separately. On change rebuild the resources affected by color, type or DPI, remeasure when dimensions changed and repaint the controls. Preserve focus, scroll, input, selection and pending operations. Use system colors for high contrast even when a branded profile is selected. A separate high-contrast workflow is required for the illustrative painted rows.

## Compare the shipped looks

In the offline gallery, choose **Сравнить** to put two original Rust captures side by side. Pick the first style on the left, the second in the dropdown and switch both themes together. Each caption links to the unscaled PNG through its image. These captures use the same paused data and exclude custom edits. **Высокий контраст** previews an illustrative palette in the interactive mockup. It preserves edited tokens and hides export until you leave the preview. Test actual system colors and native keyboard behavior in the running application.

## Native style lab

Follow [the example prerequisites](fixture.md). Copy the **entire** `assets/transfer-queue` folder including `.cargo` to a fresh working directory. In the copy run:

```powershell
cargo run --release --locked --bin style-lab -- --style=win11
cargo run --release --locked --bin style-lab -- --style=studio --dark --compact --paused
```

Use **Оформление** or F10 and arrows. Pause, change theme and profile and verify the state remains unchanged. Compare [Windows XP](../assets/previews/lab-xp-light.png) and [Studio](../assets/previews/lab-studio-dark.png) with the same data. The system owns the title, border and menu. The queue demonstrates a subset of roles, text size, corner radius, margins and button height. It keeps fixed illustration rows and its own spacing. The gallery additionally illustrates layout and surface choices.

The [entry point](../assets/transfer-queue/src/bin/style-lab.rs) uses the [shared window](../assets/transfer-queue/src/lib.rs), [GDI view](../assets/transfer-queue/src/view.rs) and [build script](../assets/transfer-queue/build.rs). The script converts sRGB hex values into Win32 COLORREFs at build time. For a custom example, first validate the download. Replace `profiles.json` **in the disposable copy only** with the exported JSON, then run `cargo run --locked --release --bin style-lab`. When the default `win11` is absent, the first entry is selected. Check both themes. The original transfer queue still uses its own `palette.json`.

For maintainers updating the source profiles or [component table](components.md), run `python scripts/style_profiles.py --write-gallery` from a development copy of this skill. It regenerates only `assets/gallery/data.js`. Refresh the affected host captures, labels and tests if a profile changes. Keep exports, test outputs and build products outside installed skills.
