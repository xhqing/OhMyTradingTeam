# MarketForecastingAgents

基于多智能体协作的 AI 市场研究报告自动生成系统，覆盖 A 股、港股、美股三大市场。

***

## 功能特性

- **多智能体协作**：整合四位专业投资智能体——Livermore（趋势跟踪）、Buffett（估值锚定）、Cathie Wood（颠覆式创新）、Ray Dalio（宏观周期），各自拥有独特的分析哲学，提供多视角市场评估。
- **全市场覆盖**：支持 A 股（上交所/深交所）、港股（港交所）、美股（纽交所/纳斯达克），包括指数、个股和 ETF。
- **实时数据集成**：连接多个 MCP（模型上下文协议）服务器，获取实时行情、财务报表、技术指标、板块资金流向和研报数据。
- **自动化校验**：内置 `structure_checker.py` 确保报告结构完整、`targets_validator.py` 确保完整覆盖所有配置标的、`price_checker.py` 确保所有标的价格准确且合理。
- **灵活的标的配置**：所有分析标的通过 `targets.json` 统一管理，可随时增删改。

***

## 系统架构

### 智能体团队

| 智能体             | 角色    | 分析哲学                | MCP / 能力                                   |
| --------------- | ----- | ------------------- | ------------------------------------------ |
| **@Livermore**  | 市场分析师 | 趋势跟踪、关键点交易、量价验证     | 自有 MCP 服务器 + 网络搜索 + 金融市场分析能力               |
| **@Buffett**    | 估值锚定者 | 内在价值、安全边际、估值天花板/地板     | China Stock MCP + Market Data Fetcher + 研报 |
| **@CathieWood** | 创新投资者 | 颠覆式技术、跨行业融合、5年视野    | FinanceKit + Market Data Fetcher + 研报      |
| **@RayDalio**   | 宏观周期分析师 | 债务周期、四环境框架、流动性优先    | AKShare + Market Data Fetcher + 研报         |
| **@SOLO Agent** | 协调者   | 合并所有智能体输出、保存报告、运行校验 | 文件系统 + 命令执行                                |

### MCP 服务器

| MCP 服务器                 | 功能                                                  | 关联智能体                          |
| ----------------------- | --------------------------------------------------- | ------------------------------ |
| **market-data-fetcher** | 获取指数、股票和 ETF 数据（Longport / AKShare / Yahoo Finance） | Buffett, CathieWood, RayDalio |
| **financekit**          | 股票报价、公司信息、技术分析、风险指标、期权链                             | CathieWood                     |
| **china-stock-mcp**     | A 股财务数据、资产负债表、利润表、现金流量表、股东信息                        | Buffett                        |
| **mcp-aktools**         | 基于 AKShare 的工具：股票指标、板块资金流向、交易建议                     | Livermore                      |
| **financemcp-dcths**    | 同花顺和东方财富板块指数、成分股和日行情数据                              | Livermore                      |
| **akshare-one-mcp**     | 历史数据、实时数据、财务指标（基于 HTTP）                             | Livermore, CathieWood, RayDalio |
| **Time**                | 当前时间和时区转换                                           | 所有智能体                          |
| **FaXianBaoGao（发现报告）**  | 研报搜索和内容获取                                           | 所有智能体                          |

### 工作流程

```
┌──────────────────────────────────────────────────────────────────┐
│                        用户指令                                   │
│  （在 TRAE CN SOLO 模式下发送给 SOLO Agent）                      │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 1：学习历史研报                                              │
│  所有智能体学习 reports/ 中的历史分析模式                       │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 2：宏观框架先行（RayDalio）                                  │
│  RayDalio 诊断经济机器状态，确定短期债务周期位置，                     │
│  评估四环境概率，为后续所有分析提供宏观顶层约束                        │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 3：收集实时数据                                              │
│  每个智能体使用 MCP 工具和 WebSearch 收集最新数据                    │
│  ⚠️ 每个智能体必须返回每个标的的最新价格                             │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 4：构建参考价格                                              │
│  SOLO Agent 收集四个智能体的价格，交叉验证后                        │
│  保存至 reference_prices.json                                    │
│  缺失价格必须通过 WebSearch 补充                                   │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 5：多智能体讨论                                              │
│  5 个智能体共同讨论，为每个标的生成概率加权的                         │
│  情景预测（价格必须来源于 reference_prices.json）                   │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 6：合并并保存报告                                            │
│  SOLO Agent 将所有输出合并为 Markdown 报告                         │
│  保存到 reports/                                              │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 7：校验结构完整性（第一道门禁）                                │
│  SOLO Agent 运行 structure_checker.py                            │
│  若退出码 = 1 → 报告结构不完整，需补充                              │
│  若退出码 = 0 → 继续                                              │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 8：校验价格（第二道门禁）                                     │
│  SOLO Agent 运行 price_checker.py                                │
│  若退出码 = 1 → 返回步骤 4 修正价格                                │
│  若退出码 = 0 → 继续                                              │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  步骤 9：校验覆盖率（第三道门禁）                                   │
│  SOLO Agent 运行 targets_validator.py                            │
│  若退出码 = 1 → 返回步骤 1 重新执行                               │
│  若退出码 = 0 → 完成 ✓                                            │
└──────────────────────────────────────────────────────────────────┘
```

***

## 项目结构

```
MarketForecastingAgents
├── .trae/
│   ├── mcp.json.example       # MCP 服务器配置模板
│   └── rules/
│       ├── toolcallingrules.md          # 工具调用规则
│   └── skills/
│       └── report-generator/
│           └── SKILL.md              # 研报生成强制规则
├── agents_info/
│   ├── Livermore_info.md      # Livermore 智能体提示词和指令
│   ├── Buffet_info.md         # Buffett 智能体提示词和指令
│   ├── CathieWood_info.md     # Cathie Wood 智能体提示词和指令
│   ├── RayDalio_info.md       # Ray Dalio 智能体提示词和指令
│   └── SOLO_info.md           # SOLO 协调者提示词和指令
├── reports/               # 生成的研报
│   ├── 全市场走势预判_20260523_200641_半年.md  # 最新全市场走势预判报告
│   └── ...
├── targets.json               # 标的配置（指数、个股、ETF）
├── structure_checker.py       # 研报结构完整性校验脚本
├── targets_validator.py       # 研报覆盖率校验脚本
├── price_checker.py           # 研报价格校验脚本
├── reference_prices.json      # 价格校验参考价格（由 SOLO Agent 生成）
├── .gitignore
├── VERSION                     # 版本号
├── README.md                  # 项目说明文档
├── README_cn.md               # 项目说明文档（中文）
├── CHANGELOG.md               # 变更日志
├── CONTRIBUTING.md            # 贡献指南
├── CONTRIBUTING_cn.md         # 贡献指南（中文）
├── CLAUDE.md                  # 项目指南
```

***

## 标的配置（targets.json）

所有分析标的通过项目根目录下的 `targets.json` 统一管理，覆盖 A 股、港股、美股三大市场，支持指数、个股和 ETF 的灵活配置。用户可直接编辑该文件增删标的。

### 结构

```json
{
  "a_shares": {
    "index_major": [{"name": "...", "code": "000001.SH"}],
    "sse_stocks":   [{"name": "...", "code": "688981.SH"}],
    "sse_etf":      [{"name": "...", "code": "513310.SH"}],
    "szse_stocks":  [{"name": "...", "code": "000063.SZ"}],
    "szse_etf":     [{"name": "...", "code": ""}]
  },
  "hk_shares": {
    "index_major":  [{"name": "...", "code": "800000.HK"}],
    "hkex_stocks":  [{"name": "...", "code": "00700.HK"}],
    "hkex_etf":     [{"name": "...", "code": "02800.HK"}]
  },
  "us_shares": {
    "index_major":  [{"name": "...", "code": ".NDX"}],
    "stocks":       [{"name": "...", "code": "NVDA"}],
    "adr":          [{"name": "...", "code": "BABA"}],
    "etf":          [{"name": "...", "code": "QQQ"}]
  }
}
```

### 当前预设标的

- **A 股指数**：上证指数 (000001.SH)、深证成指 (399001.SZ)
- **A 股个股**：中芯国际 (688981.SH)、中兴通讯 (000063.SZ)
- **A 股 ETF**：中韩半导体 (513310.SH)
- **港股指数**：恒生指数 (800000.HK)、恒生科技指数 (800700.HK)
- **港股个股**：腾讯控股、阿里巴巴、小米、快手、京东、美团、中芯国际、泡泡玛特、宁德时代、比亚迪股份、香港交易所、友邦保险、中国移动、网易、百度集团、理想汽车、小鹏汽车、安踏体育、地平线机器人等 40+ 只
- **港股 ETF**：盈富基金 (02800.HK)、南方恒生科技 (03033.HK)
- **美股指数**：纳斯达克 100 (.NDX)、标普 500 (.SPX)
- **美股个股**：英伟达 (NVDA)
- **美股 ADR**：阿里巴巴 (BABA)
- **美股 ETF**：QQQ、SPY

> **注意**：`name` 和 `code` 为空的条目为占位符，请根据需要填写或删除。

***

## 研报校验

### 结构完整性校验（structure_checker.py）

`structure_checker.py` 脚本用于校验研报的结构完整性，是三道校验门禁中的第一道。

#### 用法

```bash
python3 structure_checker.py <report.md>
```

#### 功能说明

1. 检查研报是否包含所有必需章节（风险声明、宏观环境、A股/港股/美股预判、综合研判）
2. 检查每个标的章节是否包含必需元素（当前价格、五智能体观点、六情景表、置信度行）
3. 检查报告是否有收尾内容（策略建议、免责声明）

#### 退出码

- `0` — 报告结构完整
- `1` — 报告结构不完整

> **注意**：此脚本应在 `price_checker.py` 和 `targets_validator.py` 之前运行。

***

### 覆盖率校验（targets_validator.py）

`targets_validator.py` 脚本用于校验生成的研报是否完整覆盖 `targets.json` 中定义的所有标的。

#### 用法

```bash
python3 targets_validator.py <report.md> [--targets <targets.json>]
```

#### 功能说明

1. 从 `targets.json` 提取所有有效标的（`name` 和 `code` 均非空的条目）
2. 在研报 Markdown 中逐一搜索每个标的的名称或代码
3. 输出：遗漏标的列表、覆盖率统计

#### 退出码

| 退出码 | 含义        |
| --- | --------- |
| `0` | 全部覆盖，无遗漏  |
| `1` | 存在遗漏或多余标的 |

### 价格校验（price\_checker.py）

`price_checker.py` 脚本用于校验研报中每个标的的当前价格是否完整且合理，防止价格编造或估算错误。

#### 用法

```bash
python3 price_checker.py <report.md> [--targets <targets.json>] [--ref <reference_prices.json>] [--deviation <百分比>]
```

#### 功能说明

1. 从 `targets.json` 提取所有有效标的
2. 在研报 Markdown 中提取每个标的的"当前价格"字段
3. 检查四类问题：
   - **价格缺失** — 报告中未找到该标的的当前价格
   - **价格为零** — 价格为0或负数
   - **基本面异常** — 价格低于该市场最低合理阈值
   - **偏差异常** — 报告价格与 `reference_prices.json` 偏差超过阈值（默认50%）

#### 退出码

| 退出码 | 含义            |
| --- | ------------- |
| `0` | 所有价格数据完整且合理   |
| `1` | 存在缺失或异常价格     |

***

## 快速开始

### 前置条件

- [TRAE CN](https://www.trae.com.cn/) IDE（需支持 SOLO 模式）
- Python 3.10+（用于运行 `targets_validator.py` 和 `price_checker.py`）
- [uv](https://github.com/astral-sh/uv)（用于通过 `uvx` 安装 MCP 服务器）
- [Node.js](https://nodejs.org/)（用于通过 `npx` 安装 MCP 服务器）
- 可选：[Longport](https://longportapp.com/) 账户（用于获取港股/美股实时数据）

### 配置步骤

1. **配置 MCP 服务器**：复制示例配置并填入凭证：
   ```bash
   cp .trae/mcp.json.example .trae/mcp.json
   ```
   编辑 `.trae/mcp.json`，替换以下占位符：
   - `LONGPORT_APP_KEY`、`LONGPORT_APP_SECRET`、`LONGPORT_ACCESS_TOKEN` — 你的 Longport API 凭证
   - `TARGETS_JSON_PATH` — `targets.json` 的绝对路径
2. **配置标的**：根据需要编辑 `targets.json`，增删需要分析的指数、股票和 ETF。
3. **设置智能体**：使用 `agents_info/` 中的信息将四个智能体导入 TRAE CN：
   - Livermore：参见 `agents_info/Livermore_info.md` 获取提示词
   - Buffett：参见 `agents_info/Buffet_info.md` 获取提示词
   - Cathie Wood：参见 `agents_info/CathieWood_info.md` 获取提示词
   - Ray Dalio：参见 `agents_info/RayDalio_info.md` 获取提示词

### 生成研报

配置完成后，在 TRAE CN 中切换到 **SOLO 模式**，向 SOLO Agent 发送以下指令：

```PlainText
1、你和 @Livermore @Buffett @CathieWood @RayDalio 一起学习这个目录(/path/to/MarketForecastingAgents/reports/)中的金融市场分析逻辑和回答框架。
2、先由 @RayDalio 完成宏观框架分析：诊断经济机器状态，确定短期债务周期位置，评估四环境概率（增长↑+通胀↑、增长↑+通胀↓、增长↓+通胀↑、增长↓+通胀↓），为后续所有分析提供宏观顶层约束。
3、你们5个智能体(@Livermore @Buffett @CathieWood @RayDalio @SOLO Agent)一起利用 MCP 工具或 WebSearch 技能搜索尽可能多的最新数据和信息。⚠️每个智能体必须返回每个标的的最新价格，缺失任何标的的价格数据即为失败。
4、你（SOLO Agent）收集四个投资智能体返回的最新价格，交叉验证后保存至 reference_prices.json（格式：{"000001.SH": 4152.000, "00700.HK": 460.000, ...}）。若某标的价格四个智能体均未返回，你必须通过 WebSearch 搜索补充后方可继续。
5、你们5个智能体(@Livermore @Buffett @CathieWood @RayDalio @SOLO Agent)商量探讨后给出一份截止今天当前时刻的接下来半年这个文件(/path/to/MarketForecastingAgents/targets.json)中提到的所有标的的走势预判，分别给出以下每个选项的概率值和每个选项的价格运行区间并说明理由，选项：1、震荡偏强；2、震荡偏弱；3、震荡上行；4、震荡下行；5、直接上行；6、直接下行。⚠️报告中所有价格必须来源于 reference_prices.json，禁止凭记忆估算或自行填充。
6、你把你们5个智能体(@Livermore @Buffett @CathieWood @RayDalio @SOLO Agent)的输出内容进行综合分析，把综合分析的结果保存在 Markdown 文档(文中内容一定要体现出走势预判的时间段是未来半年！)中并把这个文档存放在这个目录(/path/to/MarketForecastingAgents/reports/)中。
7、由你来进行价格校验：运行这个Py文件(/path/to/MarketForecastingAgents/price_checker.py)，运行后若退出码为1则返回步骤4修正价格问题直到退出码为0为止。
8、最后由你来进行目标数校验：运行这个Py文件(/path/to/MarketForecastingAgents/targets_validator.py)，运行后若退出码为1则重新执行步骤1-8直到退出码为0为止。
```

> **重要提示**：请将 `/path/to/MarketForecastingAgents/` 替换为你系统上的实际绝对路径。

***

## 走势预判情景

研报中对每个标的的走势预判涵盖以下六种概率加权情景：

| 编号 | 情景   | 描述            |
| -- | ---- | ------------- |
| 1  | 震荡偏强 | 价格在区间内震荡但偏向上行 |
| 2  | 震荡偏弱 | 价格在区间内震荡但偏向下行 |
| 3  | 震荡上行 | 价格总体上行但伴随显著震荡 |
| 4  | 震荡下行 | 价格总体下行但伴随显著震荡 |
| 5  | 直接上行 | 价格稳步上行，无明显回调  |
| 6  | 直接下行 | 价格稳步下行，无明显反弹  |

***

## 免责声明

本项目生成的研报仅供参考，不构成任何投资建议。金融市场存在固有风险，投资需谨慎，请务必进行独立判断。

## 版权声明

© 2026 MarketForecastingAgents 贡献者。保留所有权利。

## 许可证

本项目采用 PolyForm Noncommercial License 1.0.0 许可证。有关详细条款，请参阅仓库根目录中的 `LICENSE` 文件。

**非商业使用**——包括个人研究、学习、爱好项目以及教育或慈善机构使用——在许可证条款下免费且被允许。

**商业使用**——包括但不限于将本软件集成到商业产品或服务中——需要单独获取商业许可。如有商业许可或商务合作意向，请联系项目维护者：

- **微信号**：xhqingxhqing
- **邮箱**：huaqingxu89@gmail.com

## 贡献指南

向本项目提交贡献即表示您同意 [CONTRIBUTING.md](CONTRIBUTING.md) 中的条款，包括授予项目维护者对您贡献内容的再授权权利。
