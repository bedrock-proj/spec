pub mod field;
pub mod fixed;
pub mod overlap;
pub mod payload;
pub mod sum;

use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::value::bit_pattern::BitPattern;
use bedrock_declaration::value::boolean::Boolean;
use bedrock_declaration::value::text::Format as FormatText;

use crate::declaration::cpuid::class::leaf::index::Kind as IndexKind;
use crate::declaration::instruction::form::field::Field;
use crate::declaration::instruction::form::fixed::Fixed;
use crate::declaration::instruction::form::overlap::Overlap;
use crate::declaration::instruction::form::sum::Sum;
use crate::declaration::instruction::implicit::Implicit;
use crate::declaration::instruction::operand::Operand;
use crate::declaration::opcode_space::space::Space;

#[declaration]
pub struct Form<Payload = payload::Payload> {
    #[yaml(key = "opcode_space")]
    opcode_space: Space,
    #[yaml(key = "encoding")]
    encoding: Option<BitPattern>,
    #[yaml(key = "tbd")]
    tbd: Option<Boolean>,
    #[yaml(key = "operands")]
    operands: Option<MapCollection<Operand>>,
    #[yaml(key = "fields")]
    fields: Option<MapCollection<Field>>,
    #[yaml(key = "fixed")]
    fixed: Option<OrderedList<Fixed>>,
    #[yaml(key = "payload")]
    payload: Option<OrderedList<Payload>>,
    #[yaml(key = "implicit")]
    implicit: Option<MapCollection<Implicit>>,
    #[yaml(key = "required_cpuid")]
    required_cpuid: Option<LayoutField<IndexKind>>,
    #[yaml(key = "overlaps")]
    overlaps: Option<OrderedList<Overlap>>,
    #[yaml(key = "sums")]
    sums: Option<OrderedList<Sum>>,
    #[yaml(key = "syntax")]
    syntax: FormatText<Operand>,
}
