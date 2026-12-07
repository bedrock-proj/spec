use bedrock_declaration::declaration;
use bedrock_declaration::set::Set;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration]
#[yaml(file = "extension.yaml")]
pub struct Extension {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "depends")]
    depends: Option<Set<Box<Extension>>>,
}
