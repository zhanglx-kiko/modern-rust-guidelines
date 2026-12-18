# Modern Rust Guidelines (Lingxiao Edition)

<!-- GENERATED:STATS:START -->
95 rules across 8 parts and 22 chapters. 53 mandatory, 34 recommended, 8 for reference. 36 automated or hybrid, 59 manual only.
<!-- GENERATED:STATS:END -->

> **Authoritative Single Source of Truth (SSOT)**: The Chinese manual [`现代 Rust 开发手册（凌霄版）.md`](./现代%20Rust%20开发手册（凌霄版）.md) (`v0.1.0-dev`) is the sole authoritative source for all **formal rules**, permanent IDs (`RS-<DOMAIN>-<NNN>`), constraint levels, applicable scenes, version scopes, verification methods, and coverage boundaries. The generator combines reviewed translations with Chinese metadata for the English reference. It also derives the AI index, Skill slices, Chinese chapter pages, routes and summary counts. Other site pages are maintained by hand.

**English Quick Entry** | [简体中文 README](./README.md) | [Full Rule Reference (EN)](./site/en/rule-reference.md) | [IDE Integration](./docs/ide-integration.md) | [Verification Guide](./docs/verification.md)

---

## 1. Project Positioning & Principles

**Modern Rust Guidelines (Lingxiao Edition)** is an independent open-source Rust engineering handbook, verifiable sample suite, reusable configuration kit, AI collaboration guide, and documentation site.

- **Native to Rust**: Grounded in Rust's own ownership model, type system, `Result` error semantics, memory layout, concurrency/async boundaries, Unsafe/FFI contracts, and Cargo governance — never a mechanical port of Java or C++ rules.
- **Honest Verification Boundaries**: Clearly separates compile-time diagnostics, static checks, runtime tests, doctests, benchmarks (not currently integrated), and human review. Static schema checks are never presented as runtime behavioral verification.
- **No Custom IDE or Clippy Plugins**: Integrates with standard `cargo`, `clippy`, `rustfmt`, **RustRover**, and **VS Code + `rust-analyzer`** using portable configuration templates under [`configs/`](./configs/README.md) rather than maintaining custom IDE extensions or custom compiler plugins.
- **Single Source of Truth**: One manual drives machine-readable JSON export (`python -B scripts/verify.py --list-rules --json`), the Appendix gate mapping table, English rule reference, downstream AI quick-index, Agent Skill references, and VitePress chapter pages via [`scripts/generate.py`](./scripts/generate.py).

---

## 2. Version, Toolchain & License Baseline

| Baseline Item | Value | Source of Truth |
| --- | --- | --- |
| Manual Version | `0.1.0-dev` (pre-release working draft) | [`现代 Rust 开发手册（凌霄版）.md`](./现代%20Rust%20开发手册（凌霄版）.md) |
| Formal Rules | Derived from the Chinese manual | `python -B scripts/verify.py --list-rules` |
| Rust Edition | `2024` | [`Cargo.toml`](./Cargo.toml) |
| MSRV | `1.85.0` (`rust-version = "1.85"`) | [`Cargo.toml`](./Cargo.toml), [`docs/version-policy.md`](./docs/version-policy.md) |
| Pinned Dev Toolchain | `1.100.1` (`rustfmt`, `clippy`, `rustdoc`) | [`rust-toolchain.toml`](./rust-toolchain.toml) |
| Cargo Resolver | `3` (MSRV-aware) | [`Cargo.toml`](./Cargo.toml) |
| Base Verifier | Python `3.11+` (stdlib only, no Node required) | [`scripts/verify.py`](./scripts/verify.py) |
| Docs Site | VitePress (isolated under `site/`, Node `20+`) | [`site/package.json`](./site/package.json) |
| Open-Source License | [Apache License 2.0](./LICENSE) | [`LICENSE`](./LICENSE) |

> **Important**: `Edition 2024` does not imply post-`1.85.0` standard library APIs or syntax (such as `let chains` from `1.88.0`, `*_sub_signed` from `1.90.0`, `floor_char_boundary` from `1.91.0`, or `str::trim_prefix` from `1.100.0`) are available on `MSRV 1.85.0`. See [`docs/version-policy.md`](./docs/version-policy.md).

---

## 3. Repository Structure

```text
modern-rust-guidelines/
├── 现代 Rust 开发手册（凌霄版）.md   # Authoritative Chinese SSOT (rules + generated Appendix)
├── README.md / README_EN.md         # Chinese & English repository entrypoints
├── AGENTS.md                        # Maintainer rules for THIS specification repository
├── ai/AGENTS.md                     # Reusable AI guide template for downstream Rust repos
├── configs/                         # Portable Cargo, rustfmt, Clippy, and VS Code templates
├── docs/                            # Version policy, architecture, IDE guide, verification guide, i18n
├── examples/                        # Root virtual Workspace: 4 pure-stdlib zero-dep samples
│   ├── retry-config/                # Error semantics, CLI exit codes (0/2/64), RetryConfigError
│   ├── label-catalog/               # Ownership, lifetimes, Clone, UTF-8, Cow, BTreeMap, iterators
│   ├── quota-ledger/                # Numeric conversion, overflow, shifts, NaN/total_cmp (debug+release)
│   └── state-gate/                  # Single-Mutex concurrency, Barrier tests, RAII Drop, poisoning
├── ecosystem/                       # Isolated ecosystem Workspace (MSRV 1.85.0 compatible)
│   ├── async-lifecycle/             # Tokio 1.54.2: bounded queues, AbortHandle, virtual-clock timeout
│   └── serde-contract/              # Serde 1.0.230: deny_unknown_fields, try_from, 3-state PatchField<T>
├── fixtures/                        # 12 isolated positive/negative compile, Clippy & semantic fixtures
├── skills/modern-rust-guidelines/   # Project-local Agent Skill + SSOT-derived references/
├── scripts/                         # Pure-stdlib generator, verifier, config checker & self-tests
└── site/                            # Bilingual VitePress documentation site with custom search tokenizer
```

---

## 4. Verification & Generation Commands

Run from the repository root (serially when sharing Cargo targets):

```bash
# 1. Check derived artifacts without writing files
python -B scripts/generate.py --check

# 2. Export machine-readable rules dictionary from the Chinese SSOT
python -B scripts/verify.py --list-rules
python -B scripts/verify.py --list-rules --json

# 3. Run full core verification (rules, generated sync, configs, workspace, diagnostics, self-tests, MSRV 1.85.0)
python -B scripts/verify.py

# 4. Run isolated ecosystem verification (Tokio & Serde samples on 1.100.1 + MSRV 1.85.0)
python -B scripts/verify.py --ecosystem

# 5. Build and verify the VitePress online docs site (HTML anchors + local MiniSearch index)
npm --prefix site ci
python -B scripts/verify.py --site
# Run against the same production build with matching Playwright Chromium installed
npm --prefix site run docs:browser
```

Detailed phase matrices, diagnostic guarantees, and unverified boundaries are documented in [`docs/verification.md`](./docs/verification.md).

---

## 5. Adopting in Downstream Rust Projects

1. **Engineering configs**: Copy and adapt templates from [`configs/`](./configs/README.md) (`workspace-lints.toml`, `member-inherit.toml`, `rustfmt.toml`, `vscode/settings.json`).
2. **IDE setup**: Follow [`docs/ide-integration.md`](./docs/ide-integration.md) for **RustRover** and **VS Code + `rust-analyzer`**.
3. **AI coding assistants**: Copy [`ai/AGENTS.md`](./ai/AGENTS.md) into your business repository and customize your project's actual toolchain, Edition, MSRV, and verification commands.
4. **Agent Skill**: Install [`skills/modern-rust-guidelines/`](./skills/README.md) into your workspace or user skill directory when using skill-capable coding agents.

---

## 6. License

Licensed under the [Apache License, Version 2.0](./LICENSE).
