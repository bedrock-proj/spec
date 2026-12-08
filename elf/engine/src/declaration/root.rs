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

#[declaration(root)]
pub struct Root {
    #[child(
        directory = "code_models",
        list = "code_model.yaml",
        item = "code_model.yaml"
    )]
    code_models: DirectoryCollection<CodeModel>,
    #[child(directory = ".", file = "dwarf.yaml", part = "dwarf")]
    dwarf: Dwarf,
    #[child(directory = ".", file = "got.yaml", part = "got")]
    got: Got,
    #[child(directory = ".", file = "header.yaml", part = "header")]
    header: Header,
    #[child(directory = ".", file = "plt.yaml", part = "plt")]
    plt: Plt,
    #[child(directory = ".", file = "properties.yaml", part = "properties")]
    properties: Properties,
    #[child(
        directory = "relocations",
        list = "relocation.yaml",
        item = "relocation.yaml"
    )]
    relocations: DirectoryCollection<Relocation>,
    #[child(directory = ".", file = "section_flags.yaml", part = "section_flags")]
    section_flags: SectionFlags,
    #[child(directory = ".", file = "tcb.yaml", part = "tcb")]
    tcb: Tcb,
    #[child(directory = ".", file = "tls.yaml", part = "tls")]
    tls: Tls,
    #[child(directory = ".", file = "tlsdesc.yaml", part = "tlsdesc")]
    tlsdesc: Tlsdesc,
}
