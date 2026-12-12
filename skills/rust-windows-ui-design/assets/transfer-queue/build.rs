use std::{env, fs, path::PathBuf};

// The demo and contrast audit consume exactly the same named sRGB colors.
fn main() {
    println!("cargo:rerun-if-changed=app.manifest");
    println!("cargo:rerun-if-changed=palette.json");
    let manifest = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("app.manifest");
    assert_eq!(env::var("CARGO_CFG_TARGET_OS").unwrap(), "windows");
    assert_eq!(env::var("CARGO_CFG_TARGET_ENV").unwrap(), "msvc");
    println!("cargo:rustc-link-arg=/MANIFEST:EMBED");
    println!("cargo:rustc-link-arg=/MANIFESTINPUT:{}", manifest.display());

    println!("cargo:rerun-if-changed=profiles.json");
    let json: serde_json::Value = serde_json::from_str(include_str!("palette.json")).unwrap();
    let mut code = String::new();
    for theme in ["light", "dark"] {
        code.push_str(&format!(
            "const {}: Palette = {};\n",
            theme.to_uppercase(),
            palette(&json["themes"][theme])
        ));
    }

    // The interactive gallery and the Rust specimen share a single token source.
    let data: serde_json::Value = serde_json::from_str(include_str!("profiles.json")).unwrap();
    code.push_str("pub const PROFILES: &[Profile] = &[\n");
    let profiles = data["profiles"].as_array().unwrap();
    assert!(
        !profiles.is_empty() && profiles.len() <= 256,
        "need 1 to 256 style profiles"
    );
    for p in profiles {
        let m = &p["metrics"];
        let metric = |key: &str| m[key].as_u64().expect("non-negative integer metric");
        code.push_str(&format!(
            "Profile {{ id: {:?}, name: {:?}, light: {}, dark: {}, radius: {}, height: {}, margin: {}, font: {} }},\n",
            p["id"].as_str().unwrap(),p["name"].as_str().unwrap(),
            palette(&p["light"]),palette(&p["dark"]),metric("radius"),metric("control"),metric("margin"),metric("font")
        ));
    }
    code.push_str("];\n");
    fs::write(
        PathBuf::from(env::var_os("OUT_DIR").unwrap()).join("colors.rs"),
        code,
    )
    .unwrap();
}

// Emit only the roles used by this specific GDI view.
fn palette(colors: &serde_json::Value) -> String {
    let mut code = String::from("Palette {");
    for key in [
        "paper",
        "ink",
        "muted",
        "accent",
        "on_accent",
        "pressed",
        "tint",
        "line",
        "success",
        "track",
    ] {
        let value = colors[key].as_str().unwrap().strip_prefix('#').unwrap();
        assert_eq!(value.len(), 6);
        let rgb = u32::from_str_radix(value, 16).unwrap();
        // COLORREF stores red in the least significant byte.
        code.push_str(&format!("{key}: {},", rgb.swap_bytes() >> 8));
    }
    code.push('}');
    code
}
