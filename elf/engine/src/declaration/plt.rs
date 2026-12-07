pub mod form;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Assembly;

use crate::declaration::plt::form::Form;

#[declaration]
pub struct Plt {
    #[yaml(key = "bytes")]
    bytes: Integer,
    #[yaml(key = "align")]
    align: Integer,
    #[yaml(key = "forms")]
    forms: ListCollection<Form>,
    #[yaml(key = "padding")]
    padding: Assembly,
}
