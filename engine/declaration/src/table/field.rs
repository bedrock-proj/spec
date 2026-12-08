use bedrock_declaration::declaration;

use crate::value::integer::Integer;

/// A field of the encoding of `Item`s, in a table or beside a collection: the bits an item's
/// encoding gives it.
#[declaration(referable)]
pub struct Field<Item> {
    #[yaml(key = "bits")]
    bits: Integer,
}
