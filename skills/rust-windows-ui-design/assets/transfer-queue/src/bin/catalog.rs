//! A real Win32 menu bar, native edit control, report list and keyboard shortcuts.
//! All records are synthetic. This sample never scans the user's filesystem.
#![windows_subsystem = "windows"]
use std::{
    io,
    mem::size_of,
    ptr::{null, null_mut},
};
use windows_sys::{
    core::w,
    Win32::{
        Foundation::*,
        Graphics::Gdi::*,
        System::LibraryLoader::GetModuleHandleW,
        UI::{Controls::*, HiDpi::*, Input::KeyboardAndMouse::*, WindowsAndMessaging::*},
    },
};

const STYLE: u32 = WS_OVERLAPPEDWINDOW | WS_CLIPCHILDREN;
const QUERY: i32 = 101;
const LIST: i32 = 102;
const STATUS: i32 = 103;
const LABEL: i32 = 104;
const CLEAR: u16 = 201;
const EXIT: u16 = 202;
const SELECT: u16 = 203;
const COPY: u16 = 204;
const PASTE: u16 = 205;
const SHOW_STATUS: u16 = 206;
const FIND: u16 = 207;
const NEXT: u16 = 208;
const REVERSE: u16 = 209;
const HELP: u16 = 210;
const DATA: &[(&str, &str, &str)] = &[
    ("Атлас маршрутов.pdf", "Путешествия", "4,2 МБ"),
    ("Бюджет поездки.xlsx", "Путешествия", "126 КБ"),
    ("Заметки со встречи.txt", "Работа", "8 КБ"),
    ("Календарь событий.pdf", "Работа", "412 КБ"),
    ("Макет буклета.svg", "Дизайн", "94 КБ"),
    ("Панорама озера.jpg", "Фотографии", "8,6 МБ"),
    ("План выпуска.md", "Работа", "12 КБ"),
    ("Расписание поездов.pdf", "Путешествия", "730 КБ"),
    ("Схема зала.svg", "Дизайн", "42 КБ"),
    ("Эскизы обложки.png", "Дизайн", "2,7 МБ"),
];

fn wide(s: &str) -> Vec<u16> {
    s.encode_utf16().chain([0]).collect()
}

fn matches(query: &str, reverse: bool) -> Vec<usize> {
    let query = query.trim().to_lowercase();
    let mut ids: Vec<_> = DATA
        .iter()
        .enumerate()
        .filter_map(|(id, (name, folder, _))| {
            (name.to_lowercase().contains(&query) || folder.to_lowercase().contains(&query))
                .then_some(id)
        })
        .collect();
    if reverse {
        ids.reverse();
    }
    ids
}

// Successful AppendMenuW transfers the submenu to the tree. SetMenu transfers
// the finished tree to the HWND. Release any unattached tree on a failed call.
unsafe fn attach_menu(hwnd: HWND) -> io::Result<()> {
    let groups: &[(&str, &[(u16, &str)])] = &[
        (
            "&Файл",
            &[
                (CLEAR, "&Новый поиск\tCtrl+N"),
                (0, ""),
                (EXIT, "В&ыход\tAlt+F4"),
            ],
        ),
        (
            "&Правка",
            &[
                (SELECT, "Выделить &запрос\tCtrl+A"),
                (COPY, "&Копировать запрос"),
                (PASTE, "&Вставить в запрос"),
            ],
        ),
        ("&Вид", &[(SHOW_STATUS, "&Строка состояния")]),
        (
            "П&оиск",
            &[
                (FIND, "&Найти…\tCtrl+F"),
                (NEXT, "&Следующий результат\tF3"),
            ],
        ),
        ("&Сервис", &[(REVERSE, "Обратный &порядок\tCtrl+R")]),
        ("Спр&авка", &[(HELP, "&О каталоге…\tF1")]),
    ];
    // SAFETY: Until SetMenu succeeds we own the menu. A successful append transfers the
    // popup. Item text is copied synchronously.
    unsafe {
        let root = CreateMenu();
        if root.is_null() {
            return Err(io::Error::last_os_error());
        }
        let build = || -> io::Result<()> {
            for &(title, items) in groups {
                let sub = CreatePopupMenu();
                if sub.is_null() {
                    return Err(io::Error::last_os_error());
                }
                if AppendMenuW(root, MF_POPUP, sub as usize, wide(title).as_ptr()) == 0 {
                    let error = io::Error::last_os_error();
                    DestroyMenu(sub);
                    return Err(error);
                }
                for &(id, label) in items {
                    let flags = match id {
                        0 => MF_SEPARATOR,
                        SHOW_STATUS => MF_CHECKED,
                        _ => MF_STRING,
                    };
                    if AppendMenuW(sub, flags, id as usize, wide(label).as_ptr()) == 0 {
                        return Err(io::Error::last_os_error());
                    }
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

fn shortcuts() -> [ACCEL; 6] {
    let ctrl = |key: u8, cmd| ACCEL {
        fVirt: FVIRTKEY | FCONTROL,
        key: key.into(),
        cmd,
    };
    let key = |key, cmd| ACCEL {
        fVirt: FVIRTKEY,
        key,
        cmd,
    };
    [
        ctrl(b'F', FIND),
        ctrl(b'N', CLEAR),
        ctrl(b'A', SELECT),
        ctrl(b'R', REVERSE),
        key(VK_F3, NEXT),
        key(VK_F1, HELP),
    ]
}

unsafe fn checked(hwnd: HWND, cmd: u16) -> bool {
    // SAFETY: The menu belongs to this window. We read state by numeric command ID and
    // retain no handles.
    unsafe {
        let flags = GetMenuState(GetMenu(hwnd), cmd.into(), MF_BYCOMMAND);
        flags != u32::MAX && flags & MF_CHECKED != 0
    }
}

unsafe fn scale(hwnd: HWND, v: i32) -> i32 {
    // SAFETY: GetDpiForWindow only queries the current UI window.
    unsafe { (v * GetDpiForWindow(hwnd).max(96) as i32 + 48) / 96 }
}

// A font remains borrowed by the child windows until they all switch or close.
unsafe fn refresh_font(hwnd: HWND) {
    // SAFETY: Keep the previous owned font until every child has switched. Stored
    // properties are valid until WM_NCDESTROY.
    unsafe {
        let font = CreateFontW(
            -scale(hwnd, 14),
            0,
            0,
            0,
            400,
            0,
            0,
            0,
            DEFAULT_CHARSET.into(),
            0,
            0,
            0,
            0,
            w!("Segoe UI"),
        );
        if font.is_null() {
            return;
        }
        let previous = GetPropW(hwnd, w!("Catalog.Font"));
        if SetPropW(hwnd, w!("Catalog.Font"), font) == 0 {
            DeleteObject(font);
            return;
        }
        for id in [LABEL, QUERY, LIST, STATUS] {
            SendMessageW(GetDlgItem(hwnd, id), WM_SETFONT, font as usize, 1);
        }
        if !previous.is_null() {
            DeleteObject(previous);
        }
    }
}

unsafe fn layout(hwnd: HWND) {
    // SAFETY: Only this thread owns the controls. Queries write into stack RECT values.
    // Layout notifications can re-enter without borrowing the model.
    unsafe {
        let list = GetDlgItem(hwnd, LIST);
        if list.is_null() {
            return;
        }
        let mut rect = RECT::default();
        GetClientRect(hwnd, &mut rect);
        let s = |x| scale(hwnd, x);
        let width = rect.right;
        let bar = if checked(hwnd, SHOW_STATUS) { s(26) } else { 0 };
        MoveWindow(GetDlgItem(hwnd, LABEL), s(10), s(11), s(62), s(24), 1);
        MoveWindow(
            GetDlgItem(hwnd, QUERY),
            s(73),
            s(7),
            (width - s(83)).max(1),
            s(26),
            1,
        );
        MoveWindow(list, 0, s(40), width, (rect.bottom - s(40) - bar).max(1), 1);
        let status = GetDlgItem(hwnd, STATUS);
        MoveWindow(
            status,
            s(10),
            rect.bottom - bar + s(3),
            width - s(20),
            bar,
            1,
        );
        ShowWindow(status, if bar > 0 { SW_SHOWNOACTIVATE } else { SW_HIDE });
        let mut client = RECT::default();
        GetClientRect(list, &mut client);
        let widths = [(client.right - s(244)).max(s(185)), s(148), s(96)];
        for (i, width) in widths.iter().enumerate() {
            SendMessageW(list, LVM_SETCOLUMNWIDTH, i, *width as isize);
        }
        InvalidateRect(hwnd, null(), 1);
    }
}

unsafe fn select_row(list: HWND, index: usize) {
    let row = LVITEMW {
        stateMask: LVIS_SELECTED | LVIS_FOCUSED,
        state: LVIS_SELECTED | LVIS_FOCUSED,
        ..Default::default()
    };
    // SAFETY: The list belongs to this process. LVM_SETITEMSTATE reads the stack structure
    // before SendMessageW returns.
    unsafe {
        SendMessageW(list, LVM_SETITEMSTATE, index, &row as *const _ as isize);
        SendMessageW(list, LVM_ENSUREVISIBLE, index, 0);
    }
}

unsafe fn update(hwnd: HWND) {
    // SAFETY: The edit and list are in-process children. Keep each LVITEMW and UTF-16
    // buffer alive for its synchronous message.
    unsafe {
        let list = GetDlgItem(hwnd, LIST);
        if list.is_null() {
            return;
        }
        let mut buf = [0u16; 257];
        let len = GetWindowTextW(GetDlgItem(hwnd, QUERY), buf.as_mut_ptr(), buf.len() as i32);
        let Some(query) = buf.get(..len as usize) else {
            return;
        };
        let text = String::from_utf16_lossy(query);
        let ids = matches(&text, checked(hwnd, REVERSE));
        // Preserve the selected record by its data ID across sorting and filtering.
        let previous = SendMessageW(list, LVM_GETNEXTITEM, usize::MAX, LVNI_SELECTED as isize);
        let mut old = LVITEMW {
            mask: LVIF_PARAM,
            iItem: previous as i32,
            ..Default::default()
        };
        let keep =
            previous >= 0 && SendMessageW(list, LVM_GETITEMW, 0, &mut old as *mut _ as isize) != 0;
        SendMessageW(list, WM_SETREDRAW, 0, 0);
        SendMessageW(list, LVM_DELETEALLITEMS, 0, 0);
        for (i, &id) in ids.iter().enumerate() {
            let (name, folder, size) = DATA[id];
            for (col, value) in [name, folder, size].iter().enumerate() {
                let mut s = wide(value);
                let mut row = LVITEMW {
                    mask: LVIF_TEXT | if col == 0 { LVIF_PARAM } else { 0 },
                    iItem: i as i32,
                    iSubItem: col as i32,
                    pszText: s.as_mut_ptr(),
                    lParam: id as isize,
                    ..Default::default()
                };
                let msg = if col == 0 {
                    LVM_INSERTITEMW
                } else {
                    LVM_SETITEMW
                };
                SendMessageW(list, msg, 0, &mut row as *mut _ as isize);
            }
            if keep && old.lParam == id as isize {
                select_row(list, i);
            }
        }
        SendMessageW(list, WM_SETREDRAW, 1, 0);
        InvalidateRect(list, null(), 1);
        let summary = if ids.is_empty() {
            "Ничего не найдено. Измените запрос или нажмите Ctrl+N.".to_owned()
        } else {
            format!(
                "Найдено: {} из {}       Ctrl+F — поиск       F3 — далее",
                ids.len(),
                DATA.len()
            )
        };
        SetWindowTextW(GetDlgItem(hwnd, STATUS), wide(&summary).as_ptr());
        EnableMenuItem(
            GetMenu(hwnd),
            NEXT.into(),
            if ids.is_empty() {
                MF_GRAYED
            } else {
                MF_ENABLED
            },
        );
        layout(hwnd);
    }
}

unsafe fn command(hwnd: HWND, id: u16) {
    // SAFETY: The edit and list are children of hwnd. Selected indices come from the same
    // list. No mutable Rust state survives nested dispatch.
    unsafe {
        let edit = GetDlgItem(hwnd, QUERY);
        let list = GetDlgItem(hwnd, LIST);
        match id {
            CLEAR => {
                SetWindowTextW(edit, w!(""));
                SetFocus(edit);
            }
            FIND | SELECT | COPY => {
                SetFocus(edit);
                SendMessageW(edit, EM_SETSEL, 0, -1);
                if id == COPY {
                    SendMessageW(edit, WM_COPY, 0, 0);
                }
            }
            PASTE => {
                SetFocus(edit);
                SendMessageW(edit, WM_PASTE, 0, 0);
            }
            SHOW_STATUS | REVERSE => {
                let check = if checked(hwnd, id) {
                    MF_UNCHECKED
                } else {
                    MF_CHECKED
                };
                CheckMenuItem(GetMenu(hwnd), id.into(), MF_BYCOMMAND | check);
                DrawMenuBar(hwnd);
                if id == SHOW_STATUS {
                    layout(hwnd);
                } else {
                    update(hwnd);
                }
            }
            NEXT => {
                let count = SendMessageW(list, LVM_GETITEMCOUNT, 0, 0);
                if count > 0 {
                    let i = SendMessageW(list, LVM_GETNEXTITEM, usize::MAX, LVNI_SELECTED as isize);
                    SetFocus(list);
                    select_row(list, ((i + 1) % count) as usize);
                }
            }
            HELP => {
                MessageBoxW(hwnd,w!("Учебный каталог на Rust и Win32.\nПоиск по имени и папке в десяти примерах.\nЛичные файлы не читаются."),w!("О каталоге"),MB_OK|MB_ICONINFORMATION);
            }
            EXIT => {
                PostMessageW(hwnd, WM_CLOSE, 0, 0);
            }
            _ => {}
        }
    }
}

// SAFETY: All UI state belongs to this window and its native children. No
// Rust borrow crosses synchronous notifications. Win32 owns the attached menu.
unsafe extern "system" fn proc(hwnd: HWND, msg: u32, wp: WPARAM, lp: LPARAM) -> LRESULT {
    // SAFETY: The registered procedure receives Win32 messages on the owner thread. Borrow
    // message pointers only for the documented message.
    unsafe {
        match msg {
            WM_COMMAND if lp == 0 && wp >> 16 <= 1 => command(hwnd, wp as u16),
            WM_COMMAND
                if wp as u16 == QUERY as u16
                    && wp >> 16 == EN_CHANGE as usize
                    && lp != 0
                    && lp as HWND == GetDlgItem(hwnd, QUERY) =>
            {
                update(hwnd)
            }
            WM_SETFOCUS => {
                let edit = GetDlgItem(hwnd, QUERY);
                if !edit.is_null() {
                    SetFocus(edit);
                }
            }
            WM_SIZE => layout(hwnd),
            WM_FONTCHANGE | WM_SETTINGCHANGE if !GetDlgItem(hwnd, LIST).is_null() => {
                refresh_font(hwnd);
                layout(hwnd);
                return DefWindowProcW(hwnd, msg, wp, lp);
            }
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
                refresh_font(hwnd);
                layout(hwnd);
            }
            WM_GETMINMAXINFO if lp != 0 => {
                (*(lp as *mut MINMAXINFO)).ptMinTrackSize = POINT {
                    x: scale(hwnd, 490),
                    y: scale(hwnd, 270),
                };
            }
            WM_DESTROY => PostQuitMessage(0),
            WM_NCDESTROY => {
                let font = RemovePropW(hwnd, w!("Catalog.Font"));
                if !font.is_null() {
                    DeleteObject(font);
                }
                return DefWindowProcW(hwnd, msg, wp, lp);
            }
            _ => return DefWindowProcW(hwnd, msg, wp, lp),
        }
        0
    }
}

unsafe fn children(hwnd: HWND, instance: HINSTANCE) -> io::Result<()> {
    // SAFETY: Create controls on the owner thread with static classes. Column text and
    // descriptors stay alive until synchronous insertion completes.
    unsafe {
        let controls = [
            (LABEL, w!("STATIC"), w!("&Запрос"), 0),
            (
                QUERY,
                w!("EDIT"),
                w!(""),
                WS_TABSTOP | ES_AUTOHSCROLL as u32,
            ),
            (STATUS, w!("STATIC"), w!(""), 0),
            (
                LIST,
                WC_LISTVIEWW,
                w!(""),
                WS_TABSTOP | LVS_REPORT | LVS_SINGLESEL | LVS_SHOWSELALWAYS,
            ),
        ];
        for (id, class, text, style) in controls {
            let edge = if id == LIST || id == QUERY {
                WS_EX_CLIENTEDGE
            } else {
                0
            };
            let child = CreateWindowExW(
                edge,
                class,
                text,
                WS_CHILD | WS_VISIBLE | style,
                0,
                0,
                1,
                1,
                hwnd,
                id as HMENU,
                instance,
                null(),
            );
            if child.is_null() {
                return Err(io::Error::last_os_error());
            }
        }
        let edit = GetDlgItem(hwnd, QUERY);
        SendMessageW(edit, EM_SETLIMITTEXT, 256, 0);
        SendMessageW(
            edit,
            EM_SETCUEBANNER,
            1,
            w!("Имя файла или папка").addr() as isize,
        );
        let list = GetDlgItem(hwnd, LIST);
        SendMessageW(
            list,
            LVM_SETEXTENDEDLISTVIEWSTYLE,
            0,
            (LVS_EX_FULLROWSELECT | LVS_EX_DOUBLEBUFFER) as isize,
        );
        for (i, label) in ["Имя", "Папка", "Размер"].iter().enumerate() {
            let mut s = wide(label);
            let mut col = LVCOLUMNW {
                mask: LVCF_TEXT | LVCF_FMT,
                pszText: s.as_mut_ptr(),
                fmt: if i == 2 { LVCFMT_RIGHT } else { LVCFMT_LEFT },
                ..Default::default()
            };
            if SendMessageW(list, LVM_INSERTCOLUMNW, i, &mut col as *mut _ as isize) == -1 {
                return Err(io::Error::other("cannot insert column"));
            }
        }
        refresh_font(hwnd);
        update(hwnd);
        Ok(())
    }
}

fn main() -> io::Result<()> {
    // SAFETY: Class, controls and accelerator table are created, used and
    // released on a single UI thread. String buffers live through each call.
    unsafe {
        let controls = INITCOMMONCONTROLSEX {
            dwSize: size_of::<INITCOMMONCONTROLSEX>() as u32,
            dwICC: ICC_LISTVIEW_CLASSES,
        };
        if InitCommonControlsEx(&controls) == 0 {
            // This API only documents its BOOL result.
            return Err(io::Error::other(
                "InitCommonControlsEx failed for list views",
            ));
        }
        let instance = GetModuleHandleW(null());
        let class = WNDCLASSW {
            lpfnWndProc: Some(proc),
            hInstance: instance,
            lpszClassName: w!("RustCatalogWindow"),
            hCursor: LoadCursorW(null_mut(), IDC_ARROW),
            hIcon: LoadIconW(null_mut(), IDI_APPLICATION),
            hbrBackground: GetSysColorBrush(COLOR_BTNFACE),
            ..Default::default()
        };
        if RegisterClassW(&class) == 0 {
            return Err(io::Error::last_os_error());
        }
        let hwnd = CreateWindowExW(
            0,
            class.lpszClassName,
            w!("Каталог документов"),
            STYLE,
            CW_USEDEFAULT,
            CW_USEDEFAULT,
            740,
            420,
            null_mut(),
            null_mut(),
            instance,
            null(),
        );
        if hwnd.is_null() {
            return Err(io::Error::last_os_error());
        }
        if let Err(err) = attach_menu(hwnd).and_then(|_| children(hwnd, instance)) {
            DestroyWindow(hwnd);
            return Err(err);
        }
        let accels = shortcuts();
        let table = CreateAcceleratorTableW(accels.as_ptr(), accels.len() as i32);
        if table.is_null() {
            let err = io::Error::last_os_error();
            DestroyWindow(hwnd);
            return Err(err);
        }
        let mut r = RECT {
            right: scale(hwnd, 708),
            bottom: scale(hwnd, 336),
            ..Default::default()
        };
        if AdjustWindowRectExForDpi(&mut r, STYLE, 1, 0, GetDpiForWindow(hwnd)) == 0 {
            let error = io::Error::last_os_error();
            DestroyAcceleratorTable(table);
            DestroyWindow(hwnd);
            return Err(error);
        }
        let offscreen = std::env::args_os().any(|arg| arg == "--offscreen");
        let flags = SWP_NOACTIVATE
            | SWP_NOZORDER
            | if offscreen {
                SWP_SHOWWINDOW
            } else {
                SWP_NOMOVE
            };
        if SetWindowPos(
            hwnd,
            null_mut(),
            -30000,
            -30000,
            r.right - r.left,
            r.bottom - r.top,
            flags,
        ) == 0
        {
            let error = io::Error::last_os_error();
            DestroyAcceleratorTable(table);
            DestroyWindow(hwnd);
            return Err(error);
        }
        if !offscreen {
            ShowWindow(hwnd, SW_SHOW);
        }
        let mut msg = MSG::default();
        let result = loop {
            match GetMessageW(&mut msg, null_mut(), 0, 0) {
                -1 => break Err(io::Error::last_os_error()),
                0 => break Ok(()),
                _ => {}
            }
            if TranslateAcceleratorW(hwnd, table, &msg) == 0 && IsDialogMessageW(hwnd, &msg) == 0 {
                TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }
        };
        DestroyAcceleratorTable(table);
        result
    }
}

#[test]
fn stable_ids_and_localized_search() {
    assert_eq!(matches("  .PDF ", false), vec![0, 3, 7]);
    assert_eq!(matches("РАБОТА", true), vec![6, 3, 2]);
    assert!(matches("xyz", false).is_empty());
}

#[test]
fn distinct_shortcuts() {
    for (i, key) in shortcuts().iter().enumerate() {
        assert!(shortcuts()[..i]
            .iter()
            .all(|k| (k.fVirt, k.key) != (key.fVirt, key.key)));
    }
}
