//! Count LF bytes, including consecutive delimiters. No string decoding.
#[cfg(target_arch = "x86")]
use std::arch::x86::*;
#[cfg(target_arch = "x86_64")]
use std::arch::x86_64::*;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Limit {
    Base,
    Sse2,
    Auto,
}

#[derive(Clone, Copy)]
pub struct Scanner {
    pub name: &'static str,
    count: fn(&[u8]) -> usize,
}

impl Scanner {
    // Select once per job. A user setting can only remove optional paths.
    pub fn detect(limit: Limit) -> Self {
        let avx2 = is_x86_feature_detected!("avx2");
        let sse2 = is_x86_feature_detected!("sse2");
        match choose(limit, sse2, avx2) {
            "avx2" => Self {
                name: "avx2",
                // SAFETY: choose only returns avx2 after a positive runtime check.
                count: |data| unsafe { count_avx2(data) },
            },
            "sse2" => Self {
                name: "sse2",
                // SAFETY: same invariant for SSE2.
                count: |data| unsafe { count_sse2(data) },
            },
            _ => Self {
                name: "base",
                count: baseline,
            },
        }
    }

    // Split read-only input into disjoint slices. No per-byte locks or atomics.
    pub fn run(self, data: &[u8], workers: usize) -> usize {
        let count = self.count;
        if workers <= 1 || data.len() < workers {
            return count(data);
        }
        std::thread::scope(|scope| {
            let jobs: Vec<_> = data
                .chunks(data.len().div_ceil(workers))
                .map(|part| scope.spawn(move || count(part)))
                .collect();
            // The scope joins every worker before the borrowed data can expire.
            // On a failed worker, recount its read-only partition locally.
            jobs.into_iter()
                .zip(data.chunks(data.len().div_ceil(workers)))
                .map(|(job, part)| job.join().unwrap_or_else(|_| baseline(part)))
                .sum()
        })
    }
}

// Pure policy. Simulated feature sets in tests never create callable kernels.
fn choose(limit: Limit, sse2: bool, avx2: bool) -> &'static str {
    if limit == Limit::Auto && avx2 && sse2 {
        "avx2"
    } else if limit != Limit::Base && sse2 {
        "sse2"
    } else {
        "base"
    }
}

// The compiler may vectorize this within the target's normal feature set.
fn baseline(data: &[u8]) -> usize {
    data.iter().filter(|&&b| b == b'\n').count()
}

#[target_feature(enable = "sse2")]
unsafe fn count_sse2(data: &[u8]) -> usize {
    let needle = _mm_set1_epi8(b'\n' as i8);
    let (blocks, tail) = data.as_chunks::<16>();
    let mut total = 0;
    for block in blocks {
        // SAFETY: exactly 16 bytes are readable. No alignment is required.
        let bytes = unsafe { _mm_loadu_si128(block.as_ptr().cast()) };
        let mask = _mm_movemask_epi8(_mm_cmpeq_epi8(bytes, needle));
        total += mask.count_ones() as usize;
    }
    total + baseline(tail)
}

#[target_feature(enable = "avx2")]
unsafe fn count_avx2(data: &[u8]) -> usize {
    let needle = _mm256_set1_epi8(b'\n' as i8);
    let (blocks, tail) = data.as_chunks::<32>();
    let mut total = 0;
    for block in blocks {
        // SAFETY: exactly 32 bytes are readable, even for an unaligned start.
        let bytes = unsafe { _mm256_loadu_si256(block.as_ptr().cast()) };
        let mask = _mm256_movemask_epi8(_mm256_cmpeq_epi8(bytes, needle));
        total += mask.count_ones() as usize;
    }
    total + baseline(tail)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn feature_policy() {
        assert_eq!(choose(Limit::Auto, false, false), "base");
        assert_eq!(choose(Limit::Auto, false, true), "base");
        assert_eq!(choose(Limit::Auto, true, false), "sse2");
        assert_eq!(choose(Limit::Auto, true, true), "avx2");
        assert_eq!(choose(Limit::Sse2, true, true), "sse2");
        assert_eq!(choose(Limit::Base, true, true), "base");
    }

    #[test]
    fn boundaries_and_misalignment() {
        let data: Vec<_> = (0..512)
            .map(|i| if i % 3 == 0 { 10 } else { 255 })
            .collect();
        for limit in [Limit::Base, Limit::Sse2, Limit::Auto] {
            let scanner = Scanner::detect(limit);
            for offset in 0..32 {
                for len in 0..=129 {
                    let input = &data[offset..offset + len];
                    let expected = (offset..offset + len).filter(|i| i % 3 == 0).count();
                    assert_eq!(scanner.run(input, 1), expected);
                }
            }
        }
    }

    #[test]
    fn partitions_and_full_masks() {
        for limit in [Limit::Base, Limit::Sse2, Limit::Auto] {
            let scanner = Scanner::detect(limit);
            for workers in [1, 2, 3, 8] {
                assert_eq!(scanner.run(&[], workers), 0);
                assert_eq!(scanner.run(&[0; 2049], workers), 0);
                assert_eq!(scanner.run(&[10; 2049], workers), 2049);
                let mut data = [0; 2049];
                data[1024..1026].fill(10);
                assert_eq!(scanner.run(&data, workers), 2);
            }
        }
    }
}
