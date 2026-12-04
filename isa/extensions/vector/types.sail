// The VECTOR types that clauses of base scattered unions use. They come before the base declares those unions.

newtype vector_index = Vector_index : bits(5)
newtype predicate_index = Predicate_index : bits(4)

// A vector register holds MAX_VLEN bits, and MAX_VLEN is at most 2048.
type vector_bits = bits(2048)
