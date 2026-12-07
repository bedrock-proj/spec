use derive_visitor::Drive;

use crate::value::letter::LetterLiteral;

#[derive(Debug, Drive)]
pub enum Bit {
    Zero,
    One,
    Blank,
    Letter(LetterLiteral),
}
