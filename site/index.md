---
layout: home
title: 现代 Rust 开发手册（凌霄版）
hero:
  name: 现代 Rust 开发手册
  text: 凌霄版 · Modern Rust Guidelines
  tagline: 面向现代 Rust 工程实践的正式条款，配套双工具链可验证样板、可复用工程配置、下游 AI 指引与 Agent Skill（v0.1.0-dev 开发初稿）
  actions:
    - theme: brand
      text: 阅读全书手册
      link: /guide/overview
    - theme: alt
      text: 快速开始与验证
      link: /getting-started
    - theme: alt
      text: 规则门禁映射
      link: /guide/appendix
    - theme: alt
      text: English Reference
      link: /en/
features:
  - title: 立足 Rust 原生语义
    details: 覆盖命名格式、数值溢出与移位、所有权借用生命周期、字符串/UTF-8、类型/Trait、错误处理、RAII、并发锁与原子序、异步取消安全、Unsafe/FFI、宏、API/Cargo、Web/Serde/DB、可观测性、性能、测试与 AI 协同编码。
  - title: 唯一事实源（SSOT）零漂移派生
    details: 根中文手册为唯一权威事实源，由 scripts/generate.py 确定性派生附录映射表、英文规则速查、下游 AI 规则索引、Agent Skill 参考切片与文档站各章。
  - title: 真实双工具链与精确诊断验证
    details: 四个纯标准库样板与隔离生态样板分别在 1.100.1 和 1.85.0 上运行测试。隔离夹具由固定开发链 1.100.1 验证编译诊断、Clippy 拒绝与语义反例。
  - title: 标准工具生态优先（不造轮子插件）
    details: 不开发自研 IDE 插件、VS Code 扩展或 Clippy 编译器插件，提供可复用 Cargo / rustfmt / Clippy / VS Code 模板与 RustRover 接入文档，隔离工程实测 Cargo、Clippy 与 rustfmt。编辑器设置只做静态检查。
---

## 当前工程基线（`v0.1.0-dev`）

<!-- GENERATED:STATS:START -->
8 篇 · 22 章 · 95 条正式规则。【强制】53 条、【推荐】34 条、【参考】8 条。自动化或混合验证 36 条，纯人工评审 59 条。
<!-- GENERATED:STATS:END -->

| 项目 | 固定基线 |
| --- | --- |
| 手册版本 | `0.1.0-dev`（开发阶段完整初稿，尚未发布 `1.0.0`） |
| Rust Edition / Resolver | `Edition 2024` / `Cargo Resolver 3` |
| 固定开发链 / MSRV | `1.100.1` / `1.85.0`（`rust-version = "1.85"`） |
| 开源许可 | Apache License 2.0 |
| 校验与派生工具 | Python `3.11+` 标准库（基础校验零 Node 依赖） |
