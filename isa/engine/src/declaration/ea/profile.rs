pub mod any_profile;
pub mod form;

use bedrock_declaration::collection::Directory as DirectoryCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::ea::profile::form::Form;
use crate::declaration::event::class::event::Event;

#[declaration]
pub struct Profile<Kind = form::kind::Kind> {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "compact_bits")]
    compact_bits: Integer,
    #[yaml(key = "default_event")]
    default_event: Event,
    #[child(list = "form.yaml", item = "form.yaml")]
    forms: DirectoryCollection<Form<Kind>>,
}
