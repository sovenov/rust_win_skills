//! Client-area layout in 96 DPI units and GDI rendering for one fixed fixture.
use std::{cell::RefCell, rc::Rc};
use windows_sys::{
    core::w,
    Win32::{Foundation::*, Graphics::Gdi::*},
};

#[derive(Copy, Clone)]
pub struct Palette {
    paper: u32,
    ink: u32,
    muted: u32,
    accent: u32,
    on_accent: u32,
    pressed: u32,
    tint: u32,
    line: u32,
    success: u32,
    track: u32,
}
#[derive(Clone, Copy)]
pub struct Profile {
    pub id: &'static str,
    pub name: &'static str,
    light: Palette,
    dark: Palette,
    radius: i32,
    height: i32,
    margin: i32,
    font: i32,
}

include!(concat!(env!("OUT_DIR"), "/colors.rs"));

pub const WIDTH: i32 = 568;
pub const HEIGHT: i32 = 400;
pub const MIN_WIDTH: i32 = 372;
pub const ACTION: i32 = 101;
pub const THEME: i32 = 102;

#[derive(Copy, Clone)]
pub struct View {
    pub dpi: i32,
    pub width: i32,
    pub height: i32,
    pub high_contrast: bool,
    pub paused: bool,
    pub dark: bool,
    pub profile: Option<Profile>,
}

pub fn scale(value: i32, dpi: i32) -> i32 {
    (value * dpi + 48) / 96
}

impl View {
    fn inset(self) -> i32 {
        self.profile.map_or(24, |p| p.margin)
    }
    fn radius(self) -> i32 {
        self.profile.map_or(6, |p| p.radius)
    }
    fn font(self) -> i32 {
        self.profile.map_or(14, |p| p.font)
    }

    pub fn caption(self, id: i32) -> &'static str {
        if self.high_contrast && id == THEME {
            return "System";
        }
        match (id, self.paused, self.dark) {
            (ACTION, true, _) => "Resume",
            (ACTION, false, _) => "Pause",
            (_, _, true) => "Light theme",
            _ => "Dark theme",
        }
    }

    pub fn button(self, id: i32) -> RECT {
        let x = self.width - scale(self.inset() + 116, self.dpi);
        let h = self.profile.map_or(36, |p| p.height);
        let y = if id == ACTION {
            self.height - scale(24 + h, self.dpi)
        } else {
            scale(41 - h / 2, self.dpi)
        };
        RECT {
            left: x,
            top: y,
            right: self.width - scale(self.inset(), self.dpi),
            bottom: y + scale(h, self.dpi),
        }
    }

    pub fn palette(self) -> Palette {
        if self.high_contrast {
            // SAFETY: Both color indices are documented system roles. GetSysColor receives no pointers.
            unsafe {
                let paper = GetSysColor(COLOR_WINDOW);
                let ink = GetSysColor(COLOR_WINDOWTEXT);
                return Palette {
                    paper,
                    ink,
                    muted: ink,
                    accent: ink,
                    on_accent: paper,
                    pressed: ink,
                    tint: paper,
                    line: ink,
                    success: ink,
                    track: paper,
                };
            }
        }
        if let Some(p) = self.profile {
            return if self.dark { p.dark } else { p.light };
        }
        if self.dark {
            DARK
        } else {
            LIGHT
        }
    }
}

unsafe fn fill(dc: HDC, bounds: RECT, color: u32) {
    // SAFETY: The caller lends a valid DC. FillRect uses the brush synchronously without
    // selecting it into the DC.
    unsafe {
        let brush = CreateSolidBrush(color);
        if !brush.is_null() {
            FillRect(dc, &bounds, brush);
            DeleteObject(brush);
        }
    }
}

unsafe fn rounded(dc: HDC, r: RECT, color: u32, radius: i32) {
    // SAFETY: The borrowed DC stays on this thread. Restore both stock selections without
    // freeing the original objects.
    unsafe {
        if radius <= 0 {
            fill(dc, r, color);
            return;
        }
        // DC_BRUSH and NULL_PEN are stock objects owned by Windows.
        let brush = SelectObject(dc, GetStockObject(DC_BRUSH));
        let pen = SelectObject(dc, GetStockObject(NULL_PEN));
        let old = SetDCBrushColor(dc, color);
        RoundRect(dc, r.left, r.top, r.right, r.bottom, 2 * radius, 2 * radius);
        SetDCBrushColor(dc, old);
        SelectObject(dc, pen);
        SelectObject(dc, brush);
    }
}

// Cache by physical pixel height and weight. Never hold a mutable borrow
// across drawing, and retain a selected font even on a nested cache reset.
struct Font(HFONT);
impl Drop for Font {
    fn drop(&mut self) {
        // SAFETY: We own the CreateFontW result. The drawing path retains an Rc until deselection.
        unsafe {
            DeleteObject(self.0);
        }
    }
}
type FontKey = (i32, i32);
thread_local! {
    static FONTS: RefCell<Vec<(FontKey,Rc<Font>)>> = const { RefCell::new(Vec::new()) };
}

pub fn clear_fonts() {
    FONTS.with(|fonts| fonts.borrow_mut().clear());
}

fn cached_font(px: i32, weight: i32) -> Option<Rc<Font>> {
    let key = (px, weight);
    if let Some(hit) = FONTS.with(|fonts| {
        fonts
            .borrow()
            .iter()
            .find(|(k, _)| *k == key)
            .map(|(_, f)| f.clone())
    }) {
        return Some(hit);
    }
    // SAFETY: The face name is static and terminated. We take ownership of a successful result.
    let font = unsafe {
        CreateFontW(
            -px,
            0,
            0,
            0,
            weight,
            0,
            0,
            0,
            DEFAULT_CHARSET.into(),
            0,
            0,
            0,
            0,
            w!("Segoe UI"),
        )
    };
    if font.is_null() {
        return None;
    }
    let font = Rc::new(Font(font));
    FONTS.with(|fonts| {
        let mut items = fonts.borrow_mut();
        if items.len() >= 32 {
            items.remove(0);
        }
        items.push((key, font.clone()));
    });
    Some(font)
}

unsafe fn label(dc: HDC, mut rect: RECT, text: &str, color: u32, px: i32, weight: i32, align: u32) {
    let wide: Vec<u16> = text.encode_utf16().collect();
    let Some(font) = cached_font(px, weight) else {
        return;
    };
    // SAFETY: The UTF-16 buffer lives through DrawTextW. No DT_MODIFYSTRING flag is used.
    // Hold the font until the old selection is restored.
    unsafe {
        let old = SelectObject(dc, font.0);
        if old.is_null() {
            return;
        }
        let old_mode = SetBkMode(dc, TRANSPARENT as i32);
        let old_color = SetTextColor(dc, color);
        DrawTextW(
            dc,
            wide.as_ptr(),
            wide.len() as i32,
            &mut rect,
            align | DT_SINGLELINE | DT_VCENTER | DT_NOPREFIX | DT_END_ELLIPSIS,
        );
        SetTextColor(dc, old_color);
        SetBkMode(dc, old_mode);
        SelectObject(dc, old);
    }
}

/// # Safety
/// The supplied DC must remain valid for drawing on this thread throughout the call.
pub unsafe fn draw_button(dc: HDC, view: View, id: i32, bounds: RECT, down: bool, focus: bool) {
    let p = view.palette();
    let (bg, fg) = match (id, down) {
        (ACTION, false) => (p.accent, p.on_accent),
        (_, true) => (p.pressed, p.on_accent),
        _ => (p.tint, p.accent),
    };
    let behind = match (id, view.profile.map(|profile| profile.id)) {
        (THEME, Some("xp")) => p.accent,
        (THEME, Some("win7" | "macos" | "material")) => p.tint,
        _ => p.paper,
    };
    // SAFETY: The owner-draw DC and bounds are borrowed for this callback only. FrameRect
    // borrows the system brush.
    unsafe {
        fill(dc, bounds, behind);
        rounded(dc, bounds, bg, scale(view.radius(), view.dpi));
        if view.high_contrast {
            let brush = GetSysColorBrush(COLOR_WINDOWTEXT);
            FrameRect(dc, &bounds, brush);
        }
        if focus {
            let mut r = bounds;
            let inset = scale(3, view.dpi);
            InflateRect(&mut r, -inset, -inset);
            rounded(dc, r, fg, scale((view.radius() - 2).max(0), view.dpi));
            // A two-unit inset stays visible where rounded and square edges meet.
            let stroke = scale(2, view.dpi);
            InflateRect(&mut r, -stroke, -stroke);
            rounded(dc, r, bg, scale((view.radius() - 4).max(0), view.dpi));
        }
        label(
            dc,
            bounds,
            view.caption(id),
            fg,
            scale(view.font(), view.dpi),
            600,
            DT_CENTER,
        );
    }
}

/// # Safety
/// The supplied DC must remain valid for drawing on this thread throughout the call.
pub unsafe fn draw(dc: HDC, view: View) {
    let p = view.palette();
    let s = |v| scale(v, view.dpi);
    let width = view.width;
    let x = s(view.inset());
    let right = width - x;
    let rect = |left, top, right, bottom| RECT {
        left,
        top,
        right,
        bottom,
    };
    // SAFETY: The paint DC is valid for this frame. Drawing helpers borrow it and restore
    // their GDI selections.
    unsafe {
        fill(dc, rect(0, 0, width, view.height), p.paper);
        let id = view.profile.map_or("", |profile| profile.id);
        // Paint only the client header. Caption buttons and menus stay native.
        let (header, title) = match id {
            "xp" => (p.accent, p.on_accent),
            "win7" | "macos" | "material" => (p.tint, p.ink),
            _ => (p.paper, p.ink),
        };
        fill(dc, rect(0, 0, width, s(70)), header);
        if matches!(id, "classic" | "win7" | "macos" | "studio") {
            fill(dc, rect(0, s(69), width, s(70)), p.line);
        }
        let mut heading = rect(x, s(18), right, s(62));
        heading.right = view.button(THEME).left - s(8);
        label(
            dc,
            heading,
            "Transfers",
            title,
            s(view.font() + 12),
            600,
            DT_LEFT,
        );
        let y = view.height - s(82);
        fill(dc, rect(x, y, right, y + s(1)), p.line);
        let footer = view.button(ACTION);
        label(
            dc,
            rect(x, footer.top, footer.left - s(8), footer.bottom),
            "3 files    /    120 MB",
            p.muted,
            s(view.font()),
            400,
            DT_LEFT,
        );
    }
}

// The four read-only STATIC children use the same values for painting
// and their accessible names. Only the two actual buttons are tab stops.
pub const SUMMARY: i32 = 201;
pub const LAST_ROW: i32 = 204;

impl View {
    pub fn section(self, id: i32) -> RECT {
        let top = if id == SUMMARY {
            76
        } else {
            137 + (id - SUMMARY - 1) * 60
        };
        let height = if id == SUMMARY { 48 } else { 60 };
        RECT {
            left: 0,
            top: scale(top, self.dpi),
            right: self.width,
            bottom: scale(top + height, self.dpi),
        }
    }
    fn summary(self) -> &'static str {
        if self.paused {
            "Paused · Archive"
        } else {
            "Sending to Archive"
        }
    }

    fn row(self, id: i32) -> (&'static str, &'static str, &'static str, &'static str) {
        match id {
            202 => ("PDF", "Field notes.pdf", "24 MB", "Complete"),
            203 => (
                "WAV",
                "Studio takes.wav",
                "80 MB",
                if self.paused { "Paused" } else { "Sending" },
            ),
            _ => ("ZIP", "Contact sheet.zip", "16 MB", "Waiting"),
        }
    }

    pub fn accessible_text(self, id: i32) -> String {
        if id == SUMMARY {
            return format!("Transfers, {}, 64%, 3 files, 120 MB", self.summary());
        }
        let (_, name, size, state) = self.row(id);
        format!("{name}, {size}, {state}")
    }
}

/// # Safety
/// The supplied DC must remain valid for drawing on this thread throughout the call.
pub unsafe fn draw_section(dc: HDC, view: View, id: i32, r: RECT) {
    // SAFETY: The child DC is live for this paint. All label text and rectangles are
    // consumed synchronously.
    unsafe {
        let p = view.palette();
        let s = |v| scale(v, view.dpi);
        let x = s(view.inset());
        let right = r.right - x;
        let rect = |left, top, right, bottom| RECT {
            left,
            top,
            right,
            bottom,
        };
        fill(dc, r, p.paper);
        if id == SUMMARY {
            label(
                dc,
                rect(x, s(2), right - s(50), s(24)),
                view.summary(),
                p.muted,
                s(view.font()),
                400,
                DT_LEFT,
            );
            label(
                dc,
                rect(x, s(2), right, s(24)),
                "64%",
                p.accent,
                s(15),
                600,
                DT_RIGHT,
            );
            let track = rect(x, s(34), right, s(40));
            rounded(dc, track, p.track, s(3));
            rounded(
                dc,
                rect(x, s(34), x + (right - x) * 64 / 100, s(40)),
                p.accent,
                s(3),
            );
            if view.high_contrast {
                FrameRect(dc, &track, GetSysColorBrush(COLOR_WINDOWTEXT));
            }
            return;
        }
        let compact = r.right < s(480);
        let (ext, name, size, status) = view.row(id);
        let badge = rect(x, s(12), x + s(38), s(46));
        rounded(dc, badge, p.tint, s(view.radius().min(12)));
        label(dc, badge, ext, p.accent, s(11), 700, DT_CENTER);
        let bottom = s(58);
        label(
            dc,
            rect(
                x + s(50),
                0,
                right - s(if compact { 84 } else { 180 }),
                bottom,
            ),
            name,
            p.ink,
            s(view.font()),
            600,
            DT_LEFT,
        );
        if !compact {
            label(
                dc,
                rect(right - s(172), 0, right - s(106), bottom),
                size,
                p.muted,
                s(13),
                400,
                DT_RIGHT,
            );
        }
        let color = match id {
            202 => p.success,
            203 => p.accent,
            _ => p.muted,
        };
        label(
            dc,
            rect(x, 0, right, bottom),
            status,
            color,
            s(view.font()),
            600,
            DT_RIGHT,
        );
        if id < LAST_ROW {
            fill(dc, rect(x, r.bottom - s(1), right, r.bottom), p.line);
        }
    }
}

// Fall back to direct rendering on a low-resource or remote DC.
/// # Safety
/// The supplied DC must remain valid for drawing on this thread throughout the call. The callback must leave its DC usable and must not retain it.
pub unsafe fn buffered(dc: HDC, w: i32, h: i32, paint: impl Fn(HDC)) {
    if w <= 0 || h <= 0 {
        return;
    }
    // SAFETY: The callback borrows the DC only until it returns. Restore the original
    // bitmap before deleting the buffer and its DC.
    unsafe {
        let mem = CreateCompatibleDC(dc);
        if mem.is_null() {
            paint(dc);
            return;
        }
        let bitmap = CreateCompatibleBitmap(dc, w, h);
        let mut copied = false;
        if !bitmap.is_null() {
            let old = SelectObject(mem, bitmap);
            if !old.is_null() {
                paint(mem);
                copied = BitBlt(dc, 0, 0, w, h, mem, 0, 0, SRCCOPY) != 0;
                SelectObject(mem, old);
            }
            DeleteObject(bitmap);
        }
        DeleteDC(mem);
        if !copied {
            paint(dc);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn controls_fit_both_layouts_at_fractional_scales() {
        for dpi in [96, 120, 144, 168, 192, 240, 288] {
            for profile in std::iter::once(None).chain(PROFILES.iter().copied().map(Some)) {
                for width in [MIN_WIDTH, 479, 480, WIDTH] {
                    let view = View {
                        dpi,
                        profile,
                        width: scale(width, dpi),
                        height: scale(HEIGHT, dpi),
                        dark: false,
                        high_contrast: false,
                        paused: false,
                    };
                    let mut end = 0;
                    for id in SUMMARY..=LAST_ROW {
                        let section = view.section(id);
                        assert!(section.top >= end && section.bottom > section.top);
                        end = section.bottom;
                    }
                    assert!(end <= view.height - scale(82, dpi));
                    let top = view.button(THEME);
                    let action = view.button(ACTION);
                    assert!(top.left > scale(210, dpi) && top.right < view.width);
                    assert!(top.bottom < scale(78, dpi));
                    assert!(action.top > scale(317, dpi) && action.bottom < view.height);
                    assert_eq!(top.left, action.left);
                }
            }
        }
    }
}
