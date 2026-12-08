use bedrock_declaration::declaration;
use bedrock_declaration::value::name::Name;
use bedrock_declaration::value::text::Latex as LatexText;

#[declaration(referable)]
pub struct DescribedSlot {
    #[yaml(key = "name")]
    name: Name,
    #[yaml(key = "description")]
    description: LatexText,
}
