// Catch accidental whole-program ISA upgrades in this Windows example.
// Check the Cargo target here. The build script itself runs on the host.
fn main() -> Result<(), std::env::VarError> {
    println!("cargo:rerun-if-changed=build.rs");
    // Keep the 32-bit CLI out of Windows installer detection ("patch" in its name).
    println!("cargo:rustc-link-arg=/MANIFEST:EMBED");
    println!("cargo:rustc-link-arg=/MANIFESTUAC:level='asInvoker' uiAccess='false'");
    let target = std::env::var("TARGET")?;
    let x64 = match target.as_str() {
        "i686-pc-windows-msvc" => false,
        "x86_64-pc-windows-msvc" => true,
        _ => panic!("This example targets x86 and x64 Windows MSVC"),
    };
    let features = std::env::var("CARGO_CFG_TARGET_FEATURE")?;
    for feature in features.split(',') {
        let allowed = matches!(feature, "crt-static" | "fxsr" | "sse" | "sse2")
            || (x64 && matches!(feature, "sse3" | "cmpxchg16b"));
        assert!(
            allowed,
            "Unexpected global target feature {feature}. Review the toolchain and build flags."
        );
    }
    println!("cargo:rustc-env=BUILD_FEATURES={features}");
    Ok(())
}
