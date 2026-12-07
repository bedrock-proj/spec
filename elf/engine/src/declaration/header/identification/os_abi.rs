use bedrock_declaration::declaration;

/// The operating system ABI of the ELF identification (`EI_OSABI`).
#[declaration]
pub enum OsAbi {
    #[yaml(word = "ELFOSABI_NONE")]
    SystemV,
    #[yaml(word = "ELFOSABI_HPUX")]
    Hpux,
    #[yaml(word = "ELFOSABI_NETBSD")]
    NetBsd,
    #[yaml(word = "ELFOSABI_GNU")]
    Gnu,
    #[yaml(word = "ELFOSABI_SOLARIS")]
    Solaris,
    #[yaml(word = "ELFOSABI_AIX")]
    Aix,
    #[yaml(word = "ELFOSABI_IRIX")]
    Irix,
    #[yaml(word = "ELFOSABI_FREEBSD")]
    FreeBsd,
    #[yaml(word = "ELFOSABI_TRU64")]
    Tru64,
    #[yaml(word = "ELFOSABI_MODESTO")]
    Modesto,
    #[yaml(word = "ELFOSABI_OPENBSD")]
    OpenBsd,
    #[yaml(word = "ELFOSABI_OPENVMS")]
    OpenVms,
    #[yaml(word = "ELFOSABI_NSK")]
    Nsk,
    #[yaml(word = "ELFOSABI_AROS")]
    Aros,
    #[yaml(word = "ELFOSABI_FENIXOS")]
    FenixOs,
    #[yaml(word = "ELFOSABI_CLOUDABI")]
    CloudAbi,
    #[yaml(word = "ELFOSABI_OPENVOS")]
    OpenVos,
}
