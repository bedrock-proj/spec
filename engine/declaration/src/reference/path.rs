/// Where a reference points, as the YAML writes it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Path {
    /// `isa/…`, `elf/…` or `c/abi/…`, with an optional `#member`.
    Absolute(String),
    /// `./…`, under the base its place names.
    Relative(String),
    /// A name without a path, looked up under `base` or where its place says.
    Name {
        base: Option<Box<Path>>,
        name: String,
    },
}

impl Path {
    /// The path of a `!ref` scalar, or nothing when the text is not one.
    #[must_use]
    pub fn parse(text: &str) -> Option<Self> {
        if let Some(rest) = text.strip_prefix("./") {
            return (!rest.is_empty()).then(|| Self::Relative(rest.to_owned()));
        }
        ["isa/", "elf/", "c/abi/"]
            .iter()
            .any(|root| text.strip_prefix(root).is_some_and(|rest| !rest.is_empty()))
            .then(|| Self::Absolute(text.to_owned()))
    }
}
