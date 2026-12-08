pub mod r#type;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;

use crate::declaration::types::r#type::Type;

#[declaration]
pub struct Types {
    #[members]
    #[yaml(key = "types")]
    types: ListCollection<Type>,
}
