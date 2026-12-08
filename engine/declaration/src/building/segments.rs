use std::borrow::Cow;

use crate::failure::place::Place;

/// The path of a node or member below the root of its module: `isa/registers/GENERAL`, or
/// `isa/event/frame#FRAME_CONTROL.STATUS`. A node part follows a `/`; the first member part
/// follows a `#`, the next ones a `.` (0043). A part that is a name the YAML writes keeps the
/// place it was read at (0091).
#[derive(Debug, Clone)]
pub struct Segments<'d> {
    parts: Vec<Part<'d>>,
}

/// A path part: its text, whether it is a member's, and the place of the name it was read from.
#[derive(Debug, Clone)]
struct Part<'d> {
    text: Cow<'d, str>,
    member: bool,
    place: Option<&'d Place>,
}

impl<'d> Segments<'d> {
    /// The path a reference writes: its node parts, and the member parts after a `#`.
    #[must_use]
    pub fn root(path: &'d str) -> Self {
        let (nodes, members) = path
            .split_once('#')
            .map_or((path, None), |(nodes, members)| (nodes, Some(members)));
        let mut segments = Self { parts: Vec::new() }.joined(nodes);
        for member in members.iter().flat_map(|members| members.split('.')) {
            segments.parts.push(Part {
                text: Cow::Borrowed(member),
                member: true,
                place: None,
            });
        }
        segments
    }

    /// The path with the node part `part` below it. `.` adds nothing, and `a/b` adds `a` and `b`.
    #[must_use]
    pub fn joined(&self, part: &'d str) -> Self {
        let mut parts = self.parts.clone();
        parts.extend(
            part.split('/')
                .filter(|piece| !matches!(*piece, "" | "."))
                .map(|piece| Part {
                    text: Cow::Borrowed(piece),
                    member: false,
                    place: None,
                }),
        );
        Self { parts }
    }

    /// The path with the node named `name` below it, as the YAML writes it at `place`.
    #[must_use]
    pub fn named(&self, name: &'d str, place: &'d Place) -> Self {
        self.pushed(Part {
            text: Cow::Borrowed(name),
            member: false,
            place: Some(place),
        })
    }

    /// The path of the member named `name` of this path, as the YAML writes it at `place`.
    #[must_use]
    pub fn member(&self, name: &'d str, place: &'d Place) -> Self {
        self.pushed(Part {
            text: Cow::Borrowed(name),
            member: true,
            place: Some(place),
        })
    }

    /// This path with each `{placeholder}` in its last part written as `number`: the path of one
    /// register of a template (`R{n}` → `R3`). The part keeps its place.
    #[must_use]
    pub fn filled(&self, placeholder: &str, number: u64) -> Self {
        let mut parts = self.parts.clone();
        if let Some(last) = parts.last_mut() {
            last.text = Cow::Owned(
                last.text
                    .replace(&format!("{{{placeholder}}}"), &number.to_string()),
            );
        }
        Self { parts }
    }

    /// The path of the node this path is in: this path without its member parts.
    #[must_use]
    pub fn holder(&self) -> Self {
        Self {
            parts: self
                .parts
                .iter()
                .take_while(|part| !part.member)
                .cloned()
                .collect(),
        }
    }

    /// The path of the node a node's path is below: the path without its last part.
    #[must_use]
    pub fn parent(&self) -> Self {
        Self {
            parts: self.parts[..self.parts.len().saturating_sub(1)].to_vec(),
        }
    }

    /// The last path part: the name a child was built under.
    #[must_use]
    pub fn last(&self) -> Option<&str> {
        self.parts.last().map(|part| part.text.as_ref())
    }

    /// The place of the last path part, when it is a name the YAML writes.
    #[must_use]
    pub fn place(&self) -> Option<&'d Place> {
        self.parts.last().and_then(|part| part.place)
    }

    #[must_use]
    pub fn text(&self) -> String {
        let mut text = String::new();
        let mut in_member = false;
        for (index, part) in self.parts.iter().enumerate() {
            if index > 0 {
                text.push(match (part.member, in_member) {
                    (false, _) => '/',
                    (true, false) => '#',
                    (true, true) => '.',
                });
            }
            in_member |= part.member;
            text.push_str(&part.text);
        }
        text
    }

    fn pushed(&self, part: Part<'d>) -> Self {
        let mut parts = self.parts.clone();
        parts.push(part);
        Self { parts }
    }
}
