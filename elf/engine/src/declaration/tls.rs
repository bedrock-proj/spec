pub mod model;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::declaration;

use crate::declaration::tls::model::Model;

#[declaration]
pub struct Tls {
    #[yaml(key = "models")]
    models: ListCollection<Model>,
}
