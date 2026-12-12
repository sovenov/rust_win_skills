//! Interactive comparison with the same data, focus model and actions as the queue.
//! Use --style=win7 or choose a profile from the native menu at runtime.
#![windows_subsystem = "windows"]

fn main() -> std::io::Result<()> {
    transfer_queue::run(true)
}
