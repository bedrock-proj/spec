//! Every declaration the node builders walk implements `Children`, and every declaration the
//! resolver walks implements `References`; the walk of each type, and the bounds it needs, must
//! be solvable (0088).

use bedrock_declaration::building::adds::Adds;
use bedrock_declaration::building::build::Build;
use bedrock_declaration::building::children::Children;
use bedrock_declaration::reference::fill::Fill;
use bedrock_declaration::reference::references::References;

/// A builder that takes every child and every addition.
struct Everything;

impl<'d, T: ?Sized> Build<'d, T> for Everything {
    fn build(&mut self, _child: &'d T, _at: bedrock_declaration::building::segments::Segments<'d>) {
    }
}

impl<'d> Adds<'d> for Everything {
    fn add(
        &mut self,
        _addition: &'d bedrock_declaration::failure::place::Place,
        _at: &bedrock_declaration::building::segments::Segments<'d>,
    ) {
    }
}

/// A resolver that fills every reference.
struct EveryTarget;

impl<T: ?Sized + 'static> Fill<T> for EveryTarget {
    fn fill(&mut self, _reference: &bedrock_declaration::reference::Reference<T>) {}
}

fn walks<'d, T: Children<'d, Everything>>() {}

fn refers<T: References<EveryTarget>>() {}

#[test]
fn the_roots_of_every_module_can_be_walked() {
    walks::<bedrock_isa::declaration::record::Record>();
    walks::<bedrock_isa::declaration::instruction::Instruction>();
    walks::<bedrock_isa::declaration::module::Module>();
    walks::<bedrock_isa::declaration::register::Register>();
    walks::<bedrock_fp::declaration::instruction::Instruction>();
    walks::<bedrock_fp::declaration::module::Module>();
    walks::<bedrock_vector::declaration::module::Module>();
    walks::<bedrock_cfi::declaration::module::Module>();
    walks::<bedrock_fptransa::declaration::module::Module>();
    walks::<bedrock_vectorfp::declaration::module::Module>();
    walks::<bedrock_elf::declaration::root::Root>();
    walks::<bedrock_c_abi::declaration::root::Root>();
}

#[test]
fn the_references_of_every_module_can_be_walked() {
    refers::<bedrock_isa::declaration::record::Record>();
    refers::<bedrock_isa::declaration::instruction::Instruction>();
    refers::<bedrock_isa::declaration::module::Module>();
    refers::<bedrock_isa::declaration::register::Register>();
    refers::<bedrock_fp::declaration::instruction::Instruction>();
    refers::<bedrock_fp::declaration::module::Module>();
    refers::<bedrock_vector::declaration::module::Module>();
    refers::<bedrock_cfi::declaration::module::Module>();
    refers::<bedrock_fptransa::declaration::module::Module>();
    refers::<bedrock_vectorfp::declaration::module::Module>();
    refers::<bedrock_elf::declaration::root::Root>();
    refers::<bedrock_c_abi::declaration::root::Root>();
}
