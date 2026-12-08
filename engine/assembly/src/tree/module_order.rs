use derive_getters::Getters;

/// The order the listed extensions are joined in: by `depends`, and in list order among those of
/// one rank (0043).
#[derive(Debug, Getters)]
pub struct ModuleOrder {
    /// The list index of each extension, in module order.
    order: Vec<usize>,
}

impl ModuleOrder {
    /// The order of the extensions whose list index `i` depends on the list indices `depends[i]`.
    ///
    /// # Errors
    /// The list indices of the extensions that depend on themselves, through others or not.
    pub fn of(depends: &[Vec<usize>]) -> Result<Self, Vec<usize>> {
        let mut placed = vec![false; depends.len()];
        let mut order = Vec::with_capacity(depends.len());
        loop {
            let rank: Vec<usize> = (0..depends.len())
                .filter(|&index| {
                    !placed[index] && depends[index].iter().all(|&needed| placed[needed])
                })
                .collect();
            if rank.is_empty() {
                break;
            }
            for &index in &rank {
                placed[index] = true;
            }
            order.extend(rank);
        }
        if order.len() == depends.len() {
            return Ok(Self { order });
        }
        Err((0..depends.len())
            .filter(|&index| !placed[index] && Self::reaches(depends, &placed, index, index))
            .collect())
    }

    /// Whether `from` depends on `target` through extensions that are not placed.
    fn reaches(depends: &[Vec<usize>], placed: &[bool], from: usize, target: usize) -> bool {
        let mut seen = vec![false; depends.len()];
        let mut stack = vec![from];
        while let Some(index) = stack.pop() {
            for &needed in &depends[index] {
                if needed == target {
                    return true;
                }
                if !placed[needed] && !seen[needed] {
                    seen[needed] = true;
                    stack.push(needed);
                }
            }
        }
        false
    }
}
