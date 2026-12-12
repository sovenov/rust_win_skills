//! Original queue, without the style selector.
#![windows_subsystem = "windows"]

fn main() -> std::io::Result<()> {
    transfer_queue::run(false)
}
