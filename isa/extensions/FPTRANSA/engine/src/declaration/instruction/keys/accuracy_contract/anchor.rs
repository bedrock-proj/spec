use bedrock_declaration::declaration;
use bedrock_declaration::map::Map;
use bedrock_declaration::value::text::Math as LatexMath;
use bedrock_isa::declaration::instruction::operand::Operand;

#[declaration]
pub struct Anchor {
    #[yaml(key = "source")]
    source: LatexMath,
    #[yaml(key = "result")]
    result: Map<Operand, LatexMath>,
}
