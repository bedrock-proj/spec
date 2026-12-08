pub mod part;

use derive_getters::Getters;
use saphyr::{MarkedYamlOwned, ScalarStyle, YamlDataOwned};
use saphyr_parser::Span;

use crate::augment::augmentable::Augmentable;
use crate::augment::declared::Declared;
use crate::augment::nothing::Nothing;
use crate::augment::repeats::Repeats;
use crate::building::children::Children;
use crate::building::segments::Segments;
use crate::failure::Failure;
use crate::failure::failures::Failures;
use crate::failure::kind::Kind;
use crate::failure::place::Place;
use crate::reading::context::Context;
use crate::reading::from_yaml::FromYaml;
use crate::reading::located::Located;
use crate::reference::references::References;
use crate::value::text::format::part::Part;

/// Text with `{name}` placeholders (0064). Each placeholder's item is read from the name inside
/// its braces and keeps the place of that name, without the braces (0091).
#[derive(Debug, Getters)]
pub struct Format<Item: Declared> {
    parts: Vec<Part<Item>>,
    /// The scalar it was read from (0091).
    place: Place,
}

impl<Item: Declared + FromYaml> FromYaml for Format<Item> {
    fn read_yaml(yaml: &MarkedYamlOwned, context: &mut Context) -> Result<Self, Failures> {
        let (text, _) = context.untagged_scalar(yaml)?;
        let spans = context.character_spans(yaml)?;
        let characters: Vec<(usize, char)> = text.char_indices().collect();
        let byte = |index: usize| characters.get(index).map_or(text.len(), |(byte, _)| *byte);
        let mut failures = Failures::default();
        let mut parts = Vec::new();
        let mut index = 0;
        while index < characters.len() {
            let open = (index..characters.len())
                .find(|&at| characters[at].1 == '{')
                .unwrap_or(characters.len());
            if open > index {
                parts.push(Part::Text(text[byte(index)..byte(open)].to_owned()));
            }
            if open == characters.len() {
                break;
            }
            let Some(close) = (open..characters.len()).find(|&at| characters[at].1 == '}') else {
                return Err(Failure::at(yaml, context, Kind::Placeholder).into());
            };
            // The name's characters, or where the closing brace is for an empty name. Where the
            // text is not written character for character, each is the scalar's span (0091).
            let inside = &spans[open + 1..close];
            let name = MarkedYamlOwned {
                span: Span::new(
                    inside.first().unwrap_or(&spans[close]).start,
                    inside.last().map_or(spans[close].start, |last| last.end),
                ),
                data: YamlDataOwned::Representation(
                    text[byte(open + 1)..byte(close)].to_owned(),
                    ScalarStyle::Plain,
                    None,
                ),
            };
            if let Some(item) = failures.keep(Item::read_yaml(&name, context)) {
                parts.push(Part::Placeholder(item));
            }
            index = close + 1;
        }
        failures.into_result().map(|()| Self {
            parts,
            place: context.place(yaml),
        })
    }
}

impl<Item: Declared> Located for Format<Item> {
    fn place(&self) -> &Place {
        &self.place
    }
}

impl<Item: Declared> Augmentable for Format<Item> {
    type Addition = Nothing;
    type AdditionField = Option<Self::Addition>;
}

impl<'d, Builder, Item> Children<'d, Builder> for Format<Item>
where
    Item: Declared,
    Part<Item>: Children<'d, Builder>,
{
    fn build_children(&'d self, builder: &mut Builder, at: &Segments<'d>) {
        self.parts.build_children(builder, at);
    }
}

impl<Resolver, Item> References<Resolver> for Format<Item>
where
    Item: Declared,
    Part<Item>: References<Resolver>,
{
    fn resolve_references(&self, resolver: &mut Resolver) {
        self.parts.resolve_references(resolver);
    }
}

/// A value: written twice when both write it.
impl<Item: Declared> Repeats for Format<Item> {
    fn find_repeated<'a>(&'a self, _earlier: &Self, found: &mut Vec<&'a Place>) {
        crate::augment::repeats::find_value(self, found);
    }
}
