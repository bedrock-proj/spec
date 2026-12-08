use bedrock_declaration::reference::references::References;
use bedrock_fp::declaration::instruction::keys::Keys as FpKeys;
use bedrock_fptransa::declaration::instruction::keys::Keys as FptransaKeys;

use crate::name::names::Names;
use crate::node::node::Node;
use crate::node::register::Register;
use crate::node::register::role::Role;

/// The keys a module adds to its instructions, as an instruction resolves its names: the names
/// they hold that are found elsewhere than in the instruction (0090).
pub trait KeysNames<'d> {
    /// Hands each name the keys hold that is not the instruction's to `names`, rebased on what
    /// it is found in.
    fn resolve_keys_names(&self, names: &mut Names<'_, 'd>);
}

/// The base adds no keys.
impl KeysNames<'_> for () {
    fn resolve_keys_names(&self, _names: &mut Names<'_, '_>) {}
}

/// The letters of `fflags` are fields of the layout of the register the role node names
/// `fflags` (0090, 0092).
impl<'d> KeysNames<'d> for FpKeys {
    fn resolve_keys_names(&self, names: &mut Names<'_, 'd>) {
        let Some(fflags) = self.fflags() else {
            return;
        };
        let assembled = names.assembled();
        let Some(register) = Role::find(assembled)
            .and_then(Role::fflags)
            .and_then(|register| Register::find_named(register, assembled))
        else {
            return;
        };
        fflags.resolve_references(&mut names.rebased(register.path()));
    }
}

/// FPTRANSA's instructions have FP's keys.
impl<'d> KeysNames<'d> for FptransaKeys {
    fn resolve_keys_names(&self, names: &mut Names<'_, 'd>) {
        self.fp().resolve_keys_names(names);
    }
}
