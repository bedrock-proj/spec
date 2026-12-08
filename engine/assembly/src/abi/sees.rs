use crate::tree::paths::Paths;

/// The `Paths` of a target type an ABI reference can have: the ISA tree's for an ISA type, the
/// ELF tree's for an ELF type, and an ABI's own for its own type (0049, 0089). Every module's
/// nodes and members are seen from an ABI (0043).
pub trait Sees<Target: ?Sized> {
    type Found;

    fn paths(&self) -> &Paths<Target, Self::Found>;
}
