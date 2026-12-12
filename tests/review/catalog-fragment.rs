// Excerpt from a Rust 2021 desktop utility built with windows-sys 0.61.
// The rest of the application supplies the HWND, menus and query field.
use windows_sys::Win32::{
    Foundation::{HWND, LPARAM, WPARAM},
    UI::{HiDpi::*, WindowsAndMessaging::*},
};

const FIND: usize = 120;
unsafe fn startup() {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
}
unsafe fn state(window: HWND) -> isize {
    GetWindowLongPtrW(window, GWLP_USERDATA)
}
unsafe fn populate(search: HMENU) {
    let text: Vec<u16> = "Найти…\tCtrl+F\0".encode_utf16().collect();
    AppendMenuW(search, MF_STRING, FIND, text.as_ptr());
}
unsafe fn route(msg: u32, wp: WPARAM, _lp: LPARAM) -> bool {
    msg == WM_COMMAND && wp == FIND
}
unsafe fn pump(mut msg: MSG) {
    while GetMessageW(&mut msg, std::ptr::null_mut(), 0, 0) != 0 {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
}
