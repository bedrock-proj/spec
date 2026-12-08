use crate::check::field_value_width::any_table_codes::AnyTableCodes;
use crate::check::field_value_width::table_codes::TableCodes;
use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::node_path::NodePath;

/// A table (`isa/size`), of any item type.
pub struct Table<'d> {
    declarations: Declarations<'d, dyn AnyTableCodes<'d>>,
    path: NodePath,
    /// Each addition a later module writes to it, with its module, in module order (0071, 0092).
    additions: Vec<(&'d dyn TableCodes<'d>, Module)>,
}

impl<'d> Table<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d (dyn AnyTableCodes<'d> + 'static),
        path: NodePath,
        module: Module,
    ) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
            additions: Vec::new(),
        }
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d dyn AnyTableCodes<'d> {
        self.declarations.first()
    }

    /// Each addition a later module writes to it, with its module, in module order.
    #[must_use]
    pub fn additions(&self) -> &[(&'d dyn TableCodes<'d>, Module)] {
        &self.additions
    }

    /// Keeps an addition `module` writes to it, after those kept.
    pub fn join(&mut self, addition: &'d dyn TableCodes<'d>, module: Module) {
        self.additions.push((addition, module));
    }
}

keeps!(Table, dyn AnyTableCodes<'d>);
