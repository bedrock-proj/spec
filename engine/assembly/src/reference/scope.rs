use crate::module::Module;
use crate::tree::assembled::Assembled;

/// The modules whose nodes and members a module's files see (0043): the base sees only itself,
/// the extension nodes among its own; an extension sees the base, itself and the closure of its
/// `depends`.
pub struct Scope {
    seen: Vec<Module>,
}

impl Scope {
    /// The scope of `module`. An extension's module is its place in the module order, among
    /// [`Assembled::extensions`], and what it depends on is the modules pass 1 found its
    /// `depends` to name. A `depends` path no extension has adds nothing; pass 2 fails at it.
    #[must_use]
    pub fn of(module: Module, assembled: &Assembled<'_>) -> Self {
        let mut seen = vec![Module::Base];
        let mut next = vec![module];
        while let Some(module) = next.pop() {
            if seen.contains(&module) {
                continue;
            }
            seen.push(module);
            let Module::Extension(number) = module else {
                continue;
            };
            next.extend(assembled.module_dependencies()[number].iter().copied());
        }
        Self { seen }
    }

    /// Whether the nodes and members of `module` are seen.
    #[must_use]
    pub fn sees(&self, module: Module) -> bool {
        self.seen.contains(&module)
    }
}
