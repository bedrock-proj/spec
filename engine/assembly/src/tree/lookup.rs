use crate::tree::paths::Paths;

/// The `Paths` of the target type `Target`: the paths of the nodes or members of that type, and
/// what each finds (0089).
pub trait Lookup<Target: ?Sized> {
    type Found;

    fn paths(&self) -> &Paths<Target, Self::Found>;

    fn paths_mut(&mut self) -> &mut Paths<Target, Self::Found>;
}
