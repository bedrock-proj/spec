use bedrock_declaration::declaration;
use bedrock_declaration::reference::Reference;
use bedrock_elf::declaration::relocation::Relocation;

#[declaration]
pub struct Forms {
    #[yaml(key = "direct")]
    direct: Reference<Relocation>,
    #[yaml(key = "direct_short")]
    direct_short: Reference<Relocation>,
    #[yaml(key = "plt")]
    plt: Reference<Relocation>,
    #[yaml(key = "plt_short")]
    plt_short: Reference<Relocation>,
    #[yaml(key = "plt_address")]
    plt_address: Reference<Relocation>,
}
