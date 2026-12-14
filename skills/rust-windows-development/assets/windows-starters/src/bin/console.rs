//! Read a path without forcing it through UTF-8. Keep stdout machine-readable.
use std::{env, fs::File, process::ExitCode};

fn main() -> ExitCode {
    let mut args = env::args_os().skip(1);
    let (Some(path), None) = (args.next(), args.next()) else {
        eprintln!("Usage: console <file>");
        return ExitCode::from(2);
    };
    match File::open(path).and_then(|file| file.metadata()) {
        Ok(data) if data.is_file() => {
            println!("{}", data.len());
            ExitCode::SUCCESS
        }
        Ok(_) => {
            eprintln!("Expected a regular file");
            ExitCode::FAILURE
        }
        Err(error) => {
            eprintln!("Cannot open file: {error}");
            ExitCode::FAILURE
        }
    }
}
