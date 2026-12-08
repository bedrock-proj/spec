# 0077. An enum's variants say what chooses them

Status: Accepted
Date: 2026-12-07
Source: Conversation of 2026-12-07 (Rust declaration types, the ISA crates under `#[declaration]`)

## Context

The ISA crates' places are chosen in five ways:
- by a word alone (`repeat: rep`);
- by a word or else a value: a group's `width: implementation` or an integer, a reset value, `repcc_observes: computed` or an operand;
- by a word an extension adds to the base's words (`fp::Kind { Base(isa::Kind), FloatImmediate }`, 0047), also under a tag key (FP's form payload `kind: float_constant`);
- by a marking key (0038): a form's `fixed` items (`size`, `register`, `value`, `next_instruction`), a record's slots (`registers`, `layout`, else a described slot), flags `read` (`condition`, else a set of fields), FPTRANSA's properties;
- not at all, since the place holds a reference whose target is one of several types: a field's table entry (a size, condition code or memory order, or an extension's float condition), a field's `table` (a field of any table), an operand's `width` (an operand's name or a size).

Other places in the data:
- `reset: 7`, `reset: implementation` and `reset: !ref isa/control_registers/BOOTPC` give the cold and the warm reset at once.
- An EA field's `excluded` names forms of its `profile` (0061).
- An event's error code is a reference under the key `error_code`, or the event's own `error_code.yaml` (two events, 0042).
- CFI adds a field to the layout slot `FRAME_CONTROL` with an addition of a slot (0071).
- Two CPUID ranges have no end (`allowed: {start: 1}`).
- A type holds itself: an extension's `depends` names extensions.

## Decision

- A variant says what chooses it: `#[yaml(word = …)]`, `#[yaml(key = …)]`, or, in a word enum, `#[yaml(reference)]` for a variant that holds a `Reference` to a declaration of another type. One variant holding a record may say nothing; it takes what no other variant takes. That is 0038's default branch, and 0047's `Base`.
- How each kind of enum is read:
  - **Word enum:** a `!ref` goes to the variant marked `reference`. A scalar without a tag that is one of its words takes that word. Anything else goes to the variant that says nothing; with no such variant, it fails.
  - **Tag enum (`#[yaml(tag = …)]`):** its own word of the tag key takes that variant, whose record reads the other keys. Another word goes to the variant that says nothing, and that variant's enum reads the tag itself.
  - **Union chosen by a marking key:**
    - One marking key the mapping writes chooses its variant.
    - Several fail.
    - None goes to the variant that says nothing, or fails.
    - Its addition is the addition of the variant the same keys choose, so an addition of a slot adds to a layout slot's layout.
- A place that takes any of several types holds `Reference<dyn Trait>`, a reference whose target is a trait those types implement. Each crate implements the trait for its own types, a generic type once for every parameter (`impl<Keys: Declared> Entry for Size<Keys>`), so no type lists what the place may hold and an extension adds a type without a parameter or a wrapping enum:
  - an entry of any table: `table::entry::Entry`, implemented by `Size`, `ConditionCode`, `MemoryOrder` and FP's `FloatCondition`;
  - a field of any table: `table::any_field::AnyField`, implemented by `table::field::Field<Item>` for every `Item`;
  - what gives an operand's width: `operand::width::Width`, implemented by `Operand` and `Size`;
  - a size of any module's size table: `size::any_size::AnySize`, implemented by `Size<Keys>`, for a form's fixed size (FP's forms fix FP's sizes; 2026-12-08, step 3 task 9: "dyn AnySize 트레잇");
  - an instruction of any module: `instruction::any_instruction::AnyInstruction`, implemented by `Instruction<Payload, Keys>` for every parameter (an ELF relocation's places, the C ABI's lowerings, 0078, CFI's landing `instructions`);
  - an EA profile of any module: `ea::profile::any_profile::AnyProfile`, implemented by `Profile<Kind>` for every kind (an EA field's `profile`);
  - an EA form of any module: `ea::profile::form::any_form::AnyForm`, implemented by `Form<Kind>` for every `Kind` (an ELF relocation's places, 0078, an EA field's `excluded`).
- `Reference<dyn Trait>` reads a `!ref` scalar as a path and an untagged scalar as a name; anything else fails (`ReferenceOnly`). Pass 2 checks that the target implements the trait.
- `#[declaration]` refuses, as a compile error, an enum none of whose variants says what chooses it: no YAML could choose its variant.
- A table's field is `Field<Item>`, a field of the table of `Item`s. A type parameter that no field names is kept by a field of no size the macro adds, out of the getters and the walk.
- Attributes for the other places in the data:
  - **`#[yaml(shorthand)]` on a record:** a node that is not a mapping is read into every field. A `!ref` there is a field's value, not a reference to the record.
  - **`#[yaml(key = …, base = <field>)]`:** the names under the key are looked up in what that field refers to (0061).
  - **`#[yaml(key = …, base = "<path>")]`:** the names under the key are looked up in the declaration at that path (0016, 0061).
  - **`#[yaml(key = …)]` with `#[child(part = …)]`:** the value is the key or the child file. If both are written, it fails.
- Other changes:
  - **Reset value:** `ColdResetValue` and `WarmResetValue` hold `Register(Reference<Register>)`, marked `reference`: `reset: !ref isa/control_registers/BOOTPC` is the value the register holds. An integer place takes no reference (0076).
  - **Range:** its `end` is optional. A range without an end runs to the end of its item type (0075).
  - **A type that holds itself:** it holds itself through a `Box` at that place: `Option<Set<Box<Extension>>>`, an ELF property's `Option<Box<Property>>` (0078). A box adds its addition boxed, so the addition of such a type has a finite size too.
  - **Bounds:** a generated impl is bounded only on the predicates that name a type parameter. A predicate on concrete types is checked where the code uses it; as a bound, it would make a type that holds itself ask for itself without end.
  - **Table entries:** `Entry` has no items, so `dyn Entry` is a type.
  - **Module root:** a module root, a record of child files only, is read from its directory (`Context::read_root`, 0045).

Decided by the user: the default branch (0038); an optional child file (0042); extension word enums wrapping the base's (0047); a reference is a value (0076); a place that takes any of several types holds a reference to a trait they implement, not an enum that lists them ("특정 위치에 들어올 수 있는 모든 타입을 나열한 리스트가 있는 게 말이 됨? 이딴 거 만들려고 러스트로 다시 짜자 했을까 내가?", "다시 짜"); a reset value's `Register` variant ("가 1"). The builder's calls: the variant attributes and the reading of each kind of enum; the five traits and their names; the compile error for an enum no YAML chooses; the field of no size for an unnamed parameter; `shorthand`, `base` and the key-or-child source; the addition of a key union; `#[yaml(reference)]`; an optional range end; `Box` at a place that holds its type; bounds only on predicates that name a parameter; `Entry` without items; `read_root`; the failure kinds `Branches`, `NoBranch`, `ReferenceOnly` and `KeyAndFile`.

## Options considered

A place that takes any of several types:

| Criterion | `Reference<dyn Trait>` | An enum that lists the types, places taking only references |
|---|---|---|
| A list of the types | None; each type implements the trait | One enum per place, and one more in each extension that adds a type |
| Type parameters | None | `Entry` on eight types, set by each extension |
| A type an extension adds | One `impl` | An enum that wraps the base's |

A reset value written `!ref isa/control_registers/BOOTPC`:

| Criterion | A `Register(Reference<Register>)` variant | An integer place takes a reference | The reset value types take a reference whose target is a register |
|---|---|---|---|
| The type says what is held | Yes | No: every integer place (`bytes`, `align`…) takes a `!ref` | No: `Reference<ColdResetValue>` finds a register |
| Changes | This decision | None | None |

A type that holds itself:

| Criterion | `Box` at that place | `Box` around every literal |
|---|---|---|
| Types that change | One place; the compiler names any new one | Every declaration type |
| Allocations | That place | Every value read |
| Matching a literal | Unchanged | Two steps, since box patterns are not stable |

## Consequences

- The six ISA crates build under `#[declaration]`. Reading the real data of the base and the five extensions reads 738 files, each once, without a failure. The three WAIT files are left to the assembly crate (0044).
- The test that reads the real files stays in `bedrock_c_abi` (0044).

What a form's fixed size holds (the user chose A on 2026-12-08):

| Criterion | A. `Reference<dyn AnySize>` | B. `Reference<dyn Width>` | C. `Fixed` generic over the size's keys |
|---|---|---|---|
| Types | One trait | None | A type parameter on `Form`, `Fixed` and `SizeFixed` |
| What it accepts | A size of any module | A size or an operand | A size of the form's module, or a value |
| The place | A reference only, as all 43 in the data are | A reference only | A value or a reference |

