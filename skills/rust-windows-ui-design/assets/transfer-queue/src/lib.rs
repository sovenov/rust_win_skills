//! Interactive layout specimen with synthetic data. No files are transferred.
mod view;
use std::{
    io,
    ptr::{null, null_mut},
};
use view::*;
use windows_sys::{
    core::w,
    Win32::{
        Foundation::*,
        Graphics::Gdi::*,
        System::LibraryLoader::GetModuleHandleW,
        UI::{
            Accessibility::{HCF_HIGHCONTRASTON, HIGHCONTRASTW},
            Controls::*,
            HiDpi::*,
            Input::KeyboardAndMouse::*,
            Shell::{DefSubclassProc, RemoveWindowSubclass, SetWindowSubclass},
            WindowsAndMessaging::*,
        },
    },
};

// windows-sys aliases GetWindowLongPtrW to GetWindowLongW on 32-bit Windows.
#[cfg(target_pointer_width = "32")]
type Flags = i32;
#[cfg(target_pointer_width = "64")]
type Flags = isize;
const PAUSED: Flags = 1;
const DARK_MODE: Flags = 2;
// Low bits retain the live queue state. The remaining bits select a profile
// by one-based index. Zero keeps the original transfer queue palette.
const PROFILE_FIRST: usize = 400;
const STYLE: u32 = WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN;

// In WM_KEYDOWN, bit 30 records the previous key state.
fn first_press(flags: LPARAM) -> bool {
    flags & (1 << 30) == 0
}

#[test]
fn holding_enter_activates_once() {
    let downs = [0x001c0001, 0x401c0001, 0x401c0002];
    assert_eq!(downs.into_iter().filter(|&lp| first_press(lp)).count(), 1);
}

// The preview switch exercises the system palette without changing Windows.
thread_local! {
    static PREVIEW: std::cell::Cell<bool> = const {std::cell::Cell::new(false)};
}
fn high_contrast() -> bool {
    let mut info = HIGHCONTRASTW {
        cbSize: size_of::<HIGHCONTRASTW>() as u32,
        ..Default::default()
    };
    PREVIEW.with(|v| v.get())
        // SAFETY: The size and writable pointer both describe this local HIGHCONTRASTW.
        || (unsafe { SystemParametersInfoW(
            SPI_GETHIGHCONTRAST,
            info.cbSize,
            (&mut info as *mut HIGHCONTRASTW).cast(),
            0,
        ) } != 0
            && info.dwFlags & HCF_HIGHCONTRASTON != 0)
}

// SAFETY: These HWNDs belong to this UI thread. GWLP_USERDATA stores only
// integer flags, so nested message dispatch never aliases a mutable reference.
unsafe fn current(hwnd: HWND) -> View {
    // SAFETY: The queue owns the integer flags. GetClientRect writes one local RECT without
    // retaining it.
    unsafe {
        let flags = GetWindowLongPtrW(hwnd, GWLP_USERDATA);
        let mut rect = RECT::default();
        GetClientRect(hwnd, &mut rect);
        View {
            width: rect.right,
            high_contrast: high_contrast(),
            height: rect.bottom,
            dpi: GetDpiForWindow(hwnd).max(96) as i32,
            paused: flags & PAUSED != 0,
            dark: flags & DARK_MODE != 0,
            profile: ((flags >> 2) as usize)
                .checked_sub(1)
                .and_then(|i| PROFILES.get(i))
                .copied(),
        }
    }
}

unsafe fn layout(hwnd: HWND) {
    // SAFETY: All child handles belong to this UI thread. MoveWindow can re-enter with only
    // a copied View alive.
    unsafe {
        let view = current(hwnd);
        for id in SUMMARY..=LAST_ROW {
            let child = GetDlgItem(hwnd, id);
            if !child.is_null() {
                let r = view.section(id);
                MoveWindow(child, r.left, r.top, r.right - r.left, r.bottom - r.top, 1);
                InvalidateRect(child, null(), 0);
            }
        }
        for id in [THEME, ACTION] {
            let r = view.button(id);
            let child = GetDlgItem(hwnd, id);
            if !child.is_null() {
                MoveWindow(child, r.left, r.top, r.right - r.left, r.bottom - r.top, 1);
            }
        }
        InvalidateRect(hwnd, null(), 0);
    }
}

fn outer(w: i32, h: i32, dpi: i32, menu: bool) -> io::Result<RECT> {
    let mut r = RECT {
        left: 0,
        top: 0,
        right: scale(w, dpi),
        bottom: scale(h, dpi),
    };
    // SAFETY: r is exclusively borrowed for this synchronous conversion.
    unsafe {
        if AdjustWindowRectExForDpi(&mut r, STYLE, i32::from(menu), 0, dpi as u32) == 0 {
            return Err(io::Error::last_os_error());
        }
    }
    Ok(r)
}

unsafe fn sync_captions(hwnd: HWND) {
    // SAFETY: Each string is NUL terminated and kept alive until the synchronous call
    // returns. No shared state is borrowed across a focus change.
    unsafe {
        let view = current(hwnd);
        let theme = GetDlgItem(hwnd, THEME);
        if theme.is_null() {
            return;
        }
        if view.high_contrast && GetFocus() == theme {
            SetFocus(GetDlgItem(hwnd, ACTION));
        }
        EnableWindow(theme, i32::from(!view.high_contrast));
        for id in SUMMARY..=LAST_ROW {
            let text: Vec<_> = view.accessible_text(id).encode_utf16().chain([0]).collect();
            let child = GetDlgItem(hwnd, id);
            if child.is_null() {
                continue;
            }
            SetWindowTextW(child, text.as_ptr());
            InvalidateRect(child, null(), 0);
        }
        for id in [THEME, ACTION] {
            let caption: Vec<_> = view.caption(id).encode_utf16().chain([0]).collect();
            let child = GetDlgItem(hwnd, id);
            if child.is_null() {
                continue;
            }
            SetWindowTextW(child, caption.as_ptr());
            InvalidateRect(child, null(), 0);
        }
        InvalidateRect(hwnd, null(), 0);
    }
}

// Paint each real static control in its own bounds. Let the system supply the
// accessible text provider, hit testing and remaining control behavior.
unsafe extern "system" fn section_proc(
    hwnd: HWND,
    msg: u32,
    wp: WPARAM,
    lp: LPARAM,
    id: usize,
    _data: usize,
) -> LRESULT {
    // SAFETY: The subclass ID identifies a live child section. Use the paint DC inside the
    // callback and remove this subclass at teardown.
    unsafe {
        let render = |dc: HDC| {
            if dc.is_null() {
                return;
            }
            let mut r = RECT::default();
            GetClientRect(hwnd, &mut r);
            let view = current(GetParent(hwnd));
            buffered(dc, r.right, r.bottom, |target| {
                draw_section(target, view, id as i32, r)
            });
        };
        match msg {
            WM_ERASEBKGND => return 1,
            WM_PAINT => {
                let mut paint = PAINTSTRUCT::default();
                render(BeginPaint(hwnd, &mut paint));
                EndPaint(hwnd, &paint);
                return 0;
            }
            WM_PRINTCLIENT => {
                render(wp as HDC);
                return 0;
            }
            WM_NCDESTROY => {
                RemoveWindowSubclass(hwnd, Some(section_proc), id);
            }
            _ => {}
        }
        DefSubclassProc(hwnd, msg, wp, lp)
    }
}

// Build a real keyboard-accessible menu. The attached root owns its submenu.
unsafe fn attach_styles(hwnd: HWND) -> io::Result<()> {
    // SAFETY: Only successfully attached submenus transfer to the parent. Destroy the
    // unowned menu on each failure before returning.
    unsafe {
        let root = CreateMenu();
        if root.is_null() {
            return Err(io::Error::last_os_error());
        }
        let build = || -> io::Result<()> {
            let sub = CreatePopupMenu();
            if sub.is_null() {
                return Err(io::Error::last_os_error());
            }
            if AppendMenuW(root, MF_POPUP, sub as usize, w!("&Оформление")) == 0 {
                let error = io::Error::last_os_error();
                DestroyMenu(sub);
                return Err(error);
            }
            for (i, p) in PROFILES.iter().enumerate() {
                let name: Vec<_> = p.name.encode_utf16().chain([0]).collect();
                if AppendMenuW(sub, MF_STRING, PROFILE_FIRST + i, name.as_ptr()) == 0 {
                    return Err(io::Error::last_os_error());
                }
            }
            if SetMenu(hwnd, root) == 0 {
                return Err(io::Error::last_os_error());
            }
            Ok(())
        };
        let result = build();
        if result.is_err() {
            DestroyMenu(root);
        }
        result
    }
}

unsafe fn select_profile(hwnd: HWND, index: usize) {
    let Some(p) = PROFILES.get(index) else {
        return;
    };
    let selection = ((index + 1) as Flags) << 2;
    // SAFETY: The checked profile index fits in the window flags. The title is NUL
    // terminated and borrowed only during SetWindowTextW.
    unsafe {
        let retained = GetWindowLongPtrW(hwnd, GWLP_USERDATA) & (PAUSED | DARK_MODE);
        SetWindowLongPtrW(hwnd, GWLP_USERDATA, selection | retained);
        CheckMenuRadioItem(
            GetSubMenu(GetMenu(hwnd), 0),
            0,
            (PROFILES.len() - 1) as u32,
            index as u32,
            MF_BYPOSITION,
        );
        let title: Vec<_> = format!("{} · Rust Windows UI Design", p.name)
            .encode_utf16()
            .chain([0])
            .collect();
        SetWindowTextW(hwnd, title.as_ptr());
        layout(hwnd);
        sync_captions(hwnd);
    }
}

// SAFETY: Registered only on the class below. The OS provides each message's
// documented pointers for the duration of the call. Copy values before re-entry.
unsafe extern "system" fn proc(hwnd: HWND, msg: u32, wp: WPARAM, lp: LPARAM) -> LRESULT {
    // SAFETY: Only the registered UI thread dispatches these messages. OS pointers are
    // message-specific and never retained past the callback.
    unsafe {
        match msg {
            WM_COMMAND
                if lp == 0
                    && (PROFILE_FIRST..PROFILE_FIRST + PROFILES.len()).contains(&wp)
                    && !GetMenu(hwnd).is_null() =>
            {
                select_profile(hwnd, wp - PROFILE_FIRST);
            }
            WM_COMMAND
                if (wp == ACTION as usize || wp == THEME as usize)
                    && lp != 0
                    && lp as HWND == GetDlgItem(hwnd, wp as i32)
                    && IsWindowEnabled(lp as HWND) != 0 =>
            {
                let flag = if wp == ACTION as usize {
                    PAUSED
                } else {
                    DARK_MODE
                };
                SetWindowLongPtrW(
                    hwnd,
                    GWLP_USERDATA,
                    GetWindowLongPtrW(hwnd, GWLP_USERDATA) ^ flag,
                );
                sync_captions(hwnd);
            }
            WM_SETFOCUS => {
                let button = GetDlgItem(hwnd, ACTION);
                if !button.is_null() {
                    SetFocus(button);
                }
            }
            WM_PAINT => {
                let mut paint = PAINTSTRUCT::default();
                let dc = BeginPaint(hwnd, &mut paint);
                if !dc.is_null() {
                    let view = current(hwnd);
                    buffered(dc, view.width, view.height, |mem| draw(mem, view));
                }
                EndPaint(hwnd, &paint);
            }
            WM_PRINTCLIENT if wp != 0 => {
                draw(wp as HDC, current(hwnd));
            }
            WM_DRAWITEM if lp != 0 && (wp == ACTION as usize || wp == THEME as usize) => {
                let item = *(lp as *const DRAWITEMSTRUCT);
                draw_button(
                    item.hDC,
                    current(hwnd),
                    wp as i32,
                    item.rcItem,
                    item.itemState & ODS_SELECTED != 0,
                    item.itemState & ODS_FOCUS != 0,
                );
                return 1;
            }
            WM_GETMINMAXINFO if lp != 0 => {
                let Ok(min) = outer(
                    MIN_WIDTH,
                    HEIGHT,
                    current(hwnd).dpi,
                    !GetMenu(hwnd).is_null(),
                ) else {
                    return DefWindowProcW(hwnd, msg, wp, lp);
                };
                (*(lp as *mut MINMAXINFO)).ptMinTrackSize = POINT {
                    x: min.right - min.left,
                    y: min.bottom - min.top,
                };
            }
            WM_SIZE => layout(hwnd),
            WM_SETTINGCHANGE | WM_SYSCOLORCHANGE | WM_THEMECHANGED | WM_FONTCHANGE => {
                clear_fonts();
                sync_captions(hwnd);
                return DefWindowProcW(hwnd, msg, wp, lp);
            }
            WM_DPICHANGED if lp != 0 => {
                clear_fonts();
                let r = *(lp as *const RECT);
                SetWindowPos(
                    hwnd,
                    null_mut(),
                    r.left,
                    r.top,
                    r.right - r.left,
                    r.bottom - r.top,
                    SWP_NOZORDER | SWP_NOACTIVATE,
                );
                layout(hwnd);
            }
            WM_DESTROY => {
                clear_fonts();
                PostQuitMessage(0);
            }
            _ => return DefWindowProcW(hwnd, msg, wp, lp),
        }
        0
    }
}

/// Run a synthetic queue. The style lab adds a menu without changing file state.
pub fn run(styles: bool) -> io::Result<()> {
    let selected = if styles {
        let id = std::env::args_os()
            .filter_map(|v| v.into_string().ok())
            .find_map(|s| s.strip_prefix("--style=").map(str::to_owned))
            .unwrap_or_else(|| {
                PROFILES
                    .iter()
                    .find(|p| p.id == "win11")
                    .unwrap_or(&PROFILES[0])
                    .id
                    .to_owned()
            });
        PROFILES
            .iter()
            .position(|p| p.id == id)
            .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidInput, "Unknown --style profile"))?
    } else {
        0
    };
    let option = |flag: &str| std::env::args_os().any(|s| s == flag);
    let flags =
        if option("--paused") { PAUSED } else { 0 } | if option("--dark") { DARK_MODE } else { 0 };
    let width = if option("--compact") {
        MIN_WIDTH
    } else {
        WIDTH
    };

    // SAFETY: This single-threaded message pump owns all windows. The class
    // name and cursor live through shutdown. Child HWNDs die with the parent.
    unsafe {
        let instance = GetModuleHandleW(null());
        let class = WNDCLASSW {
            lpfnWndProc: Some(proc),
            hInstance: instance,
            lpszClassName: w!("TransferQueueExample"),
            hCursor: LoadCursorW(null_mut(), IDC_ARROW),
            ..Default::default()
        };
        if RegisterClassW(&class) == 0 {
            return Err(io::Error::last_os_error());
        }
        let window = CreateWindowExW(
            0,
            class.lpszClassName,
            w!("Transfer queue · Preview"),
            STYLE,
            CW_USEDEFAULT,
            CW_USEDEFAULT,
            WIDTH,
            HEIGHT,
            null_mut(),
            null_mut(),
            instance,
            null(),
        );
        if window.is_null() {
            return Err(io::Error::last_os_error());
        }
        PREVIEW.with(|v| v.set(option("--contrast-preview")));
        SetWindowLongPtrW(window, GWLP_USERDATA, flags);
        for id in SUMMARY..=LAST_ROW {
            let child = CreateWindowExW(
                0,
                w!("STATIC"),
                null(),
                WS_CHILD | WS_VISIBLE,
                0,
                0,
                1,
                1,
                window,
                id as HMENU,
                instance,
                null(),
            );
            if child.is_null() {
                let err = io::Error::last_os_error();
                DestroyWindow(window);
                return Err(err);
            }
            if SetWindowSubclass(child, Some(section_proc), id as usize, 0) == 0 {
                DestroyWindow(window);
                return Err(io::Error::other("Cannot create accessible transfer row"));
            }
        }
        for id in [THEME, ACTION] {
            let child = CreateWindowExW(
                0,
                w!("BUTTON"),
                null(),
                WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_OWNERDRAW as u32,
                0,
                0,
                1,
                1,
                window,
                id as HMENU,
                instance,
                null(),
            );
            if child.is_null() {
                let err = io::Error::last_os_error();
                DestroyWindow(window);
                return Err(err);
            }
        }
        if styles {
            if let Err(err) = attach_styles(window) {
                DestroyWindow(window);
                return Err(err);
            }
            select_profile(window, selected);
        }
        let r = match outer(width, HEIGHT, current(window).dpi, styles) {
            Ok(bounds) => bounds,
            Err(err) => {
                DestroyWindow(window);
                return Err(err);
            }
        };
        if SetWindowPos(
            window,
            null_mut(),
            0,
            0,
            r.right - r.left,
            r.bottom - r.top,
            SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE,
        ) == 0
        {
            let err = io::Error::last_os_error();
            DestroyWindow(window);
            return Err(err);
        }
        layout(window);
        sync_captions(window);
        if option("--offscreen") {
            // PrintWindow needs a mapped window. Never focus the test window.
            if SetWindowPos(
                window,
                null_mut(),
                -30000,
                -30000,
                0,
                0,
                SWP_NOZORDER | SWP_NOACTIVATE | SWP_NOSIZE | SWP_SHOWWINDOW,
            ) == 0
            {
                let err = io::Error::last_os_error();
                DestroyWindow(window);
                return Err(err);
            }
        } else {
            ShowWindow(window, SW_SHOW);
        }
        let mut msg = MSG::default();
        loop {
            match GetMessageW(&mut msg, null_mut(), 0, 0) {
                -1 => return Err(io::Error::last_os_error()),
                0 => return Ok(()),
                _ => {}
            }
            if msg.message == WM_KEYDOWN && msg.wParam == VK_RETURN as usize {
                let focus = GetFocus();
                if !focus.is_null() && GetParent(focus) == window {
                    if first_press(msg.lParam) {
                        SendMessageW(focus, BM_CLICK, 0, 0);
                    }
                    continue;
                }
            }
            if IsDialogMessageW(window, &msg) == 0 {
                TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }
        }
    }
}
