# Bedrock ISA specification

This repository holds the specification of the Bedrock instruction set architecture, the Bedrock ELF ABI and the Bedrock C ABI. The ISA specification consists of YAML declarations and the LaTeX prose of the reference manual. The ELF ABI consists of YAML declarations and LaTeX prose that point at the declarations of the ISA. The C ABI consists of YAML declarations and LaTeX prose that point at the declarations of the ISA and the ELF ABI.

## Layout

The table lists what each directory holds.

| Directory | Contents |
|---|---|
| `isa/` | The base instruction set: its declarations and prose |
| `isa/extensions/` | One directory for each extension, with the same kinds of files as the base |
| `elf/` | The ELF ABI: its declarations and prose |
| `c/abi/` | The C ABI: its declarations, prose and example assembly |
| `style/` | The LaTeX style of the reference manual |
| `engine/declaration/` | The first stage of reading and the declaration types that all modules share |
| `engine/derive/` | The `#[derive(FromYaml)]` macro |

## Checks

The engine is a Cargo workspace. CI runs these three commands, and each must pass.

```bash
cargo fmt --check
```

```bash
cargo clippy --workspace --all-targets -- -D warnings
```

```bash
cargo test --workspace
```

## License

The project is licensed under the [Apache License 2.0](LICENSE).
