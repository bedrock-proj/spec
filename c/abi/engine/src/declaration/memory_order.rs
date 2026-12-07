pub mod order;

use bedrock_declaration::collection::Map as MapCollection;
use bedrock_declaration::declaration;

use crate::declaration::memory_order::order::Order;

#[declaration]
pub struct MemoryOrder {
    #[yaml(key = "orders")]
    orders: MapCollection<Order>,
}
