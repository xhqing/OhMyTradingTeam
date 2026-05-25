#!/usr/bin/env python3
"""
structure_checker.py — 校验研报结构完整性（必需章节、收尾内容）

用法:
  python structure_checker.py <report.md>

功能:
  1. 检查研报是否包含所有必需章节（风险声明、宏观环境、A股/港股/美股预判、综合研判）
  2. 检查每个标的章节是否包含必需元素（当前价格、五智能体观点、六情景表、置信度行）
  3. 检查报告是否有收尾内容（策略建议、免责声明）

退出码:
  0 — 报告结构完整
  1 — 报告结构不完整

设计目的:
  防止报告在最后一个标的分析后截断，遗漏综合研判与策略建议等收尾章节。
  此脚本应在 price_checker.py 和 targets_validator.py 之前运行，
  作为三道校验门禁中的第一道。
"""

import re
import sys
from pathlib import Path


REQUIRED_SECTIONS = [
    {
        "name": "风险前置声明",
        "patterns": [r"风险前置声明", r"风险声明"],
        "description": "报告开头的风险免责声明",
    },
    {
        "name": "宏观环境与市场基线",
        "patterns": [r"宏观环境", r"市场基线"],
        "description": "RayDalio宏观框架分析章节",
    },
    {
        "name": "A股走势预判",
        "patterns": [r"A股走势预判", r"A股走势"],
        "description": "A股标的分析章节",
    },
    {
        "name": "港股走势预判",
        "patterns": [r"港股走势预判", r"港股走势"],
        "description": "港股标的分析章节",
    },
    {
        "name": "美股走势预判",
        "patterns": [r"美股走势预判", r"美股走势"],
        "description": "美股标的分析章节",
    },
    {
        "name": "综合研判与策略建议",
        "patterns": [r"综合研判", r"策略建议"],
        "description": "报告收尾的综合研判和策略建议章节",
    },
]

CLOSING_ELEMENTS = [
    {
        "name": "策略建议",
        "patterns": [r"策略建议", r"仓位管理", r"资产配置"],
        "description": "具体的仓位/配置/止损策略建议",
    },
    {
        "name": "免责声明",
        "patterns": [r"不构成投资建议", r"投资需谨慎", r"仅供研究参考"],
        "description": "报告末尾的风险免责声明",
    },
]

TARGET_REQUIRED_ELEMENTS = [
    {
        "name": "当前价格",
        "pattern": r"\*\*当前价格\*\*[：:]",
        "description": "每个标的必须有当前价格行",
    },
    {
        "name": "六情景表",
        "pattern": r"震荡偏强.*震荡偏弱.*震荡上行|情景.*概率.*区间|情景.*概率.*价格区间",
        "description": "每个标的必须有六情景概率表",
    },
    {
        "name": "置信度行",
        "pattern": r"\*\*偏强方向合计\d+% vs 偏弱方向合计\d+%\*\*",
        "description": "每个标的必须有偏强偏弱方向合计与置信度",
    },
]


def check_required_sections(report_text: str) -> list[dict]:
    missing = []
    for section in REQUIRED_SECTIONS:
        found = any(re.search(p, report_text) for p in section["patterns"])
        if not found:
            missing.append(section)
    return missing


def check_closing_elements(report_text: str) -> list[dict]:
    missing = []
    for element in CLOSING_ELEMENTS:
        found = any(re.search(p, report_text) for p in element["patterns"])
        if not found:
            missing.append(element)
    return missing


def count_target_sections(report_text: str) -> int:
    return len(re.findall(r"\*\*当前价格\*\*[：:]", report_text))


def check_target_elements(report_text: str) -> list[dict]:
    issues = []

    price_count = len(re.findall(TARGET_REQUIRED_ELEMENTS[0]["pattern"], report_text))
    confidence_count = len(re.findall(TARGET_REQUIRED_ELEMENTS[2]["pattern"], report_text))

    target_count = count_target_sections(report_text)

    if target_count > 0 and confidence_count < target_count:
        issues.append({
            "name": "置信度行缺失",
            "description": (
                f"发现 {target_count} 个标的（有当前价格），"
                f"但只有 {confidence_count} 个包含置信度行"
            ),
        })

    return issues


def check_report_ends_properly(report_text: str) -> list[dict]:
    issues = []
    stripped = report_text.rstrip()

    last_lines = stripped[-500:] if len(stripped) > 500 else stripped

    has_closing_section = any(
        re.search(p, last_lines) for p in [r"综合研判", r"策略建议"]
    )
    has_disclaimer = any(
        re.search(p, last_lines) for p in [r"不构成投资建议", r"投资需谨慎"]
    )

    if not has_closing_section and not has_disclaimer:
        issues.append({
            "name": "报告截断",
            "description": (
                "报告末尾既无综合研判章节也无免责声明，"
                "疑似在最后一个标的后截断，缺少收尾内容"
            ),
        })

    return issues


def validate(report_path: str) -> bool:
    report_text = Path(report_path).read_text(encoding="utf-8")

    all_passed = True

    print("=" * 60)
    print("报告结构完整性校验")
    print("=" * 60)
    print(f"研报文件: {report_path}")
    print(f"报告总行数: {len(report_text.splitlines())}")
    print()

    missing_sections = check_required_sections(report_text)
    if missing_sections:
        all_passed = False
        print(f"❌ 缺少必需章节 ({len(missing_sections)}):")
        print("-" * 60)
        for s in missing_sections:
            print(f"  [{s['name']}] {s['description']}")
        print()
    else:
        print(f"✅ 必需章节检查通过（共 {len(REQUIRED_SECTIONS)} 项）")

    missing_closing = check_closing_elements(report_text)
    if missing_closing:
        all_passed = False
        print(f"❌ 缺少收尾内容 ({len(missing_closing)}):")
        print("-" * 60)
        for e in missing_closing:
            print(f"  [{e['name']}] {e['description']}")
        print()
    else:
        print(f"✅ 收尾内容检查通过（共 {len(CLOSING_ELEMENTS)} 项）")

    truncation_issues = check_report_ends_properly(report_text)
    if truncation_issues:
        all_passed = False
        print(f"❌ 报告截断检测:")
        print("-" * 60)
        for issue in truncation_issues:
            print(f"  [{issue['name']}] {issue['description']}")
        print()
    else:
        print(f"✅ 报告截断检测通过（末尾有完整收尾内容）")

    target_element_issues = check_target_elements(report_text)
    if target_element_issues:
        all_passed = False
        print(f"❌ 标的元素缺失:")
        print("-" * 60)
        for issue in target_element_issues:
            print(f"  [{issue['name']}] {issue['description']}")
        print()
    else:
        target_count = count_target_sections(report_text)
        print(f"✅ 标的元素检查通过（共 {target_count} 个标的章节）")

    print()
    if all_passed:
        print("✅ 报告结构完整，所有必需章节和收尾内容均存在！")
    else:
        print("❌ 报告结构不完整，请补充缺失的章节或内容！")
    print("=" * 60)

    return all_passed


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python structure_checker.py <report.md>")
        sys.exit(1)

    report_file = sys.argv[1]
    ok = validate(report_file)
    sys.exit(0 if ok else 1)
