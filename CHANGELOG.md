# Changelog

本文件记录 MarketForecastingAgents 项目的所有重要变更。格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

***

## [0.9.1](https://github.com/xhqing/MarketForecastingAgents/compare/v0.9.0...v0.9.1) - 2026-06-08

### 新增

- `CLAUDE_cn.md` 中文版项目指南，与 `CLAUDE.md` 保持同步
- `.trae/skills/report-generator/SKILL.md` 校验逻辑优化

### 变更

- 更新 AGENTS.md、CLAUDE.md、README 等项目文档以反映最新架构
- 修改 `price_checker.py` 价格校验逻辑
- 更新 CathieWood 智能体提示词
- 更新近期研报和 `reference_prices.json`

### 移除

- 删除 `report_examples/` 下过时的示例报告

***

## [0.9.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/compare/v0.8.0...v0.9.0) - 2026-05-28

### 新增

- 完整中文版文档体系（README\_cn.md、CONTRIBUTING\_cn.md、CLAUDE.md 全面中文化）
- `.trae/skills/report-generator/SKILL.md` 独立技能定义文件

### 变更

- 清理文档结构，删除冗余英文文档，项目以中文为主英文为辅
- 移动 `report_generation_rules.md` 至 `.trae/skills/report-generator/SKILL.md`
- 更新 CLAUDE.md 和所有智能体文档以反映最新架构

***

## [0.8.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/compare/v0.7.0...v0.8.0) - 2026-05-26

### 变更（重大）

- **Buffett 角色重新定位**：从"价值投资者"重新定位为"估值锚定者（Valuation Anchor）"，产出估值天花板/地板/偏离度信号，作为所有走势预测的价格边界约束
- **观点合并逻辑重构**：六情景概率由 3 个走势预测智能体（RayDalio + Livermore + CathieWood）加权合并，Buffett 的估值锚定作为独立约束层叠加
- **SOLO Agent 辅助观点**：SOLO Agent 以 0.75 权重参与概率合并

### 新增

- 偏离度信号覆盖机制（🔴/🟢 强信号可限制方向概率上限）
- 均值回归概率调整机制（≥60% 时获得 +5% 概率加成）

***

## [0.7.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/compare/v0.6.0...v0.7.0) - 2026-05-24

### 新增

- `AGENTS.md` 智能体编排层文档，定义三阶段 DAG 工作流（宏观→并行分析→合并）
- 新增 `CONTRIBUTING.md` 贡献指南
- 智能体间通信协议和共享约束规则
- 失败处理协议（智能体级失败、价格校验失败、覆盖校验失败）

### 变更

- 许可证从 AGPL-3.0 更改为 PolyForm Noncommercial 1.0.0

***

## [0.6.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/compare/v0.5.0...v0.6.0) - 2026-05-21

### 新增

- **RayDalio 宏观周期分析师智能体**：基于债务周期理论和四环境框架，为所有后续分析提供自上而下的宏观约束
- 阶段1串行阻塞机制：RayDalio 输出宏观框架后，其他智能体才能开始分析
- `agents_info/RayDalio_info.md` 完整提示词

### 变更

- 更新 CLAUDE.md 和 README 文档以反映五智能体架构

***

## [0.5.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/compare/v0.4.0...v0.5.0) - 2026-05-20

### 新增

- **`price_checker.py`** **价格校验脚本**：检查报告中价格的完整性、零值和偏差
- **`reference_prices.json`** **价格基准机制**：由 SOLO Agent 交叉验证四个智能体价格后生成，作为报告中价格的唯一数据源
- 价格交叉验证规则（全部一致/一个偏离/二对二分歧/全不一致的分级处理）

### 变更

- 更新 SOLO Agent 工作流，增加价格校验步骤

***

## [0.4.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/compare/v0.3.0...v0.4.0) - 2026-05-17

### 新增

- `agents_info/SOLO_info.md` 协调者智能体提示词
- `.trae/documents/optimization_plan.md` 优化计划文档

### 变更

- 更新所有智能体提示词，统一分析格式和输出规范

***

## [0.3.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/compare/v0.2.0...v0.3.0) - 2026-05-15

### 新增

- **`targets_validator.py`** **覆盖度校验脚本**：确保报告覆盖 `targets.json` 中所有有效标的
- 中文版 README（README\_cn.md）
- `agents_info/` 目录：Livermore、Buffett、CathieWood 三个智能体的完整提示词
- 六情景走势预判框架（震荡偏强/偏弱、震荡上行/下行、直接上行/下行）
- 置信度分级体系（🟢高置信/🟡中置信/🔴低置信）

***

## [0.2.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/compare/v0.1.0...v0.2.0) - 2026-05-07

### 新增

- 多智能体协作架构设计
- `targets.json` 标的配置系统（A股/港股/美股）
- MCP 服务器集成架构
- 完整的 README 文档

### 变更

- 项目从单一脚本重构为多智能体协作系统

***

## [0.1.0](https://github.com/YOUR_USERNAME/MarketForecastingAgents/releases/tag/v0.1.0) - 2026-05-05

### 新增

- 项目初始化
- 基础项目结构和 Git 仓库

***

