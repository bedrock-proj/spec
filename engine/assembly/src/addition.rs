use bedrock_declaration::reference::emptier::Emptier;

use crate::extension_module::ExtensionModule;

/// An extension's module as read, given the name of its extension (`FP`): the item of the base's
/// list with the same name is its pair (0043). It borrows the module as `&'d mut`, so that while
/// a tree built from it lives no other tree is built from it (0046).
pub struct Addition<'d> {
    name: &'d str,
    module: &'d mut dyn ExtensionModule<'d>,
}

impl<'d> Addition<'d> {
    #[must_use]
    pub fn of(name: &'d str, module: &'d mut dyn ExtensionModule<'d>) -> Self {
        Self { name, module }
    }

    /// `derive_getters` would borrow `self` for `'d` for this, which an addition held while it
    /// is paired cannot give.
    #[must_use]
    pub fn name(&self) -> &'d str {
        self.name
    }

    /// Empties every reference the module holds, for a build to start from the empty state
    /// (0046).
    pub(crate) fn empty(&mut self) {
        Emptier::empty(&mut *self.module);
    }

    /// The module, borrowed as `&'d` from now on: what a build walks once it is emptied.
    pub(crate) fn into_module(self) -> &'d dyn ExtensionModule<'d> {
        self.module
    }
}
