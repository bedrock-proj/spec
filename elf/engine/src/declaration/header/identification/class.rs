use bedrock_declaration::declaration;

/// The file class of the ELF identification (`EI_CLASS`).
#[declaration]
pub enum Class {
    #[yaml(word = "ELFCLASSNONE")]
    Invalid,
    #[yaml(word = "ELFCLASS32")]
    Class32,
    #[yaml(word = "ELFCLASS64")]
    Class64,
}
