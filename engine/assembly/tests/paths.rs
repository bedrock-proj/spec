use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::module::Module;
use bedrock_assembly::node::declarations::Declarations;
use bedrock_assembly::node::keeps::Keeps;
use bedrock_assembly::node::member::Member;
use bedrock_assembly::node::node::Node;
use bedrock_assembly::tree::node_path::NodePath;
use bedrock_assembly::tree::paths::Paths;
use bedrock_assembly::tree::placed::Placed;
use bedrock_declaration::building::segments::Segments;

struct Size<'d> {
    declarations: Declarations<'d, str>,
    path: NodePath,
}

impl<'d> Keeps<'d> for Size<'d> {
    type Declaration = str;

    fn declarations(&self) -> &Declarations<'d, str> {
        &self.declarations
    }

    fn declarations_mut(&mut self) -> &mut Declarations<'d, str> {
        &mut self.declarations
    }
}

impl<'d> Node<'d> for Size<'d> {
    fn path(&self) -> &NodePath {
        &self.path
    }
}

fn size_path() -> NodePath {
    NodePath::of(&Segments::root("isa").joined("size"))
}

#[test]
fn a_path_is_inserted_once() {
    let mut paths: Paths<str, u8> = Paths::default();
    let first = paths.insert("isa/size".to_owned(), 7).unwrap();
    assert_eq!(paths.find("isa/size"), Some(first));
    assert_eq!(paths.found(first), &7);
    assert_eq!(
        paths.insert("isa/size".to_owned(), 8),
        Err(Kind::Repeated("isa/size".to_owned()))
    );
}

#[test]
fn a_member_is_placed_after_a_hash_and_a_node_after_a_slash() {
    let path = size_path();
    assert_eq!(
        <Member<'_, str> as Placed>::placed(&path, "B"),
        "isa/size#B"
    );
    assert_eq!(<Size as Placed>::placed(&path, "B"), "isa/size/B");
    let size = Size {
        declarations: Declarations::of("size", Module::Base),
        path,
    };
    assert_eq!(size.module(), Module::Base);
}
