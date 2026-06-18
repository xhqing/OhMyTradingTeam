#!/usr/bin/env python3
from __future__ import annotations
"""
price_checker.py — 校验研报中每个标的的当前价格是否合理

用法:
  python price_checker.py <report.md> [--targets <targets.json>] [--ref <reference_prices.json>] [--deviation <百分比>]

功能:
  1. 从 targets.json 提取所有有效标的
  2. 从研报 markdown 中提取每个标的的"当前价格"字段
  3. 检查价格是否存在以下问题:
     - 缺失: 报告中未找到该标的的当前价格
     - 为零: 价格为0或空
     - 基本面异常: 价格低于该市场最低合理阈值
     - 偏差异常: 报告价格与参考价格(reference_prices.json)偏差超过阈值
  4. 输出: 缺失列表、异常列表、通过率统计

退出码:
  0 — 所有标的价格数据完整且合理
  1 — 存在缺失或异常价格

reference_prices.json 格式:
  {
    "000001.SH": 4152.000,
    "00700.HK": 460.000,
    "NVDA": 222.000
  }
  由 SOLO Agent 在生成报告前批量搜索最新价格后生成，价格保留三位小数
"""

import json
import re
import sys
from pathlib import Path


def load_targets(targets_path: str) -> list[dict]:
    with open(targets_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    entries = []
    sections = [
        ("a_shares", ["index_major", "sse_stocks", "sse_etf", "szse_stocks", "szse_etf"]),
        ("hk_shares", ["index_major", "hkex_stocks", "hkex_etf"]),
        ("us_shares", ["index_major", "stocks", "adr", "etf"]),
    ]

    for market, categories in sections:
        market_data = data.get(market, {})
        for category in categories:
            for item in market_data.get(category, []):
                name = item.get("name", "").strip()
                code = item.get("code", "").strip()
                if name and code:
                    entries.append({
                        "name": name,
                        "code": code,
                        "market": market,
                        "category": category,
                    })

    return entries


def load_reference_prices(ref_path: str) -> dict[str, float]:
    with open(ref_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {k: float(v) for k, v in data.items() if v is not None}


def _build_heading_patterns(name: str, code: str) -> list[str]:
    patterns = [rf"###\s*.*?(?<!\d){re.escape(code)}(?!\d).*?\n"]
    code_num = code.split(".")[0] if "." in code else code
    if code_num != code:
        patterns.append(rf"###\s*.*?(?<!\d){re.escape(code_num)}(?!\d).*?\n")
    patterns.append(rf"###\s*.*?{re.escape(name)}(?!\w).*?\n")
    return patterns


def extract_price_from_report(target: dict, report_text: str) -> float | None:
    name = target["name"]
    code = target["code"]

    heading_patterns = _build_heading_patterns(name, code)

    for heading_pat in heading_patterns:
        heading_match = re.search(heading_pat, report_text)
        if not heading_match:
            continue

        start_pos = heading_match.end()
        next_heading = re.search(r"\n###\s", report_text[start_pos:])
        end_pos = start_pos + next_heading.start() if next_heading else len(report_text)
        section_text = report_text[start_pos:end_pos]

        price_match = re.search(
            r"\*\*当前价格\*\*[：:]\s*[约]?\s*([\d,.]+)", section_text
        )
        if price_match:
            price_str = price_match.group(1).replace(",", "")
            try:
                return float(price_str)
            except ValueError:
                continue

    return None


def check_price_sanity(price: float, target: dict) -> list[str]:
    issues = []

    if price <= 0:
        issues.append("价格为0或负数")
        return issues

    market = target["market"]
    code = target["code"]
    name = target["name"]

    if market == "a_shares" and price < 1:
        issues.append(f"A股价格{price}异常低，正常A股价格应≥1元")
    elif market == "hk_shares" and code.endswith(".HK") and price < 1:
        issues.append(f"港股价格{price}异常低，正常港股大盘股价格应≥1港元")

    if market == "hk_shares" and code.endswith(".HK"):
        large_cap_stocks = {
            "00700": 300, "09988": 60, "01810": 15, "01024": 30,
            "09618": 80, "03690": 50, "02899": 10, "00981": 20,
            "01347": 50, "09992": 50, "01088": 20, "03750": 150,
            "01772": 15, "00386": 2, "01788": 1.5, "01378": 5,
            "03968": 25, "00939": 5, "03988": 3, "00005": 40,
            "01801": 30, "02269": 8, "00883": 10, "00857": 4,
            "01398": 4, "01211": 200, "00388": 200, "01299": 50,
            "02628": 10, "02318": 30, "00941": 50, "09999": 100,
            "09888": 60, "02015": 30, "09868": 25, "02020": 50,
            "09660": 3, "01093": 3, "00175": 8, "00992": 6,
            "02382": 30, "09961": 200, "00020": 1, "02800": 15,
            "03033": 4, "800000": 15000, "800700": 3000,
        }
        code_num = code.replace(".HK", "")
        if code_num in large_cap_stocks and price < large_cap_stocks[code_num] * 0.3:
            issues.append(
                f"港股{name}({code})价格{price}远低于合理下限{large_cap_stocks[code_num]*0.3:.0f}港元，"
                f"该标的正常价格应≥{large_cap_stocks[code_num]}港元"
            )

    return issues


def check_price_deviation(
    price: float, target: dict, ref_prices: dict[str, float], deviation_pct: float
) -> list[str]:
    issues = []
    code = target["code"]
    name = target["name"]

    ref_price = ref_prices.get(code)
    if ref_price is None:
        code_variants = []
        if code.endswith(".HK"):
            code_variants.append(code.replace(".HK", ""))
        if code.endswith(".SH") or code.endswith(".SZ"):
            code_variants.append(code.replace(".SH", "").replace(".SZ", ""))
        for variant in code_variants:
            ref_price = ref_prices.get(variant)
            if ref_price is not None:
                break

    if ref_price is not None and ref_price > 0:
        deviation = abs(price - ref_price) / ref_price * 100
        if deviation > deviation_pct:
            direction = "偏高" if price > ref_price else "偏低"
            issues.append(
                f"{name}({code})报告价格{price}与参考价格{ref_price}偏差{deviation:.1f}%（{direction}），"
                f"超过阈值{deviation_pct}%"
            )

    return issues


def validate(
    report_path: str,
    targets_path: str,
    ref_path: str | None,
    deviation_pct: float,
) -> bool:
    targets = load_targets(targets_path)
    report_text = Path(report_path).read_text(encoding="utf-8")

    ref_prices = {}
    if ref_path and Path(ref_path).exists():
        ref_prices = load_reference_prices(ref_path)

    missing_prices = []
    zero_prices = []
    sanity_issues = []
    deviation_issues = []
    valid_prices = []

    for target in targets:
        price = extract_price_from_report(target, report_text)

        if price is None:
            missing_prices.append(target)
            continue

        if price == 0:
            zero_prices.append({**target, "price": price})
            continue

        all_issues = []

        sanity = check_price_sanity(price, target)
        all_issues.extend(sanity)

        if ref_prices:
            dev = check_price_deviation(price, target, ref_prices, deviation_pct)
            all_issues.extend(dev)

        if all_issues:
            if any("偏差" in i for i in all_issues):
                deviation_issues.append({**target, "price": price, "issues": all_issues})
            else:
                sanity_issues.append({**target, "price": price, "issues": all_issues})
        else:
            valid_prices.append({**target, "price": price})

    total = len(targets)
    passed = len(valid_prices)
    failed = len(missing_prices) + len(zero_prices) + len(sanity_issues) + len(deviation_issues)

    print(f"{'='*60}")
    print(f"价格校验报告")
    print(f"{'='*60}")
    print(f"研报文件: {report_path}")
    print(f"标的配置: {targets_path}")
    if ref_path:
        print(f"参考价格: {ref_path}")
    print(f"偏差阈值: {deviation_pct}%")
    print(f"")
    print(f"有效标的总数: {total}")
    print(f"价格通过数: {passed}")
    print(f"价格缺失数: {len(missing_prices)}")
    print(f"价格为零数: {len(zero_prices)}")
    print(f"基本面异常数: {len(sanity_issues)}")
    if ref_prices:
        print(f"偏差异常数: {len(deviation_issues)}")
    print(f"通过率: {passed/total*100:.1f}%")
    print(f"")

    if missing_prices:
        print(f"❌ 价格缺失标的 ({len(missing_prices)}):")
        print(f"{'-'*60}")
        for t in missing_prices:
            print(f"  [{t['market']}/{t['category']}] {t['name']} ({t['code']})")
        print()

    if zero_prices:
        print(f"❌ 价格为零标的 ({len(zero_prices)}):")
        print(f"{'-'*60}")
        for t in zero_prices:
            print(f"  [{t['market']}/{t['category']}] {t['name']} ({t['code']}) — 价格: {t['price']}")
        print()

    if sanity_issues:
        print(f"⚠️ 基本面异常标的 ({len(sanity_issues)}):")
        print(f"{'-'*60}")
        for t in sanity_issues:
            issues_str = "; ".join(t["issues"])
            print(f"  [{t['market']}/{t['category']}] {t['name']} ({t['code']}) — 价格: {t['price']} — {issues_str}")
        print()

    if deviation_issues:
        print(f"⚠️ 偏差异常标的 ({len(deviation_issues)}):")
        print(f"{'-'*60}")
        for t in deviation_issues:
            issues_str = "; ".join(t["issues"])
            print(f"  [{t['market']}/{t['category']}] {t['name']} ({t['code']}) — 价格: {t['price']} — {issues_str}")
        print()

    if not missing_prices and not zero_prices and not sanity_issues and not deviation_issues:
        print(f"✅ 所有标的价格数据完整且合理！")

    print(f"{'='*60}")

    return failed == 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python price_checker.py <report.md> [--targets <targets.json>] [--ref <reference_prices.json>] [--deviation <百分比>]")
        sys.exit(1)

    report_file = sys.argv[1]
    targets_file = "targets.json"
    ref_file = None
    deviation = 50.0

    if "--targets" in sys.argv:
        idx = sys.argv.index("--targets")
        if idx + 1 < len(sys.argv):
            targets_file = sys.argv[idx + 1]

    if "--ref" in sys.argv:
        idx = sys.argv.index("--ref")
        if idx + 1 < len(sys.argv):
            ref_file = sys.argv[idx + 1]

    if "--deviation" in sys.argv:
        idx = sys.argv.index("--deviation")
        if idx + 1 < len(sys.argv):
            deviation = float(sys.argv[idx + 1])

    ok = validate(report_file, targets_file, ref_file, deviation)
    sys.exit(0 if ok else 1)
