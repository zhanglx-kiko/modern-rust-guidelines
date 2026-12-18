---
title: Getting Started (EN)
description: Engineering baseline, verification commands, and adoption guide for Modern Rust Guidelines (Lingxiao Edition).
---

# Getting Started

Welcome to **Modern Rust Guidelines (Lingxiao Edition)** (`v0.1.0-dev`, working draft).

## 1. Engineering Baseline

- **Manual Version**: `0.1.0-dev` (Chinese manual is the Single Source of Truth)
- **Rules**: Permanent IDs (`RS-<DOMAIN>-<NNN>`) independent of chapter order
- **Rust Edition**: `2024` | **Cargo Resolver**: `3`
- **MSRV**: `1.85.0` (`rust-version = "1.85"`) | **Pinned Dev Toolchain**: `1.100.1`
- **License**: Apache License 2.0

## 2. Verify Locally (Serial Execution)

```bash
# Check SSOT-derived artifacts without modifying any files
python -B scripts/generate.py --check

# Export structured rule dictionary from the Chinese SSOT
python -B scripts/verify.py --list-rules --json

# Core Rust + Python verification (rules, generated, configs, workspace, diagnostics, self-tests, MSRV 1.85.0)
python -B scripts/verify.py

# Isolated Tokio + Serde ecosystem workspace verification (1.100.1 + MSRV 1.85.0)
python -B scripts/verify.py --ecosystem

# VitePress documentation site build + anchor & local search verification
npm --prefix site ci
python -B scripts/verify.py --site
# Requires matching Playwright Chromium
npm --prefix site run docs:browser
```

## 3. Explore Next

- Browse all rules in the [Complete English Rule Reference](/en/rule-reference).
- Read the authoritative Chinese chapters starting from [Manual Overview (ZH)](/guide/overview).
- Adopt portable templates from [Reusable Configs](/configs), [IDE Integration](/ide), [Downstream AI Guide](/ai), and [Agent Skill](/skill).
