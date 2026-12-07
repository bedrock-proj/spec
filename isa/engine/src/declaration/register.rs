pub mod format;
pub mod group;
pub mod reset;
pub mod role;

use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::bit_layout::BitLayout;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::cpuid::class::leaf::index::Kind as IndexKind;
use crate::declaration::register::format::Format;
use crate::declaration::register::reset::Reset;

#[declaration]
#[yaml(file = "register.yaml")]
pub struct Register {
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "array")]
    array: Option<MapCollection<Range<Integer>>>,
    #[yaml(key = "encoding")]
    encoding: Option<Integer>,
    #[yaml(key = "encoding_base")]
    encoding_base: Option<Integer>,
    #[yaml(key = "layout")]
    layout: Option<BitLayout>,
    #[yaml(key = "format")]
    format: Option<Format>,
    #[yaml(key = "reset")]
    reset: Option<Reset>,
    #[yaml(key = "availability")]
    availability: Option<LayoutField<IndexKind>>,
    #[yaml(key = "access")]
    access: Option<Access>,
}

#[declaration]
pub enum Access {
    #[yaml(word = "read_only")]
    ReadOnly,
}
