---
title: 变更日志（v0.1.0-dev）
description: 《现代 Rust 开发手册（凌霄版）》开发阶段演进记录。
---

# 变更日志（`0.1.0-dev` 开发阶段）

> 本项目当前处于 `0.1.0-dev` 开发与审核阶段，尚未发布 `1.0.0` 正式版本。完整记录以仓库根目录 [`CHANGELOG.md`](https://github.com/zhanglx-kiko/modern-rust-guidelines/blob/main/CHANGELOG.md) 为准。

## `0.1.0-dev`（进行中）

### P4-R1 + P5（首次提交前整改）

- Tokio 监督者在满载时继续响应取消。有限批次等待队列容量，显式关闭汇总所有已接受任务，区分排队取消、业务失败、任务 panic 和监督者异常。
- 规则按实际证据登记，双工具链按名称核对必需测试。新增永久编号保护、英文来源复核、统计派生和生成文件归属检查。
- 修正共享切片安全前提、Serde 代码和示例来源。Skill 索引可独立定位。站点新增生产 HTML 链接、双语搜索、语言切换及 Chromium 回归。

### 早期阶段（历史快照）

- **P1 / P1-R1 ~ P1-R4**：确立 Rust `Edition 2024`、`MSRV 1.85.0`、固定开发工具链 `1.100.1`、`Cargo Resolver 3`、`Apache License 2.0` 与中文手册单一事实源架构；建成 `retry-config` 样板、精确 Cargo JSON 诊断门禁与 Python 验证器自测体系。
- **P2-A / P2-B**：扩充所有权/借用/生命周期/克隆专题（`label-catalog`）与数值转换/溢出/移位专题（`quota-ledger`，含默认与 `--release` 双模式验证及独立覆写语义验证）。
- **P3**：一次性建成全书八篇二十二章共计 **95 条正式规则**完整中文初稿，新增 `state-gate` 并发与 RAII 样板及 12 组正反例诊断夹具。
- **P3-R1 + P4**：
  - 修复 `state-gate` 并发关闭与完成计数竞态并移除公开测试钩子，恢复 `RS-API-001` 永久语义，重构 `RS-FFI-003` 安全作用域示例，核实 `rustdoc compile_fail` 稳定版边界及全书技术表述精度；
  - 建立统一确定性单源派生引擎 `scripts/generate.py`（附录映射表、英文 95 条规则速查、下游 `ai/AGENTS.md` 索引、项目内 Agent Skill 切片、VitePress 22 独立章节），全面强化精确能力与零漂移门禁；
  - 交付隔离生态验证工作区 `ecosystem/`（`async-lifecycle` on Tokio `1.54.2` 与 `serde-contract` on Serde `1.0.230`）、可复用 `configs/` 模板及独立消费工程实测、`docs/ide-integration.md`、`docs/verification.md` 与双语 VitePress 文档站。
