# Classic Windows • command menus in Rust

Use for a request like “Файл, Правка, Вид, Поиск, Сервис under a standard title bar” or a document-oriented tool with many keyboard commands. Preserve the user's language, established menu order and shortcuts. Confirm which actions actually exist. A reference image identifies the interaction pattern. Keep product artwork and data specific to the new app.

![Catalog with Search open on Windows 10 1607](../assets/previews/catalog-menu.png)

## Implementation path

1. Keep the system frame. For a normal resizable Win32 main window use `WS_OVERLAPPEDWINDOW` with `DefWindowProcW` for unhandled messages. Let Windows own the caption, system menu, border, maximize/restore, snap, minimize and close. Don't draw duplicates in the client. In a toolkit use its native decorations and native Windows menu binding if available. Keep a single event pump.
2. Define stable, distinct nonzero command IDs within 16 bits. Route menu, keyboard, toolbar and context actions to the same command. Model enabled, checked and radio states once. Recompute dynamic state on selection changes or `WM_INITMENUPOPUP`. Check the command again before applying it. Group by the user's tasks. Add History, Bookmarks or Indexing only when the app implements those features. Omit empty groups.
3. For Win32, [build a menu tree](https://learn.microsoft.com/en-us/windows/win32/menurc/using-menus) with `CreateMenu`, `CreatePopupMenu` and `AppendMenuW`. Keep UTF-16 buffers valid during calls. Escape literal ampersands as `&&`. Assign one mnemonic per sibling group in the actual locale, e.g. `&Правка` and `П&оиск`. A tab aligns a visible shortcut label. It does not implement the shortcut.
4. Attach the root using [SetMenu](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setmenu). Destroy unattached trees on failure and any detached menu you own after replacement. The attached tree is released with the window. Redraw the bar after mutations. Keep popup handles pointer-sized, including when passed as `UINT_PTR`.
5. Build and own an accelerator table. Call [TranslateAcceleratorW](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-translateacceleratorw) before normal translation and dispatch. Consume handled messages once, then consider dialog navigation for remaining input. Keep edit shortcuts local to the focused field unless a command explicitly targets the query. Respect IME and keyboard layout. Preserve F10, Alt, Alt+Space and Alt+F4.
6. In [WM_COMMAND](https://learn.microsoft.com/en-us/windows/win32/menurc/wm-command), distinguish the source. With `lParam == 0` the low word of `wParam` identifies the command and the high word is 0 for a menu or 1 for an accelerator. With a control HWND in `lParam` handle the notification separately. An equality test on all of `wParam` loses keyboard commands. `WM_MENUCOMMAND` by position is a different contract.
7. Size using the real client rect after attaching the menu. Pass a true menu flag to `AdjustWindowRectExForDpi`. [Initial frame estimates](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-adjustwindowrectex) can miss rows when a translated bar wraps. Test minimum width, large fonts and DPI changes. Recompute on `WM_SIZE` and `WM_DPICHANGED`. On 1607 check per-monitor v1 behavior and any non-client scaling needs. Preserve system color choices and visible high-contrast selection.

## Run the specimen

Follow [the build instructions](fixture.md). Inspect [catalog.rs](../assets/transfer-queue/src/bin/catalog.rs) for a complete message loop, the shared command route, an edit, a report list and optional status. Compare [the initial window](../assets/previews/catalog.png) and [the open menu](../assets/previews/catalog-menu.png). These are real 96 DPI captures of the Russian example with ten synthetic records on 1607. The example never indexes the disk. It uses the clipboard only on user edit commands.

| Action | Expectation |
| --- | --- |
| Ctrl+F, type `.pdf`, then F3 | Three results. F3 moves selection with wrap. Open Поиск with F10 and arrows and invoke the same command. |
| Ctrl+R, then check the row | Order reverses. The same document remains selected. |
| Вид → Строка состояния | Check mark and footer change together. The list fills the available space. |
| Search for `xyz999`, then Ctrl+N | Empty list, next disabled. Reset returns all ten records and focus to the query. |
| F1, dismiss, F10, arrows, Escape twice | Help is owned by the window. No stray input or accidental command after cancelling. |
| Resize, maximize, restore, minimize and reopen, Alt+F4 | Title buttons remain usable. Content stays clear of wrapped menus. Exit is clean. |

For production, test the actual accessibility tree, reading order, localized mnemonics, editing and user workflows under a standard account. A frame capture may exclude a separate popup. Seeing the caption alone does not prove any shortcut works.
