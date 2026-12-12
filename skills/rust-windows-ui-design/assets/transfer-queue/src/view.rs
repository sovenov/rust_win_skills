//! Client-area layout in 96 DPI units and GDI rendering for one fixed fixture.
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

// SAFETY: Drawing helpers borrow a live, thread-local paint DC. Each owned
// object is deselected before destruction. No DC or string escapes the call.
unsafe fn fill(dc: HDC, bounds: RECT, color: u32) {
    let brush = CreateSolidBrush(color);
    if !brush.is_null() {
        FillRect(dc, &bounds, brush);
        DeleteObject(brush);
    }
}

unsafe fn rounded(dc: HDC, r: RECT, color: u32, radius: i32) {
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

unsafe fn label(dc: HDC, mut rect: RECT, text: &str, color: u32, px: i32, weight: i32, align: u32) {
    let wide: Vec<u16> = text.encode_utf16().collect();
    let font = CreateFontW(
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
    );
    if font.is_null() {
        return;
    }
    let old = SelectObject(dc, font);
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
    DeleteObject(font);
}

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
    fill(dc, bounds, behind);
    rounded(dc, bounds, bg, scale(view.radius(), view.dpi));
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
    let text = |y, height| rect(x, s(y), right, s(y + height));
    let compact = width < s(480);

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
    let mut heading = text(18, 44);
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
    label(
        dc,
        text(78, 22),
        if view.paused {
            "Paused · Archive"
        } else {
            "Sending to Archive"
        },
        p.muted,
        s(view.font()),
        400,
        DT_LEFT,
    );
    label(dc, text(78, 22), "64%", p.accent, s(15), 600, DT_RIGHT);
    rounded(dc, text(110, 6), p.track, s(3));
    rounded(
        dc,
        rect(x, s(110), x + (right - x) * 64 / 100, s(116)),
        p.accent,
        s(3),
    );

    // Stable columns leave the state visible even at minimum width.
    for (i, (name, size, status, color)) in [
        ("Field notes.pdf", "24 MB", "Complete", p.success),
        (
            "Studio takes.wav",
            "80 MB",
            if view.paused { "Paused" } else { "Sending" },
            p.accent,
        ),
        ("Contact sheet.zip", "16 MB", "Waiting", p.muted),
    ]
    .into_iter()
    .enumerate()
    {
        let top = 137 + i as i32 * 60;
        let badge = rect(x, s(top + 12), x + s(38), s(top + 46));
        rounded(dc, badge, p.tint, s(view.radius().min(12)));
        label(
            dc,
            badge,
            ["PDF", "WAV", "ZIP"][i],
            p.accent,
            s(11),
            700,
            DT_CENTER,
        );
        let row = text(top, 58);
        label(
            dc,
            rect(
                x + s(50),
                row.top,
                right - s(if compact { 84 } else { 180 }),
                row.bottom,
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
                rect(right - s(172), row.top, right - s(106), row.bottom),
                size,
                p.muted,
                s(13),
                400,
                DT_RIGHT,
            );
        }
        label(dc, row, status, color, s(view.font()), 600, DT_RIGHT);
        if i < 2 {
            fill(dc, text(top + 59, 1), p.line);
        }
    }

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

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn controls_fit_both_layouts_at_fractional_scales() {
        for dpi in [96, 120, 144, 168, 192] {
            for profile in std::iter::once(None).chain(PROFILES.iter().copied().map(Some)) {
                for width in [MIN_WIDTH, 479, 480, WIDTH] {
                    let view = View {
                        dpi,
                        profile,
                        width: scale(width, dpi),
                        height: scale(HEIGHT, dpi),
                        dark: false,
                        paused: false,
                    };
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
