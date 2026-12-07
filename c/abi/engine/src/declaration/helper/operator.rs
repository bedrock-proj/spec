use bedrock_declaration::declaration;

#[declaration]
pub enum Operator {
    #[yaml(word = "add")]
    Add,
    #[yaml(word = "convert")]
    Convert,
    #[yaml(word = "divide")]
    Divide,
    #[yaml(word = "equal")]
    Equal,
    #[yaml(word = "greater")]
    Greater,
    #[yaml(word = "greater_equal")]
    GreaterEqual,
    #[yaml(word = "less")]
    Less,
    #[yaml(word = "less_equal")]
    LessEqual,
    #[yaml(word = "multiply")]
    Multiply,
    #[yaml(word = "not_equal")]
    NotEqual,
    #[yaml(word = "remainder")]
    Remainder,
    #[yaml(word = "shift_left")]
    ShiftLeft,
    #[yaml(word = "shift_right_arithmetic")]
    ShiftRightArithmetic,
    #[yaml(word = "shift_right_logical")]
    ShiftRightLogical,
    #[yaml(word = "subtract")]
    Subtract,
    #[yaml(word = "unordered")]
    Unordered,
}
