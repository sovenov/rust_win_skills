use std::{env, fs, io, path::PathBuf};

// A small two-tone window mark. Emit an ICO with one 32-bit DIB and AND mask.
// Replace with the product's multi-resolution icon before distribution.
fn icon() -> Vec<u8> {
    let mut data = vec![0, 0, 1, 0, 1, 0, 32, 32, 0, 0, 1, 0, 32, 0];
    for n in [
        40u32 + 4096 + 128,
        22,
        40,
        32,
        64,
        0x0020_0001,
        0,
        4096,
        0,
        0,
        0,
        0,
    ] {
        data.extend(n.to_le_bytes());
    }
    for y in 0..32 {
        for x in 0..32 {
            let frame = (6..26).contains(&x) && (7..25).contains(&y);
            let stroke = frame && (!(9..23).contains(&x) || !(10..19).contains(&y));
            data.extend(if stroke {
                [255, 255, 255, 255]
            } else {
                [166, 89, 16, 255]
            });
        }
    }
    data.resize(data.len() + 128, 0);
    data
}

fn main() -> io::Result<()> {
    assert_eq!(env::var("CARGO_CFG_TARGET_OS").as_deref(), Ok("windows"));
    assert_eq!(env::var("CARGO_CFG_TARGET_ENV").as_deref(), Ok("msvc"));
    println!("cargo:rerun-if-changed=app.manifest");
    println!("cargo:rerun-if-changed=Cargo.toml");
    let root = PathBuf::from(env!("CARGO_MANIFEST_DIR"));
    let out = PathBuf::from(
        env::var_os("OUT_DIR").ok_or_else(|| io::Error::other("Missing Cargo OUT_DIR"))?,
    )
    .join("sample.ico");
    fs::write(&out, icon())?;
    winresource::WindowsResource::new()
        .set_icon(
            out.to_str()
                .ok_or_else(|| io::Error::other("The icon compiler needs a UTF-8 output path"))?,
        )
        .set("ProductName", "Windows starters")
        .compile()?;
    println!("cargo:rustc-link-arg=/MANIFEST:EMBED");
    println!(
        "cargo:rustc-link-arg=/MANIFESTINPUT:{}",
        root.join("app.manifest").display()
    );
    Ok(())
}
