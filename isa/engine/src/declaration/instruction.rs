pub mod alias;
pub mod any_instruction;
pub mod flags;
pub mod form;
pub mod implicit;
pub mod operand;

use bedrock_declaration::collection::List as ListCollection;
use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::cpuid::class::leaf::index::Kind as IndexKind;
use crate::declaration::instruction::alias::Alias;
use crate::declaration::instruction::flags::Flags;
use crate::declaration::instruction::form::Form;
use crate::declaration::instruction::implicit::Implicit;
use crate::declaration::instruction::operand::Operand;

#[declaration]
#[yaml(file = "instruction.yaml")]
pub struct Instruction<Payload = form::payload::Payload, Keys = ()> {
    #[yaml(key = "title")]
    title: LatexText,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "repeat")]
    repeat: Option<Repeat>,
    #[yaml(key = "repcc_observes")]
    repcc_observes: Option<RepccObserves>,
    #[yaml(key = "privilege")]
    privilege: Option<Privilege>,
    #[yaml(key = "required_cpuid")]
    required_cpuid: Option<LayoutField<IndexKind>>,
    #[yaml(key = "aliases")]
    aliases: Option<ListCollection<Alias>>,
    #[yaml(key = "flags")]
    flags: Option<Flags>,
    #[yaml(key = "operands")]
    operands: Option<MapCollection<Operand>>,
    #[yaml(key = "implicit")]
    implicit: Option<MapCollection<Implicit>>,
    #[yaml(key = "forms")]
    forms: OrderedList<Form<Payload>>,
    #[yaml(flatten)]
    keys: Keys,
}

#[declaration]
pub enum Repeat {
    #[yaml(word = "rep")]
    Rep,
    #[yaml(word = "repcc")]
    Repcc,
}

#[declaration]
pub enum RepccObserves {
    #[yaml(word = "computed")]
    Computed,
    Operand(Operand),
}

#[declaration]
pub enum Privilege {
    #[yaml(word = "supervisor")]
    Supervisor,
}
