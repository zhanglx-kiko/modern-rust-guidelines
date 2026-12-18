---
layout: home
title: Modern Rust Guidelines
hero:
  name: Modern Rust Guidelines
  text: Lingxiao Edition (v0.1.0-dev)
  tagline: Native Rust engineering rules, backed by dual-toolchain verifiable samples, reusable configs, downstream AI guides, and an Agent Skill.
  actions:
    - theme: brand
      text: Complete Rule Reference
      link: /en/rule-reference
    - theme: alt
      text: Getting Started
      link: /en/getting-started
    - theme: alt
      text: Chinese SSOT Manual
      link: /guide/overview
features:
  - title: Single Source of Truth
    details: The generator checks the English rule reference against reviewed translations and the Chinese manual. It also verifies chapter pages, routes and counts.
  - title: Dual-Toolchain Verified Samples
    details: Pure-stdlib root workspace (4 crates) + isolated ecosystem workspace (Tokio 1.54.2 & Serde 1.0.230) verified on both 1.100.1 and MSRV 1.85.0.
  - title: Standard Tooling, Zero Custom Plugins
    details: Integrates with Cargo, Clippy, rustfmt, RustRover, and VS Code rust-analyzer via reusable templates. IDE settings are checked statically only.
  - title: Honest Verification Boundaries
    details: Separates compile diagnostics, static checks, runtime tests, doctests, and human review without fabricating benchmarks or unintegrated gates.
---

<!-- GENERATED:STATS:START -->
95 rules across 8 parts and 22 chapters. 53 mandatory, 34 recommended, 8 for reference. 36 automated or hybrid, 59 manual only.
<!-- GENERATED:STATS:END -->
