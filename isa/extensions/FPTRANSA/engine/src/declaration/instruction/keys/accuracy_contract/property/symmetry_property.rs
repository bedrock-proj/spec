#[declaration]
pub struct SymmetryProperty {
    #[yaml(key = "symmetry")]
    symmetry: Symmetry,
}

#[declaration]
pub enum Symmetry {
    #[yaml(word = "even")]
    Even,
    #[yaml(word = "odd")]
    Odd,
}
use bedrock_declaration::declaration;
