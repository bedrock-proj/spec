use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Math as LatexMath;

#[declaration]
pub struct MonotonicProperty {
    #[yaml(key = "monotonic")]
    monotonic: Monotonic,
    #[yaml(key = "over")]
    over: Option<LatexMath>,
}

#[declaration]
pub enum Monotonic {
    #[yaml(word = "nondecreasing")]
    Nondecreasing,
    #[yaml(word = "nonincreasing")]
    Nonincreasing,
}
