# Bedrock ISA specification

This repository holds the specification of the Bedrock instruction set architecture. The specification consists of YAML declarations, a Sail model of the instructions, and the LaTeX prose of the reference manual. The engine in this repository loads and checks the declarations, generates the Sail model, and builds the reference manual.

## Layout

The table lists what each directory holds.

| Directory | Contents |
|---|---|
| `isa/` | The base instruction set: its declarations, Sail and prose |
| `isa/extensions/` | One directory for each extension, with the same kinds of files as the base |
| `engine/` | The engine core, which loads declarations and checks their keys and references without knowledge of the ISA, and the tests in `engine/tests/` |
| `isa/engine/` | The ISA engine, which loads the base and the extensions and generates the Sail model and the reference manual |
| `isa/extensions/*/engine/` | The parts of the ISA engine that an extension adds |
| `generator/` | The document writer and the LaTeX build, without knowledge of the ISA |
| `style/` | The LaTeX style of the reference manual |

## Requirements

- Python 3.13 or later, with the packages that `pyproject.toml` lists in `dependencies` and in the `test` dependency group
- Sail 0.20.2 and Z3 on `PATH`, for the Sail model, the tests and the reference manual
- `latexmk` and `pdflatex`, for the reference manual
- Ruff and Import Linter, for the code checks

## Module path

The Python packages of the engine are in several directories. Run this command in the repository root to put all of them on the module path. pytest finds them without it.

```bash
export PYTHONPATH="$(printf '%s:' engine isa/engine generator isa/extensions/*/engine)"
```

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

## License

The project is licensed under the [Apache License 2.0](LICENSE).
