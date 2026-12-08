use bedrock_assembly::abi::member::Member;
use bedrock_assembly::abi::target_paths::target_paths;

use crate::declaration::atomics::Atomics as AtomicsDeclaration;
use crate::declaration::call_relocation::CallRelocation as CallRelocationDeclaration;
use crate::declaration::helper::Helper as HelperDeclaration;
use crate::declaration::memory_order::MemoryOrder as MemoryOrderDeclaration;
use crate::declaration::registers::preservation::Preservation as PreservationDeclaration;
use crate::declaration::registers::r#return::Return as ReturnDeclaration;
use crate::declaration::registers::r#return::class::Class;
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
use crate::tree::assembled::Assembled;

target_paths! {
    Assembled<'t, 'd, 'e>;
    atomics: AtomicsDeclaration => Atomics<'e>,
    call_relocations: CallRelocationDeclaration => CallRelocation<'e>,
    helpers: HelperDeclaration => Helper<'e>,
    memory_orders: MemoryOrderDeclaration => MemoryOrder<'e>,
    preservations: PreservationDeclaration => Preservation<'e>,
    returns: ReturnDeclaration => Return<'e>,
    stacks: StackDeclaration => Stack<'e>,
    types: TypesDeclaration => Types<'e>,
    c_types: Type => Member<'e, Type>,
    return_classes: Class => Member<'e, Class>,
}
