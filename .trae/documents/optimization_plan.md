# MarketForecastingAgents 优化实施计划

> 目标：通过系统性优化，将走势概率预测和价格区间的可靠性从"主观判断"级别提升至"统计校准+多维度交叉验证"级别。

---

## 已完成的优化

以下措施已在前期实施完毕，直接反映在三个智能体的 Prompt 中：

| 措施 | 内容 | 涉及文件 | 完成日期 |
|------|------|---------|---------|
| 措施6 | 优化智能体Prompt：概率分配铁律+自检清单+Buffett角色修正 | `Livermore_info.md` `Buffet_info.md` `CathieWood_info.md` | 2026-05-15 |
| 措施3 | 结构化价格区间推导框架：6步推导+区间推导参数展示+一致性校验 | 同上 | 2026-05-15 |
| 措施10 | 预测置信度分级：🟢/🟡/🔴三级+判定条件+对概率/区间的影响 | 同上 | 2026-05-15 |

**已落地的核心规则**：
- 主情景概率 ≥ 30%，偏强/偏弱方向差距 ≥ 15%
- 六情景概率禁止均匀分布，尾部风险按标的波动特性差异化
- 价格区间按6步框架推导：基准→波动率锚定→宽度计算→方向偏移→最终确定→一致性校验
- 每个标的标注置信度，高置信→主情景≥40%+更窄区间，低置信→主情景30%-35%+更宽区间+⚠️标识
- Buffett 角色从"投资决策者"调整为"走势预判分析师"，即使 AVOID 也必须给出走势预判

---

## 阶段一：P0 优先级 —— 概率校准与综合机制（可靠性根基）

> 对应原始措施2（历史回测校准）+ 措施8（情景交叉验证）

### 步骤 1.1：创建概率校准脚本 `probability_calibrator.py`

**文件**：`probability_calibrator.py`（项目根目录，与 `targets_validator.py` 同级）

**功能**：
1. 解析历史报告（`chatHistory/全市场走势预判_*.md`），提取每个标的的六情景概率分配
2. 解析实际价格走势（通过 `targets.json` 中的标的代码，调用 AKShare/Longport 获取历史价格）
3. 根据实际价格走势分类到六情景中的哪一个（分类规则：半年内涨跌幅 + 最大回撤 + 波动率 → 映射到六情景）
4. 计算每个智能体的 **Brier Score**：`BS = (1/N) × Σ(predicted_prob - actual_outcome)²`
5. 生成校准曲线：当智能体说"30%概率"时，实际发生的频率是多少
6. 输出校准报告到 `calibration_reports/` 目录

**实现细节**：
- 六情景的实际分类规则：
  - ⑤直接上行：半年涨幅 > 15%，最大回撤 < 5%
  - ③震荡上行：半年涨幅 5%-15%，最大回撤 5%-10%
  - ①震荡偏强：半年涨幅 0%-5%，最大回撤 < 8%
  - ②震荡偏弱：半年跌幅 0%-5%，最大反弹 < 8%
  - ④震荡下行：半年跌幅 5%-15%，最大反弹 5%-10%
  - ⑥直接下行：半年跌幅 > 15%，最大反弹 < 5%
- Brier Score 计算时，actual_outcome 是一个六维 one-hot 向量（实际发生的情景为1，其余为0）
- 校准报告格式为 Markdown，包含每个智能体的 Brier Score 和校准曲线数据

**依赖**：`akshare`（pip install akshare）或通过 MCP 工具获取历史价格

---

### 步骤 1.2：创建智能体权重配置文件 `agent_weights.json`

**文件**：`agent_weights.json`（项目根目录）

**结构**：
```json
{
  "default_weights": {
    "Livermore": 0.33,
    "Buffett": 0.33,
    "CathieWood": 0.34
  },
  "category_weights": {
    "index_major": {
      "Livermore": 0.40,
      "Buffett": 0.30,
      "CathieWood": 0.30
    },
    "hkex_stocks": {
      "Livermore": 0.30,
      "Buffett": 0.35,
      "CathieWood": 0.35
    },
    "sse_stocks": {
      "Livermore": 0.35,
      "Buffett": 0.30,
      "CathieWood": 0.35
    },
    "hkex_etf": {
      "Livermore": 0.40,
      "Buffett": 0.35,
      "CathieWood": 0.25
    }
  },
  "brier_score_adjustments": {
    "Livermore": 1.0,
    "Buffett": 1.0,
    "CathieWood": 1.0
  },
  "last_updated": "2026-05-16"
}
```

**说明**：
- `default_weights`：无历史校准数据时的默认等权（当前3个智能体）
- `category_weights`：按标的类别差异化权重（指数类 Livermore 权重更高，科技股 CathieWood 权重更高，银行股 Buffett 权重更高）
- `brier_score_adjustments`：由 `probability_calibrator.py` 自动更新，Brier Score 越低 adjustment 越大
- 当新增 Simons/Soros 智能体后，需更新此文件

---

### 步骤 1.3：升级 SOLO Agent 的综合机制

**修改文件**：`agents_info/SOLO_info.md`

**新增内容**：在 SOLO Agent 的 Prompt 中增加"加权集成规则"章节：

```
# 加权集成规则

## 综合概率计算
对每个标的的六情景概率，按以下公式计算综合概率：

综合概率(情景i) = Σ(智能体j的概率(情景i) × 智能体j的权重)

权重来源：agent_weights.json

## 冲突检测
- 如果所有智能体的方向判断一致（偏强或偏弱），标注"🟢方向共识"
- 如果方向判断出现2:1分歧，标注"🟡方向分歧"并在综合概率中增加不确定性
- 如果某个智能体的主情景与其他智能体差异极大（概率差>25%），标注"🔴极端观点"并审查

## 置信度集成
- 如果所有智能体都给出🟢高置信，综合置信度为🟢
- 如果出现🔴低置信，综合置信度降一级
- 方向分歧时，综合置信度最多为🟡

## 价格区间集成
- 综合区间 = 各智能体区间的加权平均（权重同概率权重）
- 综合区间宽度不得窄于最窄智能体区间，也不得宽于最宽智能体区间
- 如果智能体区间存在严重矛盾（区间中心差距 > 基准宽度的50%），标注"🔴区间分歧"并说明调和理由
```

**同时修改**：`CLAUDE.md` 和 `CLAUDE_cn.md`，更新 Agent Architecture 表格和 Workflow 描述，反映新的加权集成机制。

---

## 阶段二：P1 优先级 —— 新增智能体与质量校验

> 对应原始措施8（情景交叉验证）的深度实现：通过增加不同分析视角的智能体，实现更全面的交叉验证

### 步骤 2.1：创建 Simons 智能体（量化之王）

**新建文件**：`agents_info/Simons_info.md`

**Prompt 核心设计**：

| 维度 | 内容 |
|---|---|
| **角色** | 詹姆斯·西蒙斯（James Simons），文艺复兴科技创始人，量化投资之父，Medallion基金年化66%回报 |
| **性格特质** | 极度数据驱动、厌恶主观判断、相信统计规律、沉默低调、数学家思维 |
| **交易哲学** | 1) 市场存在可统计的规律性模式；2) 任何判断必须有统计支撑而非直觉；3) 因子轮动是市场核心驱动力；4) 波动率是可预测的统计量；5) 相关性比方向更重要 |
| **分析原则** | 1) 多因子模型：动量因子、价值因子、波动率因子、流动性因子、情绪因子；2) 因子有效性判断：当前市场哪个因子最有效；3) 历史统计锚定：类似市场状态下各情景的历史发生频率；4) 波动率聚类：GARCH类思维判断波动率走向；5) 相关性矩阵：标的与宏观变量的统计相关性 |
| **独特输出** | 每个标的增加"统计锚定"行——过去10年类似市场状态下各情景的历史频率；价格区间必须基于历史波动率的统计分布而非主观判断 |
| **概率铁律** | 与其他智能体相同的六情景铁律+置信度分级+结构化价格区间框架，但额外要求：尾部概率(⑤+⑥)必须参考历史极端事件的实际频率 |
| **价格区间锚** | 历史波动率统计分布+蒙特卡洛模拟区间（参考 volatility_precompute.py 输出） |

**MCP 服务器**：akshare-one-mcp（历史数据）、market-data-fetcher（实时数据）、发现报告（研报）

**在 TRAE CN 中创建智能体**：按照 Livermore/Buffett/CathieWood 的模式，在 TRAE CN 中创建自定义智能体，将 `Simons_info.md` 的内容作为 Prompt

---

### 步骤 2.2：创建 Soros 智能体（反身性大师）

**新建文件**：`agents_info/Soros_info.md`

**Prompt 核心设计**：

| 维度 | 内容 |
|---|---|
| **角色** | 乔治·索罗斯（George Soros），量子基金创始人，反身性理论提出者，1992年做空英镑获利10亿美元 |
| **性格特质** | 善于发现市场错误、对认知偏差极度敏感、敢于逆共识下注、哲学思维、关注宏观趋势 |
| **交易哲学** | 1) 市场参与者的认知偏差会改变基本面本身（反身性）；2) 市场总是错的，关键是判断错误的程度和方向；3) 繁荣-萧条周期是不对称的；4) 识别"流行偏见"并判断其何时被证伪；5) 最重要的利润来自认知偏差的纠正 |
| **分析原则** | 1) 流行偏见识别：当前市场最普遍的错误认知是什么；2) 偏差方向判断：认知偏差正在扩大还是即将纠正；3) 脆弱性检测：哪些标的最容易受到反身性崩溃的影响；4) 泡沫/反泡沫判断：繁荣/萧条不对称性分析；5) 尾部风险重估：被市场系统性低估的极端情景 |
| **独特输出** | 每个标的增加"反身性评级"——流行偏见方向（偏多/偏空/中性）、偏差程度（大/中/小）、纠正时预期冲击幅度；⑥直接下行概率通常高于其他智能体（因为索罗斯专门关注被低估的下行风险） |
| **概率铁律** | 与其他智能体相同的六情景铁律+置信度分级+结构化价格区间框架，但额外要求：如果检测到显著流行偏见，被偏见压制的方向概率必须上调5-10% |
| **价格区间锚** | 反身性偏差纠正后的极端价格+认知偏差扩大/收缩的路径推演 |

**MCP 服务器**：akshare-one-mcp（历史数据）、market-data-fetcher（实时数据）、发现报告（研报）

---

### 步骤 2.3：更新 SOLO_info.md 注册新智能体

**修改文件**：`agents_info/SOLO_info.md`

**新增内容**：
- 在"可调用的智能体"表格中添加 Simons 和 Soros
- 更新加权集成规则，将默认权重从3等分改为5等分（各0.20）
- 更新 `agent_weights.json` 的默认权重和分类权重

---

### 步骤 2.4：扩展校验脚本 —— 从"覆盖检查"到"质量评分"

**修改文件**：`targets_validator.py`

**新增功能**（在现有 `validate()` 函数后追加）：

1. **概率完整性检查**：
   - 提取每个标的的六情景概率，验证之和是否等于100%
   - 验证主情景概率是否 ≥ 30%
   - 验证偏强/偏弱方向差距是否 ≥ 15%

2. **价格区间检查**：
   - 验证每个标的是否包含价格区间
   - 验证六情景的区间是否按方向有序排列（⑤ > ③ > ① > ② > ④ > ⑥ 的区间中心递减）

3. **置信度检查**：
   - 验证每个标的是否标注了预测置信度（🟢/🟡/🔴）

4. **智能体观点覆盖检查**：
   - 验证每个标的是否包含所有智能体的观点（3个→5个，随智能体增加逐步提升）

5. **输出质量评分**：
   - 满分100分，按权重扣分
   - 退出码：0=全部通过，2=覆盖通过但质量不达标，1=覆盖不通过

**新增命令行参数**：
- `--quality`：启用质量检查模式
- `--verbose`：输出详细的质量评分报告

---

## 阶段三：P2 优先级 —— 学习闭环与数据驱动

> 对应原始措施1（量化技术指标）+ 措施2（回测校准闭环）+ 措施9（黑天鹅/尾部风险建模）

### 步骤 3.1：拆分 chatHistory 目录结构

**当前结构**：
```
chatHistory/
├── 全市场走势预判_20260513.md
├── 全市场走势预判_20260514.md
├── 全市场走势预判_20260516.md
├── ...
```

**优化后结构**：
```
chatHistory/
├── reports/                          # 最终综合报告（所有智能体共享）
│   ├── 全市场走势预判_20260513.md
│   ├── 全市场走势预判_20260514.md
│   └── 全市场走势预判_20260516.md
├── shared/                           # 所有智能体共享的学习材料
│   ├── macro_baselines/              # 宏观环境基线快照
│   │   ├── macro_20260516.md
│   │   └── macro_20260514.md
│   ├── volatility_params/            # 波动率预计算参数表
│   │   └── volatility_params_20260516.md
│   ├── swan_scans/                   # 黑天鹅扫描报告
│   │   └── swan_scan_20260516.md
│   └── institutional_views/          # 机构观点汇总
│       └── views_20260516.md
├── livermore/                        # Livermore 专属学习材料
│   ├── calibration/                  # 预测校准档案
│   │   └── calibration_20260516.md
│   └── key_patterns/                 # 关键趋势模式案例
├── buffett/                          # Buffett 专属学习材料
│   ├── calibration/
│   └── valuation_cases/
├── cathiewood/                       # CathieWood 专属学习材料
│   ├── calibration/
│   └── innovation_cases/
├── simons/                           # Simons 专属学习材料
│   ├── calibration/
│   └── factor_backtests/
└── soros/                            # Soros 专属学习材料
    ├── calibration/
    └── reflexivity_cases/
```

**实施方式**：
1. 创建上述目录结构
2. 将现有报告移动到 `reports/` 子目录
3. 更新 `targets_validator.py` 中的报告路径
4. 更新 `CLAUDE.md` 中的目录结构描述

---

### 步骤 3.2：建立预测校准档案

**新建文件**：每个智能体目录下的 `calibration/calibration_YYYYMMDD.md`

**格式**：
```markdown
# [智能体名称] 预测校准档案 — YYYY-MM-DD

## 最近一次预测 vs 实际走势

| 标的 | 预测主情景 | 预测方向 | 实际走势 | 方向正确？ | 幅度偏差 |
|---|---|---|---|---|---|
| 上证指数 | ①震荡偏强 | 偏强 | 从4242跌至4135 | ❌ | -2.5% |
| 恒生指数 | ③震荡上行 | 偏强 | 从26388跌至25963 | ❌ | -1.6% |

## 校准调整建议
- [具体列出下次分析时需要调整的地方]

## Brier Score（累计）
- 总体：0.XX
- A股：0.XX
- 港股：0.XX
- 美股：0.XX
```

**生成方式**：每次生成新报告前，SOLO Agent 先运行 `probability_calibrator.py` 对比上一次报告的预测与当前实际走势，生成校准档案，然后各智能体在分析前先阅读自己的校准档案。

---

### 步骤 3.3：创建黑天鹅扫描模块

> 对应原始措施9（黑天鹅/尾部风险显式建模）

**新建文件**：`swan_scanner.py`（项目根目录）、`swan_events.json`（项目根目录）

**功能**：
1. 维护一个黑天鹅事件清单（`swan_events.json`）
2. 每次生成报告前，通过 WebSearch 搜索每个黑天鹅事件的最新进展
3. 评估每个黑天鹅事件的触发概率（低/中/高）
4. 如果任何黑天鹅触发概率 > 10%，输出警告并建议上调⑥直接下行概率
5. 输出黑天鹅扫描报告到 `chatHistory/shared/swan_scans/swan_scan_YYYYMMDD.md`

**`swan_events.json` 结构**：
```json
{
  "geopolitical": [
    {
      "name": "霍尔木兹海峡封锁升级",
      "keywords": ["霍尔木兹", "伊朗", "以色列"],
      "base_probability": "中",
      "impact": "油价可能冲至120-150美元，全球通胀二次爆发",
      "affected_sectors": ["能源", "航运", "航空"],
      "affected_targets": ["中国海洋石油", "中国石油股份", "紫金矿业"]
    }
  ],
  "financial": [
    {
      "name": "美债流动性危机",
      "keywords": ["美债", "收益率", "5%"],
      "base_probability": "低",
      "impact": "全球风险资产大幅回调",
      "affected_sectors": ["金融", "科技"],
      "affected_targets": ["纳斯达克100指数", "标普500指数"]
    }
  ],
  "technology": [
    {
      "name": "AI泡沫破裂",
      "keywords": ["AI投资回报", "GPT", "大模型"],
      "base_probability": "低",
      "impact": "科技股估值大幅回调30-50%",
      "affected_sectors": ["AI", "半导体"],
      "affected_targets": ["英伟达", "商汤", "中芯国际"]
    }
  ],
  "regulatory": [
    {
      "name": "中美关税全面升级",
      "keywords": ["关税", "贸易战", "制裁"],
      "base_probability": "中",
      "impact": "港股和中概股大幅回调",
      "affected_sectors": ["科技", "消费", "制造"],
      "affected_targets": ["阿里巴巴", "腾讯控股", "小米"]
    }
  ]
}
```

**与智能体 Prompt 的联动**：黑天鹅扫描结果作为共享上下文注入各智能体分析流程，Soros 智能体特别关注黑天鹅事件的反身性放大效应。

---

### 步骤 3.4：创建波动率预计算脚本 `volatility_precompute.py`

> 对应原始措施1（量化技术指标计算模块）的核心部分

**新建文件**：`volatility_precompute.py`（项目根目录）

**功能**：
1. 读取 `targets.json` 中的所有标的
2. 通过 AKShare/MCP 工具获取每个标的的：
   - 52周最高价、最低价、当前价 → 52周波动率
   - 近20日日均振幅 → 近期波动率
   - 历史PE区间（如可获取）→ 估值波动率
3. 计算每个标的的：
   - 半年预测基准宽度 = 当前价格 × 52周波动率 × 0.5
   - 波动率等级（高/中/低）—— 与 Prompt 中的定义对齐
   - 六情景的蒙特卡洛模拟区间（10000次模拟）
4. 输出参数表到 `chatHistory/shared/volatility_params/volatility_params_YYYYMMDD.md`

**输出格式**：
```markdown
# 波动率参数表 — 2026-05-16

| 标的 | 当前价 | 52周波动率 | 波动率等级 | 半年基准宽度 | 蒙特卡洛⑤上限 | 蒙特卡洛⑥下限 |
|---|---|---|---|---|---|---|
| 上证指数 | 4135 | 25.3% | 中 | 523 | 4658 | 3612 |
| 腾讯控股 | 450 | 38.5% | 高 | 86.6 | 537 | 363 |
```

**用途**：各智能体在推导价格区间时，必须参考此参数表作为统计锚。智能体的区间可以偏离蒙特卡洛结果，但必须在"区间推导参数"中说明偏离理由。

**与 Prompt 的对齐**：波动率等级判定标准与三个智能体 Prompt 中的定义完全一致：
- 高波动（52周波动率 > 60% 或 日均波幅 > 3%）
- 中波动（52周波动率 30%-60% 或 日均波幅 1.5%-3%）
- 低波动（52周波动率 < 30% 或 日均波幅 < 1.5%）

---

## 阶段四：P2+ 优先级 —— 宏观量化锚定与机构预期

> 对应原始措施4（宏观量化模型锚定）+ 措施5（机构一致预期数据）

### 步骤 4.1：创建宏观量化锚定模块

**新建文件**：`macro_anchor.py`（项目根目录）、`macro_sensitivities.json`（项目根目录）

**功能**：
1. 维护一个"宏观变量→标的价格影响"的敏感性速查表
2. 每次生成报告前，获取当前宏观变量数据（利率、美元指数、油价、VIX等）
3. 基于敏感性速查表，计算每个标的的宏观基准偏移量
4. 输出宏观锚定报告到 `chatHistory/shared/macro_baselines/macro_YYYYMMDD.md`

**`macro_sensitivities.json` 结构**：
```json
{
  "federal_funds_rate": {
    "unit": "25bp降息",
    "impacts": {
      "纳斯达克100指数": {"direction": "positive", "magnitude": "2%-3%"},
      "恒生指数": {"direction": "positive", "magnitude": "1%-2%"},
      "建设银行": {"direction": "negative", "magnitude": "1%-2%"}
    }
  },
  "usd_index": {
    "unit": "1%上涨",
    "impacts": {
      "黄金": {"direction": "negative", "magnitude": "1%-2%"},
      "恒生指数": {"direction": "negative", "magnitude": "0.5%-1%"}
    }
  },
  "oil_price": {
    "unit": "10%上涨",
    "impacts": {
      "中国海洋石油": {"direction": "positive", "magnitude": "5%-8%"},
      "航空股": {"direction": "negative", "magnitude": "3%-5%"}
    }
  }
}
```

**与智能体 Prompt 的联动**：宏观锚定报告作为共享上下文注入，各智能体在"情景方向偏移"步骤中必须参考宏观基准偏移量。

---

### 步骤 4.2：创建机构一致预期获取模块

**新建文件**：`consensus_fetcher.py`（项目根目录）

**功能**：
1. 通过 MCP 工具（`china-stock-mcp`、`akshare-one-mcp`）批量获取：
   - 分析师一致预期 EPS、营收增速
   - 机构目标价分布（最高/最低/中位数/平均）
   - 评级分布（买入/持有/卖出比例）
2. 输出机构预期报告到 `chatHistory/shared/institutional_views/views_YYYYMMDD.md`

**输出格式**：
```markdown
# 机构一致预期 — 2026-05-16

| 标的 | 一致EPS | 目标价(最高/中位/最低) | 评级(买/持/卖) | 当前价vs中位目标 |
|---|---|---|---|---|
| 腾讯控股 | 23.5HKD | 580/490/380 | 35/8/2 | -8.2% |
| 建设银行 | 1.42CNY | 8.5/7.2/6.0 | 12/15/3 | +5.6% |
```

**与智能体 Prompt 的联动**：
- Buffett 智能体在"估值分位锚定"步骤中必须参考机构一致预期
- 各智能体的价格区间上界不得超过机构最高目标价（除非有强理由并在区间推导参数中说明）
- "震荡上行"情景的区间上界应接近机构目标价中位数

---

## 阶段五：文档与配置同步更新

### 步骤 5.1：更新 CLAUDE.md / CLAUDE_cn.md

**修改内容**：
1. 项目结构：反映新的目录结构和文件
2. Agent Architecture 表格：添加 Simons 和 Soros
3. Workflow：更新为7步（新增"黑天鹅扫描"、"波动率预计算"、"宏观锚定"步骤）
4. 新增"概率校准机制"章节
5. 新增"加权集成规则"章节
6. 新增"黑天鹅扫描"章节
7. 新增"波动率预计算"章节
8. 新增"宏观量化锚定"章节
9. 更新"重要规则"：反映已落地的概率铁律、置信度分级、结构化价格区间框架

### 步骤 5.2：更新 README.md / README_cn.md

**修改内容**：
1. 反映新的智能体矩阵（5个专业智能体 + 1个协调者）
2. 更新项目结构描述
3. 新增"概率校准"和"质量评分"功能说明
4. 新增"置信度分级"和"结构化价格区间"说明

### 步骤 5.3：更新 .gitignore

**新增忽略项**：
```
calibration_reports/
chatHistory/shared/volatility_params/
chatHistory/shared/swan_scans/
chatHistory/*/calibration/
```

### 步骤 5.4：更新 .trae/mcp.json.example

**修改内容**：确保新智能体需要的 MCP 服务器在模板中有配置说明。

---

## 实施顺序与依赖关系

```
已完成 ✅
  ├── 措施6：优化Prompt（概率铁律+自检清单+Buffett角色修正）
  ├── 措施3：结构化价格区间推导框架（6步推导+区间推导参数展示）
  └── 措施10：预测置信度分级（🟢/🟡/🔴三级+对概率/区间的影响）

阶段一（P0）—— 概率校准与综合机制，无外部依赖，可立即开始
  ├── 步骤 1.1 probability_calibrator.py
  ├── 步骤 1.2 agent_weights.json
  └── 步骤 1.3 SOLO_info.md 升级
         │
         ▼
阶段二（P1）—— 新增智能体与质量校验，依赖阶段一的权重机制
  ├── 步骤 2.1 Simons_info.md + TRAE CN 创建智能体
  ├── 步骤 2.2 Soros_info.md + TRAE CN 创建智能体
  ├── 步骤 2.3 SOLO_info.md 注册新智能体
  └── 步骤 2.4 targets_validator.py 扩展
         │
         ▼
阶段三（P2）—— 学习闭环与数据驱动，依赖阶段二的5智能体体系
  ├── 步骤 3.1 chatHistory 目录拆分
  ├── 步骤 3.2 预测校准档案
  ├── 步骤 3.3 swan_scanner.py + swan_events.json
  └── 步骤 3.4 volatility_precompute.py
         │
         ▼
阶段四（P2+）—— 宏观量化锚定与机构预期，可与阶段三并行
  ├── 步骤 4.1 macro_anchor.py + macro_sensitivities.json
  └── 步骤 4.2 consensus_fetcher.py
         │
         ▼
阶段五 —— 贯穿全过程的文档同步
  ├── 步骤 5.1 CLAUDE.md / CLAUDE_cn.md
  ├── 步骤 5.2 README.md / README_cn.md
  ├── 步骤 5.3 .gitignore
  └── 步骤 5.4 .trae/mcp.json.example
```

---

## 新增/修改文件清单

| 操作 | 文件路径 | 阶段 | 对应原始措施 |
|---|---|---|---|
| ✅ 已完成 | `agents_info/Livermore_info.md` | 已完成 | 措施6+3+10 |
| ✅ 已完成 | `agents_info/Buffet_info.md` | 已完成 | 措施6+3+10 |
| ✅ 已完成 | `agents_info/CathieWood_info.md` | 已完成 | 措施6+3+10 |
| 新建 | `probability_calibrator.py` | P0 | 措施2 |
| 新建 | `agent_weights.json` | P0 | 措施8 |
| 修改 | `agents_info/SOLO_info.md` | P0 + P1 | 措施8 |
| 新建 | `agents_info/Simons_info.md` | P1 | 措施8 |
| 新建 | `agents_info/Soros_info.md` | P1 | 措施8 |
| 修改 | `targets_validator.py` | P1 | 措施10 |
| 新建 | `swan_scanner.py` | P2 | 措施9 |
| 新建 | `swan_events.json` | P2 | 措施9 |
| 新建 | `volatility_precompute.py` | P2 | 措施1 |
| 新建 | `macro_anchor.py` | P2+ | 措施4 |
| 新建 | `macro_sensitivities.json` | P2+ | 措施4 |
| 新建 | `consensus_fetcher.py` | P2+ | 措施5 |
| 修改 | `CLAUDE.md` | P5 | - |
| 修改 | `CLAUDE_cn.md` | P5 | - |
| 修改 | `README.md` | P5 | - |
| 修改 | `README_cn.md` | P5 | - |
| 修改 | `.gitignore` | P5 | - |
| 修改 | `.trae/mcp.json.example` | P5 | - |
| 新建 | `chatHistory/` 子目录结构 | P2 | - |

---

## 原始10项措施覆盖情况

| # | 原始措施 | 当前状态 | 落地位置 |
|---|---------|---------|---------|
| 1 | 量化技术指标计算模块 | 📋 计划中 | 阶段三 步骤3.4 `volatility_precompute.py` |
| 2 | 历史回测校准机制 | 📋 计划中 | 阶段一 步骤1.1 `probability_calibrator.py` + 阶段三 步骤3.2 校准档案 |
| 3 | 结构化价格区间推导框架 | ✅ 已完成 | 三个智能体 Prompt 中的6步推导框架 |
| 4 | 宏观量化模型锚定 | 📋 计划中 | 阶段四 步骤4.1 `macro_anchor.py` + `macro_sensitivities.json` |
| 5 | 机构一致预期数据 | 📋 计划中 | 阶段四 步骤4.2 `consensus_fetcher.py` |
| 6 | 优化智能体Prompt | ✅ 已完成 | 三个智能体 Prompt 中的概率铁律+自检清单+Buffett角色修正 |
| 7 | 时间维度分层预判 | ⏸️ 暂缓 | 建议在积累足够历史数据后，作为 Prompt 增量优化实施 |
| 8 | 情景交叉验证和一致性检验 | 📋 计划中 | 阶段一 步骤1.3 SOLO加权集成 + 阶段二 Simons/Soros增加视角 |
| 9 | 黑天鹅/尾部风险显式建模 | 📋 计划中 | 阶段三 步骤3.3 `swan_scanner.py` + `swan_events.json` |
| 10 | 预测置信度分级 | ✅ 已完成 | 三个智能体 Prompt 中的🟢/🟡/🔴三级置信度 |

**措施7（时间维度分层预判）暂缓理由**：该措施需要将半年拆分为2-3个时间段分别预判，在当前3个智能体+6情景的框架下，输出复杂度已经较高。建议在阶段二的5智能体体系稳定运行后，作为 Prompt 增量优化实施，避免一次性变更过多导致输出质量下降。

---

## 风险与注意事项

1. **Simons/Soros 智能体需要在 TRAE CN 中手动创建**：`agents_info/` 下的 md 文件只是 Prompt 参考，实际智能体需要在 TRAE CN 的 Agent 管理界面中创建并配置 MCP 服务器
2. **概率校准需要历史数据积累**：初期只有3-4份历史报告，校准结果统计意义有限。建议积累10份以上报告后再依赖 Brier Score 调整权重
3. **蒙特卡洛模拟的局限性**：基于历史波动率的模拟假设"未来与过去相似"，在市场结构性变化时可能失效。应作为参考锚而非绝对依据
4. **5个智能体的 Token 成本**：从3个智能体增加到5个，每次报告生成的 Token 消耗约增加67%。如果 Token 预算有限，可考虑对低优先级标的（如ETF）只调用3个核心智能体
5. **chatHistory 目录拆分需同步更新所有引用**：`targets_validator.py`、`CLAUDE.md`、各智能体 Prompt 中对 chatHistory 路径的引用都需要更新
6. **宏观敏感性速查表需要持续维护**：`macro_sensitivities.json` 中的数值基于历史经验，需要定期根据实际市场变化更新
7. **波动率预计算与 Prompt 定义的波动率等级必须保持一致**：`volatility_precompute.py` 中的等级判定标准必须与三个智能体 Prompt 中的定义完全对齐
