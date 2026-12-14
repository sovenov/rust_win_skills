//! A minimal desktop window and an optional notification-area entry.
//! All windows belong to one thread. Callbacks never borrow a live Rust model.
use std::{
    io,
    mem::size_of,
    process::ExitCode,
    ptr::{null, null_mut},
    sync::OnceLock,
};
use windows_sys::{
    core::w,
    Win32::{
        Foundation::*,
        Graphics::Gdi::*,
        System::LibraryLoader::GetModuleHandleW,
        UI::{HiDpi::GetDpiForWindow, Shell::*, WindowsAndMessaging::*},
    },
};

const NOTIFY: u32 = WM_APP + 1;
const KEY_SELECT: u32 = NIN_SELECT | 1;
const OPEN: usize = 11;
const EXIT: usize = 12;
static RESTART: OnceLock<u32> = OnceLock::new();

fn shared_icon(resource: u16) -> io::Result<HICON> {
    // SAFETY: NULL requests the current process module, which outlives this call.
    let instance = unsafe { GetModuleHandleW(null()) };
    if instance.is_null() {
        return Err(io::Error::last_os_error());
    }
    // SAFETY: MAKEINTRESOURCE uses the low word of an integer, never a
    // dereferenceable pointer. Windows owns the returned shared icon.
    let icon = unsafe { LoadIconW(instance, std::ptr::without_provenance(resource.into())) };
    if icon.is_null() {
        return Err(io::Error::last_os_error());
    }
    Ok(icon)
}

#[test]
fn missing_icon_returns_loader_error() {
    let Err(error) = shared_icon(0x7ffe) else {
        panic!("Unexpected test resource")
    };
    assert!(matches!(error.raw_os_error(), Some(code) if code != 0));
}

// The shell copies the icon. The resource handle is shared and belongs to Windows.
unsafe fn notify(hwnd: HWND, add: bool) -> bool {
    // SAFETY: This UI thread owns hwnd and icon 1. The shell copies the initialized data
    // and never owns our shared HICON.
    unsafe {
        let mut data = NOTIFYICONDATAW {
            cbSize: size_of::<NOTIFYICONDATAW>() as u32,
            hWnd: hwnd,
            uID: 1,
            uFlags: NIF_ICON | NIF_MESSAGE | NIF_TIP | NIF_SHOWTIP,
            uCallbackMessage: NOTIFY,
            ..Default::default()
        };
        if !add {
            return Shell_NotifyIconW(NIM_DELETE, &data) != 0;
        }
        let Ok(icon) = shared_icon(1) else {
            return false;
        };
        data.hIcon = icon;
        let mut tip = [0u16; 128];
        for (out, c) in tip.iter_mut().zip("Background sample".encode_utf16()) {
            *out = c;
        }
        data.szTip = tip;
        if Shell_NotifyIconW(NIM_ADD, &data) == 0 {
            return false;
        }
        data.Anonymous.uVersion = NOTIFYICON_VERSION_4;
        if Shell_NotifyIconW(NIM_SETVERSION, &data) == 0 {
            Shell_NotifyIconW(NIM_DELETE, &data);
            return false;
        }
        true
    }
}

unsafe fn show(hwnd: HWND) {
    // SAFETY: Both calls use the live top-level window on its creating thread. Neither
    // retains a Rust reference.
    unsafe {
        ShowWindow(hwnd, SW_RESTORE);
        SetForegroundWindow(hwnd);
    }
}

unsafe fn menu(hwnd: HWND, pos: usize) {
    // SAFETY: The popup and its static labels live through the modal call. The detached
    // menu is destroyed exactly once.
    unsafe {
        let popup = CreatePopupMenu();
        if popup.is_null() {
            show(hwnd);
            return;
        }
        let mut pt = POINT {
            x: pos as i16 as i32,
            y: (pos >> 16) as i16 as i32,
        };
        if pt.x == -1 && pt.y == -1 {
            GetCursorPos(&mut pt);
        }
        if AppendMenuW(popup, MF_STRING, OPEN, w!("&Open")) != 0
            && AppendMenuW(popup, MF_STRING, EXIT, w!("E&xit")) != 0
        {
            SetForegroundWindow(hwnd);
            TrackPopupMenu(popup, TPM_RIGHTBUTTON, pt.x, pt.y, 0, hwnd, null());
            PostMessageW(hwnd, WM_NULL, 0, 0);
        } else {
            show(hwnd);
        }
        DestroyMenu(popup);
    }
}

// SAFETY: registered only on this class. Use OS-owned pointers within the message.
unsafe extern "system" fn window(hwnd: HWND, msg: u32, wp: WPARAM, lp: LPARAM) -> LRESULT {
    // SAFETY: Window messages use the registered ABI. Copy the WM_DPICHANGED rectangle
    // before dispatch. Pair painting within this callback.
    unsafe {
        match msg {
            WM_COMMAND if lp == 0 && wp == OPEN => show(hwnd),
            WM_COMMAND if lp == 0 && wp == EXIT => {
                DestroyWindow(hwnd);
            }
            NOTIFY if (lp as u32 >> 16) == 1 => match lp as u16 as u32 {
                NIN_SELECT | KEY_SELECT => show(hwnd),
                WM_CONTEXTMENU => menu(hwnd, wp),
                _ => {}
            },
            WM_DPICHANGED if lp != 0 => {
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
            }
            WM_PAINT => {
                let mut ps = PAINTSTRUCT::default();
                let dc = BeginPaint(hwnd, &mut ps);
                if !dc.is_null() {
                    let mut r = RECT::default();
                    GetClientRect(hwnd, &mut r);
                    SetTextColor(dc, GetSysColor(COLOR_WINDOWTEXT));
                    SetBkMode(dc, TRANSPARENT as i32);
                    DrawTextW(
                        dc,
                        w!("Ready. Close this window to exit."),
                        -1,
                        &mut r,
                        DT_CENTER | DT_VCENTER | DT_SINGLELINE | DT_END_ELLIPSIS,
                    );
                }
                EndPaint(hwnd, &ps);
            }
            WM_DESTROY => {
                if RESTART.get().is_some() {
                    notify(hwnd, false);
                }
                PostQuitMessage(0);
            }
            _ if RESTART.get() == Some(&msg) => {
                // Never leave the app stranded without an icon or window.
                if !notify(hwnd, true) {
                    show(hwnd);
                }
            }
            _ => return DefWindowProcW(hwnd, msg, wp, lp),
        }
        0
    }
}

unsafe fn run(tray: bool, smoke: bool) -> io::Result<()> {
    // SAFETY: The process module owns the class and icon. The window has no borrowed
    // creation parameter. The pump dispatches only retrieved messages.
    unsafe {
        let class = WNDCLASSW {
            lpfnWndProc: Some(window),
            hInstance: GetModuleHandleW(null()),
            hIcon: shared_icon(1)?,
            hCursor: LoadCursorW(null_mut(), IDC_ARROW),
            hbrBackground: GetSysColorBrush(COLOR_WINDOW),
            lpszClassName: w!("RustStarter"),
            ..Default::default()
        };
        if RegisterClassW(&class) == 0 {
            return Err(io::Error::last_os_error());
        }
        let hwnd = CreateWindowExW(
            0,
            class.lpszClassName,
            w!("Windows starter"),
            WS_OVERLAPPEDWINDOW,
            CW_USEDEFAULT,
            CW_USEDEFAULT,
            480,
            240,
            null_mut(),
            null_mut(),
            class.hInstance,
            null(),
        );
        if hwnd.is_null() {
            return Err(io::Error::last_os_error());
        }
        let dpi = GetDpiForWindow(hwnd).max(96) as i32;
        if SetWindowPos(
            hwnd,
            null_mut(),
            0,
            0,
            480 * dpi / 96,
            240 * dpi / 96,
            SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE,
        ) == 0
        {
            let error = io::Error::last_os_error();
            DestroyWindow(hwnd);
            return Err(error);
        }
        if smoke {
            // Link, create and dispatch teardown without requiring Explorer in CI.
            if PostMessageW(hwnd, WM_CLOSE, 0, 0) == 0 {
                let error = io::Error::last_os_error();
                DestroyWindow(hwnd);
                return Err(error);
            }
        } else if tray {
            let restart = RegisterWindowMessageW(w!("TaskbarCreated"));
            if restart == 0 || RESTART.set(restart).is_err() || !notify(hwnd, true) {
                DestroyWindow(hwnd);
                return Err(io::Error::other("Cannot create notification icon"));
            }
        } else {
            ShowWindow(hwnd, SW_SHOW);
        }
        let mut msg = MSG::default();
        loop {
            match GetMessageW(&mut msg, null_mut(), 0, 0) {
                -1 => return Err(io::Error::last_os_error()),
                0 => return Ok(()),
                _ => {
                    TranslateMessage(&msg);
                    DispatchMessageW(&msg);
                }
            }
        }
    }
}

pub fn start(tray: bool) -> ExitCode {
    let smoke = std::env::args_os().skip(1).any(|s| s == "--smoke");
    // SAFETY: one call per process, one message pump, class and shared resources
    // live until process exit. No borrowed state survives a reentrant call.
    unsafe {
        if let Err(error) = run(tray, smoke) {
            if !smoke {
                let message: Vec<_> = error.to_string().encode_utf16().chain([0]).collect();
                MessageBoxW(
                    null_mut(),
                    message.as_ptr(),
                    w!("Startup failed"),
                    MB_OK | MB_ICONERROR,
                );
            }
            return ExitCode::FAILURE;
        }
    }
    ExitCode::SUCCESS
}
