//! Example for a legacy ordered settings store. Use only when later values
//! replace earlier ones without moving the key to the end.
use std::collections::{hash_map::Entry, HashMap};

pub fn import_settings(input: Vec<(String, String)>) -> Vec<(String, String)> {
    // A HashMap alone would lose order. Explicit usize makes indexing unambiguous
    // even when the occupied arm is type-checked before the first insertion.
    let mut slot: HashMap<String, usize> = HashMap::new();
    let mut ordered: Vec<(String, String)> = Vec::new();
    for (key, value) in input {
        match slot.entry(key) {
            Entry::Occupied(entry) => ordered[*entry.get()].1 = value,
            Entry::Vacant(entry) => {
                // Each recorded index names the element about to be appended.
                let name = entry.key().clone();
                entry.insert(ordered.len());
                ordered.push((name, value));
            }
        }
    }
    ordered
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn replacement_keeps_first_position_and_exact_spelling() {
        let pairs = |items: &[(&str, &str)]| -> Vec<_> {
            items
                .iter()
                .map(|(k, v)| (k.to_string(), v.to_string()))
                .collect()
        };
        let input = pairs(&[("Я", "a"), ("a", "x"), ("Я", "b"), (" a ", "y")]);
        assert_eq!(
            import_settings(input),
            pairs(&[("Я", "b"), ("a", "x"), (" a ", "y")])
        );
        assert!(import_settings(Vec::new()).is_empty());
    }
}
