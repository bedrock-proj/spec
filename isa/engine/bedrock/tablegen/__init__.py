"""TableGen records that the llvm-project Bedrock target includes, generated from the declarations (U-268).

The target's hand-written BedrockClasses.td gives the classes; this package writes their instances.
"""

# The instructions whose records this stage writes; the change that widens the generator removes it (design D9).
REPRESENTATIVE = frozenset({"ADD", "Jcc", "REPcc", "LDP", "FADD", "VCLZ"})
