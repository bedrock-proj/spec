use bedrock_declaration::declaration;

use crate::value::integer::Integer;

/// A field of the table of `Item`s: the bits an entry's encoding gives it.
#[declaration]
pub struct Field<Item> {
    #[yaml(key = "bits")]
    bits: Integer,
}
