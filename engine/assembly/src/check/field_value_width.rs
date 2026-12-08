//! The check that each code an encoding gives a field fits in the field's `bits` (0079, 0084).

pub mod any_table_codes;
pub mod table_codes;

use bedrock_declaration::augment::declared::Declared;
use bedrock_declaration::failure::failures::Failures;
use bedrock_declaration::map::Map;
use bedrock_declaration::table::any_table::AnyTable;
use bedrock_declaration::table::field::Field as TableField;
use bedrock_declaration::value::field_value::FieldValue;
use bedrock_isa::declaration::register::Register as RegisterDeclaration;

use crate::check::check_fits;
use crate::failure::Failure;
use crate::node::keeps::Keeps;
use crate::node::member::Member;
use crate::tree::assembled::Assembled;
use crate::tree::lookup::Lookup;
use crate::tree::target_paths::TargetPaths;

impl<'d> Assembled<'d> {
    /// Fails each code that does not fit in the `bits` of the field it is given to: a table
    /// entry's `encoding`, of a declaration or an addition, whose keys are fields of its table,
    /// and a register's `encoding` and `encoding_base`, whose keys are fields of its group or of
    /// the control registers (0079). A template's declaration is checked once, by the first
    /// register it gives (0046).
    ///
    /// # Errors
    /// [`Kind::Width`](crate::failure::kind::Kind::Width) at each code that does not fit.
    ///
    /// # Panics
    /// When a field's `bits` is more than `u32::MAX`.
    pub(crate) fn check_field_value_width(&self) -> Result<(), Failures<Failure>> {
        let mut failures = Failures::default();
        for table in Lookup::<dyn AnyTable>::paths(self.target_paths()).all() {
            for &(declaration, _) in table.declarations().kept() {
                declaration.check_codes(self, &mut failures);
            }
            for &(addition, _) in table.additions() {
                addition.check_codes(self, &mut failures);
            }
        }
        for register in Lookup::<RegisterDeclaration>::paths(self.target_paths()).all() {
            if !register.first() {
                continue;
            }
            for &(declaration, _) in register.declarations().kept() {
                if let RegisterDeclaration::Literal(literal) = declaration {
                    for encoding in [literal.encoding(), literal.encoding_base()]
                        .into_iter()
                        .flatten()
                    {
                        self.check_encoding(encoding, &mut failures);
                    }
                }
            }
        }
        failures.into_result()
    }

    /// Fails each code `encoding` gives a field, named by a key its node filled, that does not
    /// fit in the field's `bits`.
    ///
    /// # Panics
    /// When a field's `bits` is more than `u32::MAX`.
    pub(crate) fn check_encoding<Item: Declared>(
        &self,
        encoding: &Map<TableField<Item>, FieldValue>,
        failures: &mut Failures<Failure>,
    ) where
        TargetPaths<'d>: Lookup<TableField<Item>, Found = Member<'d, TableField<Item>>>,
    {
        let fields = Lookup::<TableField<Item>>::paths(self.target_paths());
        for (key, code) in encoding.entries() {
            if let TableField::Reference(key) = key
                && let Some(id) = key.target()
                && let TableField::Literal(field) = fields.found(id).declaration()
            {
                let bits =
                    u32::try_from(*field.bits().value()).expect("a field has fewer than 2^32 bits");
                check_fits(code, bits, failures);
            }
        }
    }
}
