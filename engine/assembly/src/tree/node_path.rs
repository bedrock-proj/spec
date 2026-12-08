use bedrock_declaration::building::segments::Segments;

/// The path of a node (`isa/registers/GENERAL/R0`).
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct NodePath(String);

impl NodePath {
    #[must_use]
    pub fn of(segments: &Segments<'_>) -> Self {
        Self(segments.text())
    }

    /// The path of the member `name` of this node: `<path>#<name>`.
    #[must_use]
    pub fn member(&self, name: &str) -> String {
        format!("{}#{name}", self.0)
    }

    /// The path of the child `name` of this node: `<path>/<name>`.
    #[must_use]
    pub fn child(&self, name: &str) -> String {
        format!("{}/{name}", self.0)
    }

    #[must_use]
    pub fn text(&self) -> &str {
        &self.0
    }
}
