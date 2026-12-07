use bedrock_declaration::declaration;

/// The data encoding of the ELF identification (`EI_DATA`).
#[declaration]
pub enum Data {
    #[yaml(word = "ELFDATANONE")]
    Invalid,
    #[yaml(word = "ELFDATA2LSB")]
    LittleEndian,
    #[yaml(word = "ELFDATA2MSB")]
    BigEndian,
}
