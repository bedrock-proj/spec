pub mod group;
pub mod role;

use bedrock_isa::declaration::register::Register as RegisterDeclaration;
use derive_getters::Getters;

use crate::module::Module;
use crate::node::declarations::Declarations;
use crate::node::keeps::keeps;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::node_path::NodePath;

/// A register: of a group (`isa/registers/GENERAL/R3`), or a control register
/// (`isa/control_registers/PTCR`, D32). The registers of a template (`R{n}`) borrow one
/// declaration (0043).
#[derive(Getters)]
pub struct Register<'d> {
    #[getter(skip)]
    declarations: Declarations<'d, RegisterDeclaration>,
    #[getter(skip)]
    path: NodePath,
    /// The node it is a child of: its group, or the list of control registers, whose `fields`
    /// its encoding's keys name (0090).
    parent: NodePath,
    /// The name it is found by in its parent: `R3` for the register `R{n}` gives at 3.
    name: String,
    /// Whether it is the first register its declaration gives, which alone resolves the
    /// declaration's names, so that each is resolved once (0046).
    first: bool,
}

impl<'d> Register<'d> {
    #[must_use]
    pub fn of(
        declaration: &'d RegisterDeclaration,
        path: NodePath,
        parent: NodePath,
        name: String,
        first: bool,
        module: Module,
    ) -> Self {
        Self {
            declarations: Declarations::of(declaration, module),
            path,
            parent,
            name,
            first,
        }
    }

    /// The register node `register` names by a reference pass 2 filled; nothing for a register
    /// written in place.
    #[must_use]
    pub fn find_named<'a>(
        register: &RegisterDeclaration,
        assembled: &'a Assembled<'d>,
    ) -> Option<&'a Self> {
        let RegisterDeclaration::Reference(reference) = register else {
            return None;
        };
        let id = reference.target()?;
        Some(Lookup::<RegisterDeclaration>::paths(assembled.target_paths()).found(id))
    }

    /// The declaration of the module that declares its path first.
    #[must_use]
    pub fn declaration(&self) -> &'d RegisterDeclaration {
        self.declarations.first()
    }
}

keeps!(Register, RegisterDeclaration);
