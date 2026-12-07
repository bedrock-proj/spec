use bedrock_declaration::declaration;
use bedrock_elf::declaration::relocation::Relocation;

#[declaration]
pub struct Forms {
    #[yaml(key = "direct")]
    direct: Relocation,
    #[yaml(key = "direct_short")]
    direct_short: Relocation,
    #[yaml(key = "plt")]
    plt: Relocation,
    #[yaml(key = "plt_short")]
    plt_short: Relocation,
    #[yaml(key = "plt_address")]
    plt_address: Relocation,
}
