# AGENTS.md — Agent Orchestration Layer

> **Purpose**: This file defines the relationships, dependencies, communication protocols, and coordination rules between agents. It does NOT duplicate project knowledge (see `CLAUDE.md`) or individual agent behavior (see `agents_info/`).

---

## 1. Agent Registry

| ID | Role | Invocation Priority | Input Dependencies | Output Contract | Key MCP Servers |
|---|---|---|---|---|---|
| RayDalio | Macro Cycle Analyst | 1 (first) | None | Macro machine diagnosis (3 markets), four-environment probability matrix, per-target macro sensitivity, per-target latest price | akshare-one-mcp, market-data-fetcher |
| Livermore | Trend-Following Analyst | 2 | RayDalio macro framework | Per-target trend judgment, key levels, volume-price analysis, six-scenario table, per-target latest price | mcp-aktools, financemcp-dcths, akshare-one-mcp, market-data-fetcher |
| Buffett | Valuation Anchor | 2 | RayDalio macro framework | Per-target valuation anchor (intrinsic value range, valuation ceiling/floor, deviation signal, mean-reversion probability), per-target latest price | china-stock-mcp, akshare-one-mcp, tushareMcp, market-data-fetcher |
| CathieWood | Innovation Investing Analyst | 2 | RayDalio macro framework | Per-target innovation exposure (A-track/B-track), catalyst map, six-scenario table, per-target latest price | financekit, market-data-fetcher |
| SOLO | Coordinator | 3 (last) | All four agents | reference_prices.json, merged report, validation results | File system, command execution |

---

## 2. Orchestration DAG

```
Phase 1: Macro Framework (serial, blocking)
    RayDalio ──→ outputs macro diagnosis + four-environment matrix

Phase 2: Parallel Analysis (concurrent, non-blocking)
    ├── Livermore  (receives RayDalio macro framework as constraint)
    ├── Buffett    (receives RayDalio macro framework as constraint)
    └── CathieWood (receives RayDalio macro framework as constraint)

Phase 3: Coordination (serial, blocking)
    SOLO Agent ──→ collects all outputs, builds reference_prices.json,
                    merges into report, runs validation
```

**Serial boundary**: Phase 1 MUST complete before Phase 2 starts. RayDalio's macro framework is the top-down constraint for all subsequent analysis.

**Parallel window**: Livermore, Buffett, and CathieWood run independently in Phase 2. They do NOT depend on each other.

**Convergence point**: SOLO Agent waits for ALL four agents to complete before starting Phase 3.

---

## 3. Inter-Agent Communication Protocol

### 3.1 RayDalio → Other Agents

RayDalio's output is injected as a **macro constraint** into each Phase 2 agent's context. The following elements MUST be passed:

| Element | Format | Purpose |
|---|---|---|
| Short-term debt cycle position (per market) | Structured text | Constrains directional bias |
| Four-environment probability matrix | Table (env / growth / inflation / probability) | Constrains scenario probability ranges |
| Key causal chain | One-sentence summary | Guides liquidity/growth reasoning |
| Per-target latest price | `{"CODE": price}` | Price data source |

**Constraint rule**: If RayDalio's macro framework indicates "late tightening" or "recession risk", Phase 2 agents MUST NOT assign >60% probability to bullish scenarios without explicit counter-evidence.

### 3.2 Each Agent → SOLO Agent

**For forecasting agents (Livermore, CathieWood, RayDalio)**, each MUST return the following for EVERY target in `targets.json`:

| Element | Format | Required |
|---|---|---|
| Latest price | `**当前价格**：XXX.XXX` | YES — missing price = failure |
| Six-scenario probability table | Table with columns: scenario / probability / price range / core logic | YES |
| Confidence level | 🟢/🟡/🔴 with one-sentence rationale | YES |
| Directional summary | Bullish % vs Bearish % | YES |
| Agent-specific analysis section | Per-agent format (see agents_info/) | YES |

**For the valuation anchor (Buffett)**, each MUST return the following for EVERY target in `targets.json`:

| Element | Format | Required |
|---|---|---|
| Latest price | `**当前价格**：XXX.XXX` | YES — missing price = failure |
| Valuation anchor three elements | Table: intrinsic value range / valuation ceiling / valuation floor | YES |
| Deviation signal | 🔴/🟠/⚪/🟢 with deviation percentage | YES |
| Mean-reversion probability | Percentage with one-sentence rationale | YES |
| Valuation constraint advice | Ceiling price + Floor price + one-sentence constraint rationale | YES |
| Agent-specific analysis section | Per-agent format (see agents_info/) | YES |

### 3.3 SOLO Agent → Report

SOLO Agent merges all agent outputs into a single Markdown report. The merge rules are defined in Section 6.

---

## 4. Shared Constraints

These rules are common to ALL agents. Individual agents may add stricter rules in their own prompts, but NONE may relax these.

### 4.1 Probability Allocation Rules

1. Six-scenario probabilities MUST sum to exactly 100%
2. Primary scenario probability MUST be ≥ 30%
3. Bullish direction (①+③+⑤) vs Bearish direction (②+④+⑥) gap MUST be ≥ 15%
4. No three or more scenarios may have identical probabilities
5. Tail risk (⑤+⑥) MUST be differentiated by target volatility:
   - High volatility (tech/growth/small-cap/geopolitical): 12%–18%
   - Medium volatility (blue-chip/index/industry ETF): 8%–12%
   - Low volatility (high-dividend bank/utility/bond ETF): 3%–8%

### 4.2 Price Range Rules

1. Primary scenario MUST have the narrowest price range
2. Six scenarios MUST be directionally ordered (⑤ > ③ > ① > ② > ④ > ⑥ by range center)
3. Adjacent scenario range overlap MUST be ≤ 10% of range width
4. Range boundaries MUST have quantitative anchors (support/resistance, PE bands, volatility)

### 4.3 Confidence Level Rules

1. Every target MUST have a confidence level: 🟢 High / 🟡 Medium / 🟠 Low
2. Confidence MUST match probability allocation:
   - 🟢 High → primary scenario ≥ 40%, direction gap ≥ 20%
   - 🟡 Medium → primary scenario 30%–40%, direction gap ≥ 15%
   - 🟠 Low → primary scenario 30%–35%, direction gap ≥ 15%, MUST append "⚠️High Uncertainty"
3. Confidence MUST match range width:
   - 🟢 High → narrower ranges (multiplier ×0.5)
   - 🟡 Medium → moderate ranges (multiplier ×0.6)
   - 🟠 Low → wider ranges (multiplier ×0.8)

### 4.4 Data Integrity Rules

1. All price data MUST be based on real, latest data — never fabricate or estimate
2. Every judgment MUST have clear evidence — no vague statements
3. Analysis MUST consider macro environment — never discuss targets in isolation
4. A-share/HK analysis MUST consider northbound/southbound capital flows
5. US stock analysis MUST consider Federal Reserve policy and USD trends
6. All risk warnings MUST be specific — no generic "market has risk" disclaimers
7. All time references MUST use HKT (UTC+8) — never CST

---

## 5. Failure Handling Protocol

### 5.1 Agent-Level Failures

| Failure Scenario | Handling Strategy |
|---|---|
| Agent cannot access MCP data source | Agent falls back to WebSearch; marks affected data as "non-realtime" |
| Agent returns incomplete output (missing targets) | SOLO Agent identifies gaps and requests targeted补充 |
| Agent returns no price for a target | SOLO Agent attempts WebSearch; if still unavailable, marks target as "data unavailable" in report |
| Agent times out or produces no output | SOLO Agent proceeds with remaining agents; notes the missing agent's perspective in report |

### 5.2 Structure Validation Failures

| Failure Scenario | Handling Strategy |
|---|---|
| `structure_checker.py` exit code = 1 | Add missing sections (closing chapter, disclaimer), loop back to structure check (max 2 retries) |
| Missing 综合研判与策略建议 section | SOLO Agent generates closing section from agent outputs and appends to report |
| Missing 免责声明 | SOLO Agent appends standard disclaimer footer |
| Report truncation detected | SOLO Agent identifies where report was cut off and regenerates from that point |

### 5.3 Price Validation Failures

| Failure Scenario | Handling Strategy |
|---|---|
| `price_checker.py` exit code = 1 | Fix price issues, loop back to data gathering (max 2 retries) |
| Price deviation > 50% from reference | SOLO Agent re-verifies price via WebSearch before correcting |
| Price = 0 or negative | Mandatory re-fetch; never proceed with zero/negative prices |

### 5.4 Coverage Validation Failures

| Failure Scenario | Handling Strategy |
|---|---|
| `targets_validator.py` exit code = 1 | Identify missing targets, loop back to analysis (max 2 retries) |
| Target exists in report but lacks "当前价格" | Add price from reference_prices.json |
| Target exists in report but lacks six-scenario table | Flag as incomplete; request agent to补充 |

### 5.5 Retry Limits

- Structure validation loop: max 2 retries, then manual intervention required
- Price validation loop: max 2 retries, then manual intervention required
- Coverage validation loop: max 2 retries, then manual intervention required
- Total workflow: if all validation loops exhaust retries, save report with "INCOMPLETE" watermark and list specific failures

---

## 6. SOLO Agent Coordination Rules

### 6.1 Price Cross-Validation

When collecting prices from four agents for the same target:

1. **All agents agree** (within 1% deviation) → use the median value
2. **One agent deviates** (others agree within 1%) → use the majority consensus value; discard outlier
3. **Two vs Two split** → use the value from the agent whose MCP source is most authoritative for that market:
   - A-share prices: prefer china-stock-mcp or akshare-one-mcp
   - HK prices: prefer market-data-fetcher or akshare-one-mcp
   - US prices: prefer financekit or market-data-fetcher
4. **All agents disagree** (spread > 2%) → SOLO Agent MUST verify via WebSearch before selecting
5. **Price missing from all agents** → SOLO Agent MUST search via WebSearch; if still unavailable, mark as "data unavailable"

All prices saved to `reference_prices.json` MUST have three decimal places (e.g., `4113.000`).

### 6.2 Opinion Merging

When four agents (3 forecasters + 1 valuation anchor + SOLO) produce outputs for the same target:

#### Step 1: Probability Merging (3 forecasters only)

Only the three forecasting agents (RayDalio, Livermore, CathieWood) produce six-scenario probability tables. These are merged with weights:

| Agent | Default Weight | Rationale |
|---|---|---|
| RayDalio | 1.25 | Macro framework is the top-down constraint |
| Livermore | 1.0 | Equal weight for market-technical perspective |
| CathieWood | 1.0 | Equal weight for innovation perspective |

Weights are applied to each agent's six-scenario probabilities, then normalized to sum to 100%.

SOLO Agent adds its own supplementary view (weight 0.75) after reviewing all outputs.

#### Step 2: Valuation Constraint Application (Buffett)

Buffett's valuation anchor is applied as a **boundary constraint** on the merged probability table from Step 1:

1. **Ceiling enforcement**: Any bullish scenario (①③⑤) price range upper bound MUST NOT exceed Buffett's valuation ceiling. If it does, truncate to the ceiling price.
2. **Floor enforcement**: Any bearish scenario (②④⑥) price range lower bound MUST NOT fall below Buffett's valuation floor. If it does, truncate to the floor price.
3. **Deviation signal override**: If Buffett's deviation signal is 🔴 (strong compression risk), bullish direction total probability MUST NOT exceed 55%. If 🟢 (strong repair signal), bearish direction total probability MUST NOT exceed 55%.
4. **Mean-reversion adjustment**: If Buffett's mean-reversion probability is ≥ 60%, the direction of mean reversion gets a +5% probability boost (taken from the opposite direction).

#### Step 3: Directional Consensus

After Steps 1-2, determine directional consensus among the 3 forecasters + SOLO:

1. **Directional consensus** (≥3 agents agree on direction) → final direction follows consensus
2. **2 vs 2 split** → final direction follows the side with Buffett's deviation signal support; confidence MUST be downgraded one level (🟢→🟡, 🟡→🟠)
3. **No clear majority** → final direction = net weighted direction; confidence = 🟠 Low

### 6.3 Confidence Aggregation

When three forecasting analysts give different confidence levels for the same target (Buffett does not produce confidence levels — his deviation signal serves as a valuation constraint):

| Agent Confidence Distribution | Final Confidence | Rationale |
|---|---|---|
| All 🟢 or mix of 🟢+🟡 (no 🟠) | 🟢 High | Strong agreement |
| Mix including 🟠 but majority 🟢/🟡 | 🟡 Medium | Some disagreement exists |
| ≥2 agents 🟠 | 🟠 Low | Significant disagreement or uncertainty |
| Directional disagreement > 25% | 🟠 Low | Per report_generation_rules.md |

**Buffett's deviation signal impact on confidence**:
- If Buffett's deviation signal is 🔴 or 🟢 (strong signal), and it aligns with the forecasting majority → confidence UPGRADE one level (🟡→🟢, 🟠→🟡)
- If Buffett's deviation signal contradicts the forecasting majority → confidence DOWNGRADE one level (🟢→🟡, 🟡→🟠)

The one-sentence confidence rationale MUST reflect the **specific tension** for that target (e.g., "7-month decline confirms bearish but extreme low valuation + southbound inflow creates tug-of-war"), NOT generic templates.

### 6.4 Report Assembly Order

SOLO Agent assembles the final report in this order:

1. **风险前置声明** (Risk Disclaimer)
2. **宏观环境与市场基线** — sourced from RayDalio's macro diagnosis
3. **A股走势预判** — per target, with five-agent views and merged scenario table
4. **港股走势预判** — same format
5. **美股走势预判** — same format
6. Each target section contains:
   - `**当前价格**：XXX.XXX` (from reference_prices.json, source NOT displayed)
   - Five-agent core opinion table
   - Merged six-scenario probability table
   - `**偏强方向合计XX% vs 偏弱方向合计YY%** | {🟢/🟡/🟠}{高/中/低}置信`
   - `> {one-sentence confidence rationale}`
7. **综合研判与策略建议** — MANDATORY closing section:
   - Five-agent consensus/divergence table
   - Selected targets (bullish consensus + bearish warnings)
   - Position sizing, asset allocation, catalyst monitoring, stop-loss discipline
   - Scenario-based response plans
8. **免责声明** — MANDATORY footer

**⚠️ Reports missing sections 7-8 are TRUNCATED and will fail `structure_checker.py`.**

---

## 7. Data Flow

```
MCP Servers / WebSearch
        │
        ▼
┌──────────────────────────────────────────┐
│  Phase 1: RayDalio                        │
│  - Diagnoses macro machine state          │
│  - Outputs four-environment matrix        │
│  - Outputs per-target latest price        │
└──────────────────┬───────────────────────┘
                   │ macro framework (constraint)
                   ▼
┌──────────────────────────────────────────┐
│  Phase 2: Livermore / Buffett / CathieWood│
│  - Each independently gathers data        │
│  - Each outputs per-target analysis       │
│  - Each outputs per-target latest price   │
│  - Each outputs six-scenario table        │
└──────────────────┬───────────────────────┘
                   │ all agent outputs
                   ▼
┌──────────────────────────────────────────┐
│  Phase 3: SOLO Agent                      │
│  3a. Cross-validate prices                │
│  3b. Build reference_prices.json          │
│  3c. Merge opinions (weighted)            │
│  3d. Aggregate confidence levels          │
│  3e. Assemble report (with closing sect.) │
│  3f. Run structure_checker.py             │
│  3g. Run price_checker.py                 │
│  3h. Run targets_validator.py             │
│  3i. If validation fails → retry (max 2x) │
└──────────────────┬───────────────────────┘
                   │
                   ▼
        reports/全市场走势预判_YYYYMMDD_HHMMSS_半年.md
```

---

## 8. Boundary with Other Files

| This file (AGENTS.md) | CLAUDE.md | agents_info/*.md | .trae/rules/report_generation_rules.md |
|---|---|---|---|
| Agent relationships, orchestration, coordination | Project knowledge, tech stack, workflow overview | Individual agent prompts (role, philosophy, process, constraints) | Report format requirements and validation gates |
| "How agents collaborate" | "What this project is" | "Who each agent is" | "What the output must look like" |
