//! Each node resolves the names it holds, and the tree exists only once every reference is
//! filled (0090).

use std::fs;
use std::path::Path;

use bedrock_assembly::failure::Failure;
use bedrock_assembly::failure::kind::Kind;
use bedrock_assembly::module::Module;
use bedrock_assembly::node::node::Node;
use bedrock_assembly::tree::lookup::Lookup;
use bedrock_assembly::tree::tree::Tree;
use bedrock_declaration::Context;
use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::augment::element::Element;
use bedrock_declaration::collection::{Directory, OrderedList};
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::layout::layout_field::LayoutField;
use bedrock_declaration::reference::Reference;
use bedrock_declaration::set::Set;
use bedrock_declaration::set::range::Range;
use bedrock_declaration::table::entry::Entry;
use bedrock_declaration::value::integer::Integer;
use bedrock_declaration::value::text::format::part::Part;
use bedrock_isa::declaration::instruction::Instruction;
use bedrock_isa::declaration::instruction::form::field::Field;
use bedrock_isa::declaration::instruction::operand::Operand;
use bedrock_isa::declaration::instruction::operand::width::Width;
use bedrock_isa::declaration::module::Module as ModuleDeclaration;
use bedrock_isa::declaration::record::layout_slot::Kind as SlotKind;
use bedrock_isa::declaration::record::{Record as RecordDeclaration, Slot, SlotLiteral};

mod fixture;

fn base(root: &Path) -> ModuleDeclaration {
    Context::read_root(&root.join("isa")).expect("the base reads")
}

/// The instruction named `name` of a list of instructions.
fn instruction<'i, Payload: Declared, Keys: Declared>(
    instructions: &'i Directory<Instruction<Payload, Keys>>,
    name: &str,
) -> &'i Instruction<Payload, Keys> {
    let Some(Element::Item(instruction)) = instructions
        .items()
        .iter()
        .find(|(written, _, _)| written == name)
        .map(|(_, _, element)| element)
    else {
        panic!("{name}");
    };
    instruction
}

/// The failures of `Tree::of` on the specification below `root`.
fn failures(root: &Path) -> Failures<Failure> {
    let mut base = base(root);
    let mut modules = fixture::Modules::read(root);
    let Err(failures) = Tree::of(&mut base, modules.additions(&[])) else {
        panic!("the tree fails");
    };
    failures
}

/// Asserts that `failures` is one failure of `kind` at the first `text` in `file` below `root`.
fn assert_only_at(failures: &Failures<Failure>, kind: &Kind, root: &Path, file: &str, text: &str) {
    assert_eq!(failures.failures().len(), 1, "{failures:#?}");
    let failure = &failures.failures()[0];
    assert_eq!(failure.kind(), kind);
    let source = fs::read_to_string(root.join(file)).expect("the file reads");
    let place = failure.place().as_ref().expect("a place");
    assert_eq!(Path::new(place.source().name()), root.join(file));
    assert_eq!(
        place.span().offset(),
        source.find(text).expect("the text written")
    );
}

/// Writes `text` to `file` below `root`, a new file, with the directories it is in.
fn written(root: &Path, file: &str, text: &str) {
    let path = root.join(file);
    fs::create_dir_all(path.parent().unwrap()).unwrap();
    fs::write(path, text).unwrap();
}

#[test]
fn the_specification_assembles() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    if let Err(failures) = Tree::of(&mut base, modules.additions(&[])) {
        panic!("{failures:#?}");
    }
}

#[test]
fn an_operand_name_is_the_instruction_s() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<Operand>("isa/instructions/MOVcc#dst")
        .expect("MOVcc's operand dst");
    drop(tree);
    // MOVcc's first form: `e: {operand: dst, kind: ea, …}`.
    let movcc = instruction(base.instructions(), "MOVcc");
    let Some(Element::Item(form)) = movcc.forms().items().first() else {
        panic!("the first form of MOVcc");
    };
    let Some(Element::Item(Field::Ea(field))) = form
        .fields()
        .as_ref()
        .and_then(|fields| fields.items().iter().find(|(name, _)| name.text() == "e"))
        .map(|(_, element)| element)
    else {
        panic!("the field e, an EA field");
    };
    let Operand::Reference(dst) = field.operand() else {
        panic!("an operand's name");
    };
    assert_eq!(dst.target(), Some(expected));
}

#[test]
fn a_flag_letter_is_in_the_flags_register() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected_1 = tree
        .assembled()
        .find::<LayoutField>("isa/registers/STATE/FLAGS#Z")
        .expect("FLAGS' field Z");
    let expected_2 = tree
        .assembled()
        .find::<LayoutField>("isa/registers/STATE/FFLAGS#NV")
        .expect("FFLAGS' field NV");
    drop(tree);
    // CMP's `flags: {write: {Z: computed, …}}`: the role node names FLAGS `flags`.
    let cmp = instruction(base.instructions(), "CMP");
    let Some((LayoutField::Reference(z), _)) = cmp
        .flags()
        .as_ref()
        .and_then(|flags| flags.write().as_ref())
        .and_then(|write| write.entries().first())
    else {
        panic!("CMP's first written flag, a letter");
    };
    assert_eq!(z.target(), Some(expected_1));
    // FADD's `fflags: {write: {NV: accrued, …}}`: the role node names FFLAGS `fflags`.
    let fadd = instruction(modules.fp().instructions(), "FADD");
    let Some((LayoutField::Reference(nv), _)) = fadd
        .keys()
        .fflags()
        .as_ref()
        .and_then(|fflags| fflags.write().as_ref())
        .and_then(|write| write.entries().first())
    else {
        panic!("FADD's first written floating-point flag, a letter");
    };
    assert_eq!(nv.target(), Some(expected_2));
}

#[test]
fn an_unknown_flag_letter_fails() {
    let root = fixture::specification();
    let file = "isa/instructions/CMP/instruction.yaml";
    fixture::replaced(root.path(), file, "Z: computed", "Q: computed");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Unresolved,
        root.path(),
        file,
        "Q: computed",
    );
}

#[test]
fn a_presence_slot_names_an_expanded_slot() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<Slot>("isa/state_records/FP_USER#F0")
        .expect("the slot F0 the registers slot gives");
    drop(tree);
    // FP_USER's PRESENCE field F: `slots: {start: F0, end: F15}`, slots its first slot gives,
    // `registers: {collection: !ref isa/registers/FLOAT, range: {start: F0, end: F15}}`.
    let Some(Element::Item(RecordDeclaration::Literal(fp_user))) = modules
        .fp()
        .state_records()
        .items()
        .iter()
        .find(|(name, _, _)| name == "FP_USER")
        .map(|(_, _, element)| element)
    else {
        panic!("the state record FP_USER");
    };
    let Some(presence) = fp_user.slots().items().iter().find_map(|slot| match slot {
        Element::Item(Slot::Literal(SlotLiteral::Layout(slot))) => Some(slot),
        _ => None,
    }) else {
        panic!("FP_USER's layout slot PRESENCE");
    };
    let Some(Element::Item(LayoutField::Literal(f))) = presence
        .layout()
        .fields()
        .items()
        .iter()
        .find(|(name, _)| name.text() == "F")
        .map(|(_, element)| element)
    else {
        panic!("PRESENCE's field F");
    };
    let Some(SlotKind::Presence(presence)) = f.kind() else {
        panic!("a presence field");
    };
    let Set::Range(range) = presence.slots() else {
        panic!("a range of slots");
    };
    assert_eq!(range.start().target(), Some(expected));
}

#[test]
fn a_presence_slot_naming_no_slot_fails() {
    let root = fixture::specification();
    let file = "isa/extensions/FP/state_records/FP_USER/record.yaml";
    fixture::replaced(
        root.path(),
        file,
        "slots:\n            start: F0",
        "slots:\n            start: F99",
    );
    let failures = failures(root.path());
    assert_only_at(&failures, &Kind::Unresolved, root.path(), file, "F99");
}

#[test]
fn a_presence_slot_names_only_an_expanded_slot() {
    let root = fixture::specification();
    // PRESENCE is FP_USER's layout slot, a named slot, not one a slot of registers gives (0014).
    let file = "isa/extensions/FP/state_records/FP_USER/record.yaml";
    fixture::replaced(root.path(), file, "slots: FFLAGS", "slots: PRESENCE");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Unresolved,
        root.path(),
        file,
        "PRESENCE\n          initial",
    );
}

#[test]
fn an_alias_value_is_in_its_operand_s_table() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../..");
    let mut base = base(&root);
    let mut modules = fixture::Modules::read(&root);
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<dyn Entry>("isa/condition_code#T")
        .expect("the condition code T");
    drop(tree);
    // REPcc's `aliases: [{name: REP, operand: cc, value: T}]`, whose operand's field is
    // `c: {operand: cc, kind: table, table: !ref isa/condition_code#cc}`.
    let repcc = instruction(base.instructions(), "REPcc");
    let Some(Element::Item(alias)) = repcc
        .aliases()
        .as_ref()
        .and_then(|aliases| aliases.items().values().next())
    else {
        panic!("REPcc's alias REP");
    };
    assert_eq!(alias.value().target(), Some(expected));
}

#[test]
fn alias_operand_must_be_a_table_field() {
    let root = fixture::specification();
    // REPcc's `counter` is a register field.
    let file = "isa/instructions/REPcc/instruction.yaml";
    fixture::replaced(
        root.path(),
        file,
        "operand: cc\n    value: T",
        "operand: counter\n    value: T",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::AliasNotTable,
        root.path(),
        file,
        "name: REP",
    );
}

#[test]
fn expanded_slot_names_are_unique() {
    let root = fixture::specification();
    // USER's first slot of registers gives R0 to R15.
    let file = "isa/state_records/USER/record.yaml";
    fixture::replaced(
        root.path(),
        file,
        "slots:\n  - registers:",
        "slots:\n  - name: R0\n    description: \"A slot named as a register.\"\n  - registers:",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Repeated("isa/state_records/USER#R0".to_owned()),
        root.path(),
        file,
        "registers:",
    );
}

/// CFI's addition to the frame, with a slot of its register `LANDING_PENDING` and a presence field
/// whose `slots` is `named`.
fn frame_addition(root: &Path, named: &str) {
    fixture::replaced(
        root,
        "isa/extensions/CFI/event/record.yaml",
        "slots:\n",
        &format!(
            "slots:\n  - registers: !ref isa/registers/HIDDEN/LANDING_PENDING\n  - name: CFI_PRESENCE\n    layout:\n      pattern: \"_______________________________________________________________P\"\n      fields:\n        - name: P\n          letter: P\n          kind: presence\n          slots: {named}\n          initial: 0\n          description: \"LANDING_PENDING is saved.\"\n"
        ),
    );
}

#[test]
fn a_record_addition_s_presence_slot_names_its_expanded_slot() {
    let root = fixture::specification();
    frame_addition(root.path(), "LANDING_PENDING");
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<Slot>("isa/event/frame#LANDING_PENDING")
        .expect("the slot CFI's slot of registers gives");
    drop(tree);
    let Some(presence) = modules
        .cfi()
        .frame()
        .slots()
        .iter()
        .flat_map(OrderedList::items)
        .find_map(|slot| match slot {
            Element::Item(Slot::Literal(SlotLiteral::Layout(slot)))
                if slot.name().text() == "CFI_PRESENCE" =>
            {
                Some(slot)
            }
            _ => None,
        })
    else {
        panic!("the layout slot CFI_PRESENCE CFI adds");
    };
    let Some(Element::Item(LayoutField::Literal(p))) =
        presence.layout().fields().items().values().next()
    else {
        panic!("CFI_PRESENCE's field P");
    };
    let Some(SlotKind::Presence(presence)) = p.kind() else {
        panic!("a presence field");
    };
    let Set::Item(slot) = presence.slots() else {
        panic!("one slot");
    };
    // The expanded slot is CFI's, which the base does not see: the name is seen from CFI.
    assert_eq!(slot.target(), Some(expected));
}

#[test]
fn a_presence_field_added_to_a_layout_slot_names_an_expanded_slot() {
    let root = fixture::specification();
    // CFI adds to the frame a slot of LANDING_PENDING, and to the base's layout slot
    // FRAME_CONTROL a presence field whose `slots` names it. A layout slot a later module writes
    // is read as a whole slot, `name` and `layout` being its required keys, which joins the
    // base's at its path (0092).
    let file = "isa/extensions/CFI/event/record.yaml";
    fixture::replaced(
        root.path(),
        file,
        "slots:\n",
        "slots:\n  - registers: !ref isa/registers/HIDDEN/LANDING_PENDING\n",
    );
    fixture::replaced(
        root.path(),
        file,
        "\"__________________________________________________L_____________\"",
        "\"_________________________________________________PL_____________\"",
    );
    fixture::replaced(
        root.path(),
        file,
        "      fields:\n",
        "      fields:\n        - name: LANDING_PENDING_SAVED\n          letter: P\n          kind: presence\n          slots: LANDING_PENDING\n          initial: 0\n          description: \"LANDING_PENDING is saved.\"\n",
    );
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<Slot>("isa/event/frame#LANDING_PENDING")
        .expect("the slot CFI's slot of registers gives");
    drop(tree);
    let Some(control) = modules
        .cfi()
        .frame()
        .slots()
        .iter()
        .flat_map(OrderedList::items)
        .find_map(|slot| match slot {
            Element::Item(Slot::Literal(SlotLiteral::Layout(slot)))
                if slot.name().text() == "FRAME_CONTROL" =>
            {
                Some(slot)
            }
            _ => None,
        })
    else {
        panic!("CFI's FRAME_CONTROL");
    };
    let Some(Element::Item(LayoutField::Literal(saved))) =
        control.layout().fields().items().values().next()
    else {
        panic!("the field LANDING_PENDING_SAVED CFI adds");
    };
    let Some(SlotKind::Presence(presence)) = saved.kind() else {
        panic!("a presence field");
    };
    let Set::Item(slot) = presence.slots() else {
        panic!("one slot");
    };
    assert_eq!(slot.target(), Some(expected));
}

#[test]
fn a_record_addition_s_presence_slot_naming_nothing_fails() {
    let root = fixture::specification();
    frame_addition(root.path(), "NOTHING");
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Unresolved,
        root.path(),
        "isa/extensions/CFI/event/record.yaml",
        "NOTHING",
    );
}

/// CFI's addition to the base's state record USER: a slot of its register LKL.
fn user_addition(root: &Path) {
    fixture::replaced(
        root,
        "isa/extensions/CFI/state_records/state_record.yaml",
        "- CFI_SUPERVISOR",
        "- CFI_SUPERVISOR\n- USER",
    );
    written(
        root,
        "isa/extensions/CFI/state_records/USER/record.yaml",
        "slots:\n  - registers: !ref isa/registers/LINK_KEY/LKL\n",
    );
}

#[test]
fn an_addition_s_slot_of_registers_expands_in_its_module() {
    let root = fixture::specification();
    user_addition(root.path());
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let id = tree
        .assembled()
        .find::<Slot>("isa/state_records/USER#LKL")
        .expect("the slot CFI's slot of registers gives");
    let cfi = tree
        .assembled()
        .extensions()
        .iter()
        .position(|extension| extension.path().text() == "isa/extensions/CFI")
        .expect("CFI");
    assert_eq!(
        Lookup::<Slot>::paths(tree.assembled().target_paths())
            .found(id)
            .module(),
        Module::Extension(cfi)
    );
}

#[test]
fn a_base_record_cannot_name_an_extension_s_expanded_slot() {
    let root = fixture::specification();
    user_addition(root.path());
    let file = "isa/state_records/USER/record.yaml";
    fixture::replaced(
        root.path(),
        file,
        "slots:\n",
        "slots:\n  - name: CFI_PRESENCE\n    layout:\n      pattern: \"_______________________________________________________________P\"\n      fields:\n        - name: P\n          letter: P\n          kind: presence\n          slots: LKL\n          initial: 0\n          description: \"LKL is saved.\"\n",
    );
    let failures = failures(root.path());
    assert_only_at(&failures, &Kind::OutOfScope, root.path(), file, "LKL\n");
}

#[test]
fn an_instruction_addition_s_names_are_the_instruction_s() {
    let root = fixture::specification();
    // WAIT adds to ADD an operand whose width is ADD's `size`, and an alias whose operand is
    // ADD's `size`, a table field of `isa/size#SIZE_LQ`.
    fixture::replaced(
        root.path(),
        "isa/extensions/WAIT/instructions/instruction.yaml",
        "- WAKE",
        "- WAKE\n- ADD",
    );
    written(
        root.path(),
        "isa/extensions/WAIT/instructions/ADD/instruction.yaml",
        "operands:\n  extra:\n    description: 'An operand WAIT adds.'\n    role: value\n    width: size\naliases:\n  - name: ADDQ\n    operand: size\n    value: Q\n",
    );
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected_1 = tree
        .assembled()
        .find::<dyn Width>("isa/instructions/ADD#size")
        .expect("ADD's operand size");
    let expected_2 = tree
        .assembled()
        .find::<dyn Entry>("isa/size#Q")
        .expect("the size Q");
    drop(tree);
    let Some(Element::Addition(add)) = modules
        .wait()
        .instructions()
        .items()
        .iter()
        .find(|(name, _, _)| name == "ADD")
        .map(|(_, _, element)| element)
    else {
        panic!("WAIT's addition to ADD");
    };
    let Some(Element::Item(Operand::Literal(extra))) = add
        .operands()
        .as_ref()
        .and_then(|operands| operands.items().first())
        .map(|(_, element)| element)
    else {
        panic!("the operand extra");
    };
    assert_eq!(
        extra.width().as_ref().and_then(Reference::target),
        Some(expected_1)
    );
    let Some(Element::Item(alias)) = add
        .aliases()
        .as_ref()
        .and_then(|aliases| aliases.items().values().next())
    else {
        panic!("the alias ADDQ");
    };
    assert_eq!(alias.value().target(), Some(expected_2));
}

#[test]
fn a_template_added_to_a_base_group_names_its_array() {
    let root = fixture::specification();
    fixture::replaced(
        root.path(),
        "isa/extensions/CFI/registers/HIDDEN/register.yaml",
        "- LANDING_PENDING",
        "- LANDING_PENDING\n- T{n}",
    );
    written(
        root.path(),
        "isa/extensions/CFI/registers/HIDDEN/T{n}/register.yaml",
        "array:\n  n:\n    start: 0\n    end: 1\ndescription: \"A template CFI adds.\"\n",
    );
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<Range<Integer>>("isa/registers/HIDDEN/T0#n")
        .expect("T0's range n");
    drop(tree);
    let Some(Element::Addition(hidden)) = modules
        .cfi()
        .registers()
        .items()
        .iter()
        .find(|(name, _, _)| name == "HIDDEN")
        .map(|(_, _, element)| element)
    else {
        panic!("CFI's addition to HIDDEN");
    };
    let Some(Part::Placeholder(Range::Reference(n))) = hidden
        .registers()
        .as_ref()
        .and_then(|registers| registers.items().iter().find(|(name, _, _)| name == "T{n}"))
        .and_then(|(_, name, _)| name.parts().get(1))
    else {
        panic!("the placeholder of T{{n}}");
    };
    assert_eq!(n.target(), Some(expected));
}

#[test]
fn an_expanded_slot_never_joins_another_module_s() {
    let root = fixture::specification();
    // CFI's slot of R0 in USER, whose base slot of registers gives R0 too.
    fixture::replaced(
        root.path(),
        "isa/extensions/CFI/state_records/state_record.yaml",
        "- CFI_SUPERVISOR",
        "- CFI_SUPERVISOR\n- USER",
    );
    let file = "isa/extensions/CFI/state_records/USER/record.yaml";
    written(
        root.path(),
        file,
        "slots:\n  - registers: !ref isa/registers/GENERAL/R0\n",
    );
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::Repeated("isa/state_records/USER#R0".to_owned()),
        root.path(),
        file,
        "registers:",
    );
}

/// Lists `REPcc` in the instructions of the extension `module`, and writes its addition there.
fn repcc_addition(root: &Path, module: &str, text: &str) {
    let list = format!("isa/extensions/{module}/instructions/instruction.yaml");
    let listed = fs::read_to_string(root.join(&list)).expect("the list reads");
    fs::write(root.join(&list), format!("{listed}- REPcc\n")).expect("the list writes");
    written(
        root,
        &format!("isa/extensions/{module}/instructions/REPcc/instruction.yaml"),
        text,
    );
}

/// A form whose field `c` makes `REPcc`'s `counter`, a register field in the base, a table field
/// of the condition codes.
const COUNTER_TABLE_FORM: &str = "forms:\n  - opcode_space: !ref isa/opcode_space#MEDIUM\n    encoding: \"1110111111cccc0000\"\n    fields:\n      c:\n        operand: counter\n        kind: table\n        table: !ref isa/condition_code#cc\n    syntax: \"REPX {counter}\"\n";

/// An alias of `REPcc` whose operand is `counter`.
const COUNTER_ALIAS: &str = "aliases:\n  - name: REPCOUNT\n    operand: counter\n    value: T\n";

#[test]
fn an_alias_finds_no_table_in_a_module_it_does_not_see() {
    let root = fixture::specification();
    // WAIT and CFI depend on nothing, so neither sees the other.
    repcc_addition(root.path(), "WAIT", COUNTER_TABLE_FORM);
    repcc_addition(root.path(), "CFI", COUNTER_ALIAS);
    let failures = failures(root.path());
    assert_only_at(
        &failures,
        &Kind::AliasNotTable,
        root.path(),
        "isa/extensions/CFI/instructions/REPcc/instruction.yaml",
        "name: REPCOUNT",
    );
}

#[test]
fn an_alias_finds_its_table_in_a_module_it_sees() {
    let root = fixture::specification();
    // FPTRANSA depends on FP.
    repcc_addition(root.path(), "FP", COUNTER_TABLE_FORM);
    repcc_addition(root.path(), "FPTRANSA", COUNTER_ALIAS);
    let mut base = base(root.path());
    let mut modules = fixture::Modules::read(root.path());
    let tree = match Tree::of(&mut base, modules.additions(&[])) {
        Ok(tree) => tree,
        Err(failures) => panic!("{failures:#?}"),
    };
    let expected = tree
        .assembled()
        .find::<dyn Entry>("isa/condition_code#T")
        .expect("the condition T");
    drop(tree);
    let Some(Element::Addition(repcc)) = modules
        .fptransa()
        .instructions()
        .items()
        .iter()
        .find(|(name, _, _)| name == "REPcc")
        .map(|(_, _, element)| element)
    else {
        panic!("FPTRANSA's addition to REPcc");
    };
    let Some(Element::Item(alias)) = repcc
        .aliases()
        .as_ref()
        .and_then(|aliases| aliases.items().values().next())
    else {
        panic!("the alias REPCOUNT");
    };
    assert_eq!(alias.value().target(), Some(expected));
}
