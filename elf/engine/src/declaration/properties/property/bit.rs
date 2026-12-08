use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;
use bedrock_isa::declaration::extension::Extension;

#[declaration(referable)]
pub struct Bit {
    #[yaml(key = "bit")]
    bit: Integer,
    #[yaml(key = "description")]
    description: Option<LatexText>,
    #[yaml(key = "extension")]
    extension: Option<Reference<Extension>>,
}
