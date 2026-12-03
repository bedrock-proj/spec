# Bedrock ISA specification

This repository holds the specification of the Bedrock instruction set architecture, the Bedrock ELF ABI and the Bedrock C ABI. The ISA specification consists of YAML declarations, a Sail model of the instructions, and the LaTeX prose of the reference manual. The ELF ABI consists of YAML declarations and LaTeX prose that point at the declarations of the ISA. The C ABI consists of YAML declarations and LaTeX prose that point at the declarations of the ISA and the ELF ABI. The engine in this repository loads and checks the declarations, generates the Sail model and the TableGen records of the LLVM target, and builds the reference manual, the ELF ABI document and the C ABI document.

## Layout

The table lists what each directory holds.

| Directory | Contents |
|---|---|
| `isa/` | The base instruction set: its declarations, Sail and prose |
| `isa/extensions/` | One directory for each extension, with the same kinds of files as the base |
| `engine/` | The engine core, which loads declarations and checks their keys and references without knowledge of the ISA, and the tests in `engine/tests/` |
| `isa/engine/` | The ISA engine, which loads the base and the extensions and generates the Sail model, the TableGen records and the reference manual |
| `isa/extensions/*/engine/` | The parts of the ISA engine that an extension adds |
| `elf/` | The ELF ABI: its declarations and prose |
| `elf/engine/` | The ELF ABI engine, which loads the ELF ABI on top of the ISA and builds its document |
| `c/abi/` | The C ABI: its declarations, prose and example assembly |
| `c/abi/engine/` | The C ABI engine, which loads the C ABI on top of the ELF ABI and builds its document |
| `generator/` | The document writer and the LaTeX build, without knowledge of the ISA |
| `style/` | The LaTeX style of the reference manual |

## Requirements

- Python 3.13 or later
- Sail 0.20.2 and Z3 on `PATH`, for the Sail model, the tests and the reference manual
- `latexmk` and `pdflatex`, for the reference manual
- CMake, Ninja and a C++ compiler, for the checks of the LLVM target

## Installation

Run these commands in the repository root. They make a virtual environment and install the engine, its dependencies and the tools of the checks into it. The editable install puts every source directory of the engine on the module path.

```bash
python3 -m venv .venv
```

```bash
. .venv/bin/activate
```

```bash
python3 -m pip install -e . --group test --group lint --group refactor
```

The `refactor` group holds the tools that rename and move code with its references (rope), rewrite one code pattern in many files (LibCST), and report the type errors that a change leaves (pyright).

## Checks

pytest runs the tests in parallel. A run without paths waits until no other run without paths is in progress in this repository or in its worktrees.

```bash
python3 -m pytest
```

Ruff checks the code and its format. Import Linter checks the import contracts in `pyproject.toml`.

```bash
ruff check .
```

```bash
ruff format --check .
```

```bash
lint-imports
```

## Reference manual

This command writes `build/doc/main.tex` and builds `build/doc/main.pdf` with `latexmk`. A LaTeX warning in the log of the last run fails the build.

```bash
python3 -m bedrock.document . build/doc
```

The `--chapter NAME` option keeps only the named chapter. The `--instruction NAME` option adds the Instruction Reference chapter with only the named instruction. Each option can occur more than once. With either option, one `pdflatex` run builds the PDF for a quick look, and the build does not fail on warnings. For example, this command builds the pages of `ADD`:

```bash
python3 -m bedrock.document . build/preview --instruction ADD
```

## ELF ABI document

This command writes `build/elf/main.tex` and builds `build/elf/main.pdf` with `latexmk`. A LaTeX warning in the log of the last run fails the build.

```bash
python3 -m bedrock.elf.document . build/elf
```

The `--chapter NAME` option keeps only the named chapter, and can occur more than once. With it, one `pdflatex` run builds the PDF for a quick look, and the build does not fail on warnings.

## C ABI document

This command writes `build/c-abi/main.tex` and builds `build/c-abi/main.pdf` with `latexmk`. A LaTeX warning in the log of the last run fails the build.

```bash
python3 -m bedrock.c_abi.document . build/c-abi
```

The `--chapter NAME` option works as it does for the ELF ABI document.

## Encodings of assembler source

This command lists the encodings that take each line of assembler source, shortest first. It marks each shortest encoding with `*`. Each line of output shows the instruction, the form, the bits of the variant, the EA form and payload of each EA operand, the payloads of the form, the required length and the extensions that the form needs. A line of source can start with a `LEN n,` length request.

```bash
python3 -m bedrock.statement . "ADD.Q 8, SP" "LEN 8, ADD.Q 8, SP"
```

For an operand that takes a target address, the command measures the distance from the instruction address. The instruction address is 0 unless `--address` gives it. A symbol in an expression gives a value that the assembler does not know.

The `--ties` option lists each line that more than one shortest encoding takes. The load of the specification fails on the same lines. The command reads the declarations without the load checks, so it also runs when the load fails.

```bash
python3 -m bedrock.statement . --ties
```

## LLVM TableGen

The Bedrock target of the `bedrock` branch of [bedrock-proj/llvm-project](https://github.com/bedrock-proj/llvm-project) reads its registers, features, encoding tables and instruction records from TableGen files that the engine generates. The target keeps them in `llvm/lib/Target/Bedrock/Generated/`.

This command writes the files to `build/tablegen`:

```bash
python3 -m bedrock.tablegen . build/tablegen
```

This command writes them to the target of an llvm-project checkout and removes the generated files that the specification no longer has:

```bash
python3 -m bedrock.tablegen . --llvm-project ../llvm-project
```

With `--check`, the command writes nothing. It lists each file of the checkout that differs from the specification and exits with a nonzero status if there is one:

```bash
python3 -m bedrock.tablegen . --llvm-project ../llvm-project --check
```

### Checks of the LLVM target

The checks of the target need a build of the llvm-project checkout. This command configures a build in `../llvm-project/build` with only the Bedrock target:

```bash
cmake -S ../llvm-project/llvm -B ../llvm-project/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DLLVM_ENABLE_ASSERTIONS=ON -DLLVM_TARGETS_TO_BUILD= -DLLVM_EXPERIMENTAL_TARGETS_TO_BUILD=Bedrock
```

This command builds the tools that the checks run. The build runs `llvm-tblgen` on the generated files:

```bash
ninja -C ../llvm-project/build llvm-mc llvm-config FileCheck not count
```

The lit tests of the target assemble and disassemble instructions with `llvm-mc`:

```bash
../llvm-project/build/bin/llvm-lit ../llvm-project/llvm/test/MC/Bedrock ../llvm-project/llvm/test/MC/Disassembler/Bedrock
```

The tests with the `llvm` marker compare the decoder of the Sail model with the disassembler of the build that `BEDROCK_LLVM_BUILD` names. A run without `-m llvm` leaves them out. A run with `-m llvm` fails when `BEDROCK_LLVM_BUILD` is not set.

```bash
BEDROCK_LLVM_BUILD=../llvm-project/build python3 -m pytest -m llvm
```

## License

The project is licensed under the [Apache License 2.0](LICENSE).
