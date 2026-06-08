# CLAUDE.md

本文件为 TRAE CN 在此项目中工作时提供指引。

## 项目概述

MarketForecastingAgents 是一个基于多智能体协作的 AI 驱动市场研报自动生成系统，覆盖 A 股、港股和美股。它在 TRAE CN IDE 的 SOLO 模式下运行，协调四个专业投资智能体，生成概率加权的市场走势预判。

## 项目结构

```
MarketForecastingAgents/
├── .trae/
│   ├── mcp.json              # MCP 服务器配置（已 git 忽略，包含密钥）
│   ├── mcp.json.example       # MCP 服务器配置模板
│   └── rules/
│       ├── toolcallingrules.md          # 工具调用规则
│   └── skills/
│       └── report-generator/
│           └── SKILL.md              # 研报生成强制规则
├── agents_info/
│   ├── Livermore_info.md      # 利弗莫尔智能体提示词
│   ├── Buffet_info.md         # 巴菲特智能体提示词
│   ├── CathieWood_info.md     # 凯瑟琳·伍德智能体提示词
│   ├── RayDalio_info.md       # 瑞·达利欧智能体提示词
│   └── SOLO_info.md           # SOLO 协调者提示词
├── reports/               # 生成的研报
├── targets.json               # 标的配置（指数、股票、ETF）
├── structure_checker.py       # 研报结构完整性校验脚本
├── targets_validator.py       # 研报覆盖度校验脚本
├── price_checker.py           # 研报价格校验脚本
├── reference_prices.json      # 价格基准（由 SOLO Agent 生成）
├── .gitignore
├── VERSION                     # 版本号
├── README.md                  # 项目说明文档
├── README_cn.md               # 项目说明文档（中文）
├── CHANGELOG.md               # 变更日志
├── CONTRIBUTING.md            # 贡献指南
├── CONTRIBUTING_cn.md         # 贡献指南（中文）
├── CLAUDE.md                  # 项目指南
```

## 技术栈

- **运行时**：Python 3.10+（用于 `targets_validator.py`）
- **IDE**：TRAE CN SOLO 模式
- **MCP 服务器**：通过 `uvx`（Python）和 `npx`（Node.js）安装
- **数据源**：Longport API、AKShare、TuShare、同花顺、东方财富、Yahoo Finance

## 智能体架构

| 智能体         | 角色      | 投资哲学             | 主要 MCP 服务器                                             |
| ----------- | ------- | ---------------- | ------------------------------------------------------ |
| @Livermore  | 市场分析师   | 趋势跟踪、关键点交易、量价确认  | 发现报告, akshare-one-mcp, financemcp-dcths, mcp-aktools   |
| @Buffett    | 价值投资者   | 基本面分析、安全边际       | 发现报告, china-stock-mcp, market-data-fetcher             |
| @CathieWood | 创新投资者   | 颠覆性技术、收敛效应       | 发现报告, akshare-one-mcp, financekit, market-data-fetcher |
| @RayDalio   | 宏观周期分析师 | 债务周期、四环境框架、流动性优先 | 发现报告, akshare-one-mcp, market-data-fetcher             |
| @SOLO Agent | 协调者     | 合并输出、保存报告、运行校验   | 文件系统 + 命令执行                                            |

## 工作流程

### 阶段1：宏观框架（串行，阻塞）

1. **学习历史研报**——所有智能体学习 `reports/` 中的过往分析模式
2. **宏观框架先行（RayDalio）**——RayDalio 诊断经济机器状态，确定短期债务周期位置，评估四环境概率，输出每个标的的最新价格。为后续所有分析提供宏观顶层约束。

### 阶段2：并行分析（并发，非阻塞）

1. **Livermore / Buffett / CathieWood 并行分析**——三个智能体接收 RayDalio 宏观框架作为约束，各自独立采集数据并输出：
   - 每个标的的分析和六情景表（走势预测智能体）或估值锚定（Buffett）
   - 每个标的的最新价格

**关键要求**：每个智能体必须为每个标的返回最新价格。缺失任何标的的价格数据即为失败。

### 阶段3：协调合并（串行，阻塞）

1. **构建价格基准**——SOLO Agent 交叉验证四个智能体的价格，保存至 `reference_prices.json`（格式：`{"000001.SH": 4152.000, "00700.HK": 460.000, ...}`）。若某标的价格四个智能体均未返回，SOLO Agent 必须通过 WebSearch 搜索补充后方可继续。
2. **合并观点与置信度**——SOLO Agent 按权重合并三个走势预测智能体的概率表，应用 Buffett 的估值约束，聚合置信度。
3. **组装报告**——SOLO Agent 将所有输出合并为 Markdown 报告，保存至 `reports/`
4. **三道校验门禁**——依次运行：
   - `structure_checker.py`——结构完整性校验
   - `price_checker.py`——价格校验（若退出码为 1，修正价格问题并循环回步骤 4）
   - `targets_validator.py`——覆盖度校验（若退出码为 1，循环回步骤 3）
   - 校验失败最多重试2次，之后需人工介入

## 走势预判情景

每个标的均基于以下六种概率加权情景进行评估：

1. 震荡偏强（区间震荡偏向上）
2. 震荡偏弱（区间震荡偏向下）
3. 震荡上行（震荡中逐步走高）
4. 震荡下行（震荡中逐步走低）
5. 直接上行（单边上涨）
6. 直接下行（单边下跌）

## 标的配置（targets.json）

所有分析标的通过 `targets.json` 统一管理。结构如下：

```json
{
  "a_shares": {
    "index_major": [{"name": "...", "code": "000001.SH"}],
    "sse_stocks": [{"name": "...", "code": "688981.SH"}],
    "sse_etf": [{"name": "...", "code": "513310.SH"}],
    "szse_stocks": [{"name": "...", "code": "000063.SZ"}],
    "szse_etf": [{"name": "", "code": ""}]
  },
  "hk_shares": {
    "index_major": [{"name": "...", "code": "800000.HK"}],
    "hkex_stocks": [{"name": "...", "code": "00700.HK"}],
    "hkex_etf": [{"name": "...", "code": "02800.HK"}]
  },
  "us_shares": {
    "index_major": [{"name": "...", "code": ".NDX"}],
    "stocks": [{"name": "...", "code": "NVDA"}],
    "adr": [{"name": "...", "code": "BABA"}],
    "etf": [{"name": "...", "code": "QQQ"}]
  }
}
```

`name` 和 `code` 为空的条目为占位符，请根据需要填写或删除。

## 校验脚本

三道校验门禁按以下顺序依次运行，前一道通过后才运行下一道：

1. **结构完整性校验**（`structure_checker.py`）→ 2. **价格校验**（`price_checker.py`）→ 3. **覆盖度校验**（`targets_validator.py`）

### 结构完整性校验（第一道门禁）

```bash
python3 structure_checker.py <report.md>
```

- 退出码 `0`：报告结构完整
- 退出码 `1`：报告结构不完整

脚本检查：

1. **必需章节**——报告是否包含风险前置声明、宏观环境、A股/港股/美股预判、综合研判与策略建议
2. **标的元素**——每个标的是否包含当前价格、五智能体观点、六情景表、置信度行
3. **收尾内容**——报告是否有策略建议和免责声明

此脚本应在 `price_checker.py` 和 `targets_validator.py` 之前运行，作为三道校验门禁中的第一道。

### 覆盖度校验

```bash
python3 targets_validator.py <report.md> [--targets <targets.json>]
```

- 退出码 `0`：全部覆盖，无遗漏
- 退出码 `1`：存在遗漏或多余标的

脚本从 `targets.json` 中提取所有有效标的（`name` 和 `code` 均非空），并在报告 Markdown 中搜索每个标的的名称或代码。

### 价格校验

```bash
python3 price_checker.py <report.md> [--targets <targets.json>] [--ref <reference_prices.json>] [--deviation <百分比>]
```

- 退出码 `0`：所有标的价格已包含且合理
- 退出码 `1`：存在缺失、为零或异常的价格

脚本检查：

1. **缺失价格**——标的存在于报告中但未找到"当前价格"字段
2. **零价格**——价格为 0 或负数
3. **异常检测**——价格低于对应市场的最低合理阈值（如 A 股 < 1 元，港股大市值 < 历史水平的 30%）
4. **偏差检测**——价格与 `reference_prices.json` 的偏差超过阈值（默认 50%）

`reference_prices.json` 文件由 SOLO Agent 在流程步骤 3 中生成，包含了所有标的的最新价格。这是防止价格捏造的关键机制——报告中的所有价格必须可追溯至实时数据，价格保留三位小数（如 `4113.000`）。

## 代码规范

- **所有文件名必须使用英文**——任何文件名中不得出现中文（如用 `SKILL.md`，不用 `研报生成强制规则.md`）。唯一例外是 `reports/` 目录下的研报输出文件，它们属于面向用户的中文文档。
- `targets_validator.py` 使用 Python 3.10+ 类型注解（如 `list[dict]` 而非 `List[Dict]`）
- 脚本使用 `encoding="utf-8"` 读取文件以处理中文字符
- 股票代码变体会被检查（如 `00700.HK` 也会匹配 `00700`；`688981.SH` 也会匹配 `688981`）
- 报告以 Markdown 文件保存至 `reports/`，命名模式如 `全市场走势预判_YYYYMMDD_HHMMSS_半年.md`
- 报告语言主要为中文，股票代码和技术术语保留英文

## MCP 服务器配置

MCP 服务器配置在 `.trae/mcp.json` 中（已 git 忽略）。使用 `.trae/mcp.json.example` 作为模板。需要填写的凭证：

- **Longport**：`LONGPORT_APP_KEY`、`LONGPORT_APP_SECRET`、`LONGPORT_ACCESS_TOKEN`
- **TARGETS\_JSON\_PATH**：`targets.json` 的绝对路径

## 重要规则

- 永远不要提交 `.trae/mcp.json`——它包含 API 密钥和 Token
- 永远不要捏造市场数据——所有价格数据必须基于真实的最新数据
- **每个标的的当前价格必须来源于** **`reference_prices.json`**——禁止凭记忆估算或自行填充
- **每个子智能体必须返回每个标的的最新价格**——缺失价格数据即为失败
- 每条走势判断必须有清晰的推理和证据
- 每项交易建议必须包含止损位
- 市场方向不明确时，建议观望而非强行判断方向
- 分析必须考虑宏观环境——禁止脱离宏观孤立讨论个股
- A 股和港股分析必须考虑北向/南向资金流向
- 美股分析必须考虑美联储政策和美元走势
- 所有风险警示必须具体——禁止使用"市场有风险"之类的泛化免责声明（**例外**：报告末尾的免责声明段落允许使用行业惯例的标准化措辞，如"不构成投资建议""投资需谨慎""仅供研究参考"等，`structure_checker.py` 会校验此类措辞的存在）

## 报告格式

**⚠️ 必须遵循** **`.trae/skills/report-generator/SKILL.md`** **中定义的全部规则，尤其是置信度必修规则。**

生成的报告遵循以下结构：

1. **风险前置声明**
2. **宏观环境与市场基线**——基于 RayDalio 的经济机器诊断
3. **A 股走势预判**——每个标的包含五智能体观点和六情景表
4. **港股走势预判**——相同格式
5. **美股走势预判**——相同格式
6. 每个标的包含：当前价格（来源于 reference\_prices.json）、五智能体分析（Livermore/Buffett/CathieWood/RayDalio/SOLO）、概率加权六情景表及各情景价格区间
7. **每个标的必须有置信度行**，格式为：`**偏强方向合计XX% vs 偏弱方向合计YY%** | {🟢/🟡/🔴}{高/中/低}置信`，附带一句话置信度理由（以 `>` 为前缀）
8. **综合研判与策略建议**——跨市场方向共识、仓位建议、关键风险事件日历
9. **免责声明**——行业惯例的标准化措辞（如"不构成投资建议""投资需谨慎""仅供研究参考"等，`structure_checker.py` 会校验此类措辞的存在）
10. 置信度分级：🟢高置信（智能体一致度 >85%）、🟡中置信（中等一致度）、🔴低置信（分歧 >25% 或宏观不确定性高）

## 关键文件说明

- `targets.json`——所有分析标的的中央配置
- `structure_checker.py`——确保报告结构完整性（必需章节、标的元素、收尾内容）
- `targets_validator.py`——确保报告完整性（所有标的已覆盖）
- `price_checker.py`——确保报告价格准确性（所有价格存在且合理）
- `reference_prices.json`——所有标的的最新价格，由 SOLO Agent 生成，作为唯一数据源，价格保留三位小数
- `.trae/skills/report-generator/SKILL.md`——研报生成强制规则，定义所有必修要素和校验门禁
- `agents_info/Livermore_info.md`——利弗莫尔智能体完整提示词（趋势跟踪分析）
- `agents_info/Buffet_info.md`——巴菲特智能体完整提示词（价值投资分析）
- `agents_info/CathieWood_info.md`——凯瑟琳·伍德智能体完整提示词（创新投资分析）
- `agents_info/RayDalio_info.md`——瑞·达利欧智能体完整提示词（宏观周期分析）
- `reports/`——包含示例报告，展示预期输出格式

