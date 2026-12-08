use bedrock_assembly::abi::assembled::Assembled as AbiAssembled;
use bedrock_assembly::abi::build_node::build_node;
use bedrock_assembly::abi::member::Member;
use bedrock_assembly::tree::node_path::NodePath;
use bedrock_assembly::tree::tree::Tree as IsaTree;
use bedrock_declaration::building::build::Build;
use bedrock_declaration::building::children::Children;
use bedrock_declaration::building::segments::Segments;
use bedrock_declaration::reading::located::Located;

use crate::declaration::code_model::CodeModel as CodeModelDeclaration;
use crate::declaration::dwarf::Dwarf as DwarfDeclaration;
use crate::declaration::got::Got as GotDeclaration;
use crate::declaration::header::Header as HeaderDeclaration;
use crate::declaration::plt::Plt as PltDeclaration;
use crate::declaration::properties::Properties as PropertiesDeclaration;
use crate::declaration::properties::property::Property;
use crate::declaration::properties::property::bit::Bit;
use crate::declaration::relocation::Relocation as RelocationDeclaration;
use crate::declaration::root::Root;
use crate::declaration::section_flags::SectionFlags as SectionFlagsDeclaration;
use crate::declaration::tcb::Tcb as TcbDeclaration;
use crate::declaration::tls::Tls as TlsDeclaration;
use crate::declaration::tlsdesc::Tlsdesc as TlsdescDeclaration;
use crate::node::code_model::CodeModel;
use crate::node::dwarf::Dwarf;
use crate::node::got::Got;
use crate::node::header::Header;
use crate::node::plt::Plt;
use crate::node::properties::Properties;
use crate::node::relocation::Relocation;
use crate::node::section_flags::SectionFlags;
use crate::node::tcb::Tcb;
use crate::node::tls::Tls;
use crate::node::tlsdesc::Tlsdesc;
use crate::tree::target_paths::TargetPaths;

/// The ELF ABI's tree as it is built: a node for each child the `elf` root reads, and each node
/// and member in the `Paths` of the ELF target types it is, on top of the ISA tree it is given
/// (0049, 0089). `'t` borrows the ISA tree, `'d` is the ISA declarations', and `'e` the `elf`
/// root's, so the ELF tree can be built again from its root while the ISA tree lives.
pub type Assembled<'t, 'd, 'e> = AbiAssembled<'t, 'e, IsaTree<'d>, Root, TargetPaths<'e>>;

build_node! {
    Assembled<'t, 'd, 'e>;
    CodeModelDeclaration => CodeModel,
    DwarfDeclaration => Dwarf,
    GotDeclaration => Got,
    HeaderDeclaration => Header,
    PltDeclaration => Plt,
    PropertiesDeclaration => Properties,
    RelocationDeclaration => Relocation,
    SectionFlagsDeclaration => SectionFlags,
    TcbDeclaration => Tcb,
    TlsDeclaration => Tls,
    TlsdescDeclaration => Tlsdesc,
}

/// A property is a member of the properties, `#<property>`; its bits are its members.
impl<'e> Build<'e, Property> for Assembled<'_, '_, 'e> {
    fn build(&mut self, property: &'e Property, at: Segments<'e>) {
        self.insert::<Property>(
            &at,
            Member::of(property, NodePath::of(&at.holder())),
            property.place(),
        );
        property.build_children(self, &at);
    }
}

/// A bit of a property is a member of the properties, `#<property>.<bit>`.
impl<'e> Build<'e, Bit> for Assembled<'_, '_, 'e> {
    fn build(&mut self, bit: &'e Bit, at: Segments<'e>) {
        self.insert::<Bit>(
            &at,
            Member::of(bit, NodePath::of(&at.holder())),
            bit.place(),
        );
        bit.build_children(self, &at);
    }
}
