pub mod address;
pub mod any_form;
pub mod field;
pub mod kind;
pub mod variant;

use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::ea::profile::form::address::Address;
use crate::declaration::ea::profile::form::field::Field;
use crate::declaration::ea::profile::form::variant::Variant;

#[declaration]
#[yaml(file = "form.yaml")]
pub struct Form<Kind = kind::Kind> {
    #[yaml(key = "title")]
    title: LatexText,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "kind")]
    kind: Kind,
    #[yaml(key = "role")]
    role: Option<Role>,
    #[yaml(key = "fields")]
    fields: Option<MapCollection<Field>>,
    #[yaml(key = "address")]
    address: Option<Address>,
    #[yaml(key = "variants")]
    variants: OrderedList<Variant>,
}

#[declaration]
pub enum Role {
    #[yaml(word = "absolute")]
    Absolute,
}
