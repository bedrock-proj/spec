use bedrock_assembly::abi::member::Member;
use bedrock_assembly::abi::target_paths::target_paths;

use crate::declaration::code_model::CodeModel as CodeModelDeclaration;
use crate::declaration::dwarf::Dwarf as DwarfDeclaration;
use crate::declaration::got::Got as GotDeclaration;
use crate::declaration::header::Header as HeaderDeclaration;
use crate::declaration::plt::Plt as PltDeclaration;
use crate::declaration::properties::Properties as PropertiesDeclaration;
use crate::declaration::properties::property::Property;
use crate::declaration::properties::property::bit::Bit;
use crate::declaration::relocation::Relocation as RelocationDeclaration;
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
use crate::tree::assembled::Assembled;

target_paths! {
    Assembled<'t, 'd, 'e>;
    code_models: CodeModelDeclaration => CodeModel<'e>,
    dwarfs: DwarfDeclaration => Dwarf<'e>,
    gots: GotDeclaration => Got<'e>,
    headers: HeaderDeclaration => Header<'e>,
    plts: PltDeclaration => Plt<'e>,
    properties: PropertiesDeclaration => Properties<'e>,
    relocations: RelocationDeclaration => Relocation<'e>,
    section_flags: SectionFlagsDeclaration => SectionFlags<'e>,
    tcbs: TcbDeclaration => Tcb<'e>,
    tlses: TlsDeclaration => Tls<'e>,
    tlsdescs: TlsdescDeclaration => Tlsdesc<'e>,
    program_properties: Property => Member<'e, Property>,
    bits: Bit => Member<'e, Bit>,
}
