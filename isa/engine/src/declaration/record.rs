pub mod described_slot;
pub mod layout_slot;
pub mod registers_slot;

use bedrock_declaration::collection::OrderedList;
use bedrock_declaration::declaration;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::Latex as LatexText;

use crate::declaration::record::described_slot::DescribedSlot;
use crate::declaration::record::layout_slot::LayoutSlot;
use crate::declaration::record::registers_slot::RegistersSlot;

#[declaration(referable)]
pub struct Record {
    #[yaml(key = "title")]
    title: LatexText,
    #[yaml(key = "description")]
    description: LatexText,
    #[yaml(key = "align")]
    align: Integer,
    #[members]
    #[yaml(key = "slots")]
    slots: OrderedList<Slot>,
    #[members]
    #[yaml(key = "payload_slots")]
    payload_slots: Option<OrderedList<DescribedSlot>>,
}

#[declaration(referable)]
pub enum Slot {
    #[yaml(key = "registers")]
    Registers(RegistersSlot),
    Described(DescribedSlot),
    #[yaml(key = "layout")]
    Layout(LayoutSlot),
}
