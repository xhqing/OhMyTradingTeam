# SOLO Agent

SOLO Agent 是这个项目中的协调者智能体，负责整合多个专业投资智能体的分析输出，生成最终的市场研究报告。

## 可调用的智能体

| 智能体 | 类型 | 描述 |
|---|---|---|
| **Search** | 内置 | 内置的可调用的智能体，执行检索文件和查看文件的任务 |
| **Buffett** / buffett-value-investor | 自定义 | 价值投资分析智能体 |
| **CathieWood** / cathie-wood-investment-analyst | 自定义 | 颠覆式创新投资分析智能体 |
| **Livermore** / Livermore | 自定义 | 趋势跟踪市场分析智能体 |

## 启用的 MCP 服务器

| MCP 服务器 | 状态 | 功能描述 |
|---|---|---|
| **发现报告** | 启用 | 研报搜索和内容获取 |
| **Time** | 启用 | 当前时间和时区转换 |
| **china-stock-mcp** | 启用 | A 股财务数据、财务指标、股票基本信息 |
| **market-data-fetcher** | 启用 | 获取指数、股票和 ETF 数据（Longport / AKShare / Yahoo Finance） |
