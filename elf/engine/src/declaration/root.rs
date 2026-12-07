use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;

use crate::declaration::code_model::CodeModel;
use crate::declaration::dwarf::Dwarf;
use crate::declaration::got::Got;
use crate::declaration::header::Header;
use crate::declaration::plt::Plt;
use crate::declaration::properties::Properties;
use crate::declaration::relocation::Relocation;
use crate::declaration::section_flags::SectionFlags;
use crate::declaration::tcb::Tcb;
use crate::declaration::tls::Tls;
use crate::declaration::tlsdesc::Tlsdesc;

#[declaration]
pub struct Root {
    #[child(directory = "code_models", list = "code_model.yaml")]
    code_models: DirectoryCollection<CodeModel>,
    #[child(directory = ".", part = "dwarf")]
    dwarf: Dwarf,
    #[child(directory = ".", part = "got")]
    got: Got,
    #[child(directory = ".", part = "header")]
    header: Header,
    #[child(directory = ".", part = "plt")]
    plt: Plt,
    #[child(directory = ".", part = "properties")]
    properties: Properties,
    #[child(directory = "relocations", list = "relocation.yaml")]
    relocations: DirectoryCollection<Relocation>,
    #[child(directory = ".", part = "section_flags")]
    section_flags: SectionFlags,
    #[child(directory = ".", part = "tcb")]
    tcb: Tcb,
    #[child(directory = ".", part = "tls")]
    tls: Tls,
    #[child(directory = ".", part = "tlsdesc")]
    tlsdesc: Tlsdesc,
}
