use bedrock_assembly::tree::node_path::NodePath;
use derive_getters::Getters;

use crate::declaration::tls::Tls as TlsDeclaration;
use bedrock_assembly::abi::child::child;

/// The thread-local storage models (`elf/tls`).
#[derive(Getters)]
pub struct Tls<'d> {
    declaration: &'d TlsDeclaration,
    path: NodePath,
}

impl<'d> Tls<'d> {
    #[must_use]
    pub fn of(declaration: &'d TlsDeclaration, path: NodePath) -> Self {
        Self { declaration, path }
    }
}

child!(Tls);
