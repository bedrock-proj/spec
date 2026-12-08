use bedrock_assembly::abi::assembled::Assembled as AbiAssembled;
use bedrock_assembly::abi::build_node::build_node;
use bedrock_assembly::abi::member::Member;
use bedrock_assembly::tree::node_path::NodePath;
use bedrock_declaration::building::build::Build;
use bedrock_declaration::building::children::Children;
use bedrock_declaration::building::segments::Segments;
use bedrock_declaration::reading::located::Located;
use bedrock_elf::tree::tree::Tree as ElfTree;

use crate::declaration::atomics::Atomics as AtomicsDeclaration;
use crate::declaration::call_relocation::CallRelocation as CallRelocationDeclaration;
use crate::declaration::helper::Helper as HelperDeclaration;
use crate::declaration::memory_order::MemoryOrder as MemoryOrderDeclaration;
use crate::declaration::registers::preservation::Preservation as PreservationDeclaration;
use crate::declaration::registers::r#return::Return as ReturnDeclaration;
use crate::declaration::registers::r#return::class::Class;
use crate::declaration::root::Root;
use crate::declaration::stack::Stack as StackDeclaration;
use crate::declaration::types::Types as TypesDeclaration;
use crate::declaration::types::r#type::Type;
use crate::node::atomics::Atomics;
use crate::node::call_relocation::CallRelocation;
use crate::node::helper::Helper;
use crate::node::memory_order::MemoryOrder;
use crate::node::registers::preservation::Preservation;
use crate::node::registers::r#return::Return;
use crate::node::stack::Stack;
use crate::node::types::Types;
use crate::tree::target_paths::TargetPaths;

/// The C ABI's tree as it is built: a node for each child the `c/abi` root reads, and each node
/// and member in the `Paths` of the C ABI target types it is, on top of the ELF tree it is given,
/// which is on top of the ISA tree (0049, 0089). `'t` borrows the trees below, `'d` is the ISA
/// declarations', and `'e` the `c/abi` root's, so the C ABI tree can be built again from its root
/// while the trees below live.
pub type Assembled<'t, 'd, 'e> = AbiAssembled<'t, 'e, ElfTree<'t, 'd, 't>, Root, TargetPaths<'e>>;

build_node! {
    Assembled<'t, 'd, 'e>;
    AtomicsDeclaration => Atomics,
    CallRelocationDeclaration => CallRelocation,
    HelperDeclaration => Helper,
    MemoryOrderDeclaration => MemoryOrder,
    PreservationDeclaration => Preservation,
    ReturnDeclaration => Return,
    StackDeclaration => Stack,
    TypesDeclaration => Types,
}

/// A C type of `types.yaml` is a member of the types, `c/abi/types#<name>`.
impl<'e> Build<'e, Type> for Assembled<'_, '_, 'e> {
    fn build(&mut self, r#type: &'e Type, at: Segments<'e>) {
        self.insert::<Type>(
            &at,
            Member::of(r#type, NodePath::of(&at.holder())),
            r#type.place(),
        );
        r#type.build_children(self, &at);
    }
}

/// A return class is a member of the return registers, `c/abi/registers/return#<name>`.
impl<'e> Build<'e, Class> for Assembled<'_, '_, 'e> {
    fn build(&mut self, class: &'e Class, at: Segments<'e>) {
        self.insert::<Class>(
            &at,
            Member::of(class, NodePath::of(&at.holder())),
            class.place(),
        );
        class.build_children(self, &at);
    }
}
