use std::collections::HashMap;

use bedrock_declaration::reference::id::Id;

use crate::failure::kind::Kind;

/// The nodes of one kind: the path of each, and what was found for each at its index.
pub struct Paths<Target: ?Sized, Found> {
    ids: HashMap<String, Id<Target>>,
    found: Vec<Found>,
}

impl<Target: ?Sized, Found> Default for Paths<Target, Found> {
    fn default() -> Self {
        Self {
            ids: HashMap::new(),
            found: Vec::new(),
        }
    }
}

impl<Target: ?Sized, Found> Paths<Target, Found> {
    /// Adds `found` at `path`; the same path twice is [`Kind::Repeated`].
    ///
    /// # Errors
    /// [`Kind::Repeated`] when `path` is already in these paths.
    ///
    /// # Panics
    /// When these paths hold more than `u32::MAX` entries.
    pub fn insert(&mut self, path: String, found: Found) -> Result<Id<Target>, Kind> {
        if self.ids.contains_key(&path) {
            return Err(Kind::Repeated(path));
        }
        let id = Id::of(u32::try_from(self.found.len()).expect("fewer than 2^32 nodes"));
        self.ids.insert(path, id);
        self.found.push(found);
        Ok(id)
    }

    #[must_use]
    pub fn find(&self, path: &str) -> Option<Id<Target>> {
        self.ids.get(path).copied()
    }

    /// What was found for each path, in the order they were added.
    #[must_use]
    pub fn all(&self) -> &[Found] {
        &self.found
    }

    #[must_use]
    pub fn found(&self, id: Id<Target>) -> &Found {
        &self.found[id.index() as usize]
    }

    /// What was found at `id`, to change: a layout an addition is joined to (0048).
    pub fn found_mut(&mut self, id: Id<Target>) -> &mut Found {
        &mut self.found[id.index() as usize]
    }
}
