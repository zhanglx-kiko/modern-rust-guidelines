---
title: 下游 Rust 项目 AI 协同编码指引
description: 区分规范母仓 AGENTS.md 与下游业务 Rust 仓库可复用 ai/AGENTS.md 模板的职责与落地方式。
---

# 下游 Rust 项目 AI 协同编码指引（`ai/AGENTS.md`）

## 严格区分两份 `AGENTS.md` 的职责

| 文件 | 适用对象 | 是否依赖规范母仓脚本 |
| --- | --- | --- |
| 根目录 [`AGENTS.md`](https://github.com/zhanglx-kiko/modern-rust-guidelines/blob/main/AGENTS.md) | 仅维护《现代 Rust 开发手册（凌霄版）》本仓库 | 依赖本仓 `scripts/verify.py`、`scripts/generate.py` 与 `fixtures/` |
| [`ai/AGENTS.md`](https://github.com/zhanglx-kiko/modern-rust-guidelines/blob/main/ai/AGENTS.md) | 面向**下游业务 Rust 仓库与公共库仓库**的可复用模板 | **不依赖**规范母仓任何私有脚本或夹具，可独立复制使用 |

## 下游模板覆盖的核心协议

1. **前置只读探测**：改码前实测 `rustc`/`cargo`/`clippy`/`rustfmt`、Edition、MSRV、Features、目标平台与 `git status`，不凭 `stable` 别名臆测。
2. **六级冲突裁决**：内存安全（Soundness） > 业务正确性 > 公开 API/MSRV 兼容 > 【强制】 > 【推荐】 > 【参考】。
3. **12 条 AI 高频失误红线**（对应 [第 22 章](/guide/chapter-22) `RS-AGT-001`–`RS-AGT-012`）：覆盖静默默认回退、盲目 `.clone()`、无依据 `Arc<Mutex<T>>`/`Box::leak`、生产 `panic!`/裸索引、擅自 `unsafe`、放宽 lint/抬高 MSRV、擅自加依赖、并发/异步反模式、破坏 API/Serde/DB 原子性、删测削弱断言与越权提交。
4. **单源同步的规则速查表**：`ai/AGENTS.md` 末尾速查索引区块由 `python -B scripts/generate.py` 自动维护，确保与中文主手册零漂移。
