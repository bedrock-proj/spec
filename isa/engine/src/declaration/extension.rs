use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration(referable)]
pub struct Extension {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "depends")]
    depends: Option<Set<Reference<Extension>>>,
}
