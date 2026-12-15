# Bedrock ISA specification

This repository holds the specification of the Bedrock instruction set architecture, the Bedrock ELF ABI and the Bedrock C ABI. The ISA specification consists of YAML declarations and the LaTeX prose of the reference manual. The ELF ABI consists of YAML declarations and LaTeX prose that point at the declarations of the ISA. The C ABI consists of YAML declarations and LaTeX prose that point at the declarations of the ISA and the ELF ABI.

## Layout

The table lists what each directory holds.

| Directory | Contents |
|---|---|
| `isa/` | The base instruction set: its declarations and prose |
| `isa/extensions/` | One directory for each extension, with the same types of files as the base |
| `elf/` | The ELF ABI: its declarations and prose |
| `c/abi/` | The C ABI: its declarations, prose and example assembly |
| `style/` | The LaTeX style of the reference manual |

## Checks

CI compiles each test of the LaTeX style twice with `pdflatex`. A test fails on an error, or on a warning in the
log of the last run.

```bash
style/tests/run.sh
```

## License

The project is licensed under the [Apache License 2.0](LICENSE).
