#![deny(unsafe_op_in_unsafe_fn)]

mod scan;

use scan::{Limit, Scanner};
use std::{hint::black_box, process::ExitCode, time::Instant};

const BYTES: usize = 16 * 1024 * 1024 + 13;
const SAMPLES: usize = 31;

fn main() -> ExitCode {
    let mut args = std::env::args_os().skip(1);
    let mode = args.next().unwrap_or_else(|| "auto".into());
    let threads = args.next().unwrap_or_else(|| "1".into());
    let usage = || {
        eprintln!("Usage: cpu-dispatch [auto|base|sse2] [1|parallel]");
        ExitCode::from(2)
    };
    let limit = match mode.to_str() {
        Some("auto") => Limit::Auto,
        Some("base") => Limit::Base,
        Some("sse2") => Limit::Sse2,
        _ => return usage(),
    };
    let available = std::thread::available_parallelism().map_or(1, usize::from);
    let workers = match threads.to_str() {
        Some("1") => 1,
        Some("parallel") => available.min(8),
        _ => return usage(),
    };
    if args.next().is_some() {
        return usage();
    }

    // Known answer independent of every implementation under test.
    let mut data = vec![b'x'; BYTES];
    for i in (0..BYTES).step_by(79) {
        data[i] = b'\n';
    }
    let expected = BYTES.div_ceil(79);
    let scanner = Scanner::detect(limit);
    let mut times = Vec::with_capacity(SAMPLES);
    for run in 0..SAMPLES + 3 {
        let start = Instant::now();
        let actual = black_box(scanner.run(black_box(&data), workers));
        let elapsed = start.elapsed().as_nanos();
        if actual != expected {
            eprintln!("Incorrect count {actual}, expected {expected}");
            return ExitCode::FAILURE;
        }
        if run >= 3 {
            times.push(elapsed);
        }
    }
    times.sort_unstable();
    let median = times[SAMPLES / 2];
    let p95 = times[(SAMPLES * 95).div_ceil(100) - 1];
    // All string fields come from fixed labels or validated build features.
    println!(
        concat!(
            r#"{{"arch":"{}","build_features":"{}","avx":{},"avx2":{},"path":"{}","#,
            r#""available":{},"workers":{},"bytes":{},"count":{},"samples":{},"median_ns":{},"p95_ns":{}}}"#
        ),
        std::env::consts::ARCH,
        env!("BUILD_FEATURES"),
        is_x86_feature_detected!("avx"),
        is_x86_feature_detected!("avx2"),
        scanner.name,
        available,
        workers,
        BYTES,
        expected,
        SAMPLES,
        median,
        p95
    );
    ExitCode::SUCCESS
}
