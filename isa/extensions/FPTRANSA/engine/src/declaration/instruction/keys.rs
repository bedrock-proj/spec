pub mod accuracy_contract;

use crate::declaration::instruction::keys::accuracy_contract::AccuracyContract;
use bedrock_declaration::declaration;

#[declaration]
pub struct Keys {
    #[yaml(flatten)]
    fp: bedrock_fp::declaration::instruction::keys::Keys,
    #[yaml(key = "accuracy_contract")]
    accuracy_contract: AccuracyContract,
}
