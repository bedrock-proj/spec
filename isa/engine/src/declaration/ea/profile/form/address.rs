pub mod component;

use crate::declaration::ea::profile::form::address::component::Component;
use bedrock_declaration::declaration;

#[declaration]
pub struct Address {
    #[yaml(key = "base")]
    base: Option<Component>,
    #[yaml(key = "index")]
    index: Option<Component>,
    #[yaml(key = "segment")]
    segment: Option<Component>,
}
