use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::name::Name;

use crate::declaration::registers::r#return::class::Class as ReturnClass;

#[declaration(referable)]
pub struct Type {
    #[yaml(key = "aliases")]
    aliases: Option<OrderedList<Name>>,
    #[yaml(key = "return_class")]
    return_class: ReturnClass,
    #[yaml(key = "bytes")]
    bytes: Integer,
    #[yaml(key = "align")]
    align: Integer,
}
