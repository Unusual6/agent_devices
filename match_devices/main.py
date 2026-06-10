#!/usr/bin/env python3
"""
实验设备匹配器 (Equipment Matcher) — CLI 入口

两阶段设备匹配引擎：
  Phase 1（快速匹配）: 仅基于 equipment.yaml 的高层关键词打分 → matcher.py
  Phase 2（详情加载）: 匹配成功后再加载 SKILL.md + references 文档 → detail_loader.py

用法:
  python equipment_matcher.py "用户实验描述"
  python equipment_matcher.py --detail "用户实验描述"
  python equipment_matcher.py --interactive
  python equipment_matcher.py --list
"""

from __future__ import annotations

import sys

# 对外统一导出（兼容旧 import 路径）
from matcher import EquipmentMatcher, EquipmentMeta, MatchResult  # noqa: F401
from detail_loader import DetailLoader, EquipmentDetail  # noqa: F401


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="实验设备匹配器 — 两阶段设备匹配引擎",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
        示例:
        python main.py "做ELISA检测IL-6浓度"
        python main.py --detail "离心取上清后做BCA蛋白定量"
        python main.py --interactive
        python main.py --list
        python main.py -d -v "qPCR检测基因表达，SYBR Green"
                """,
    )
    parser.add_argument(
        "description", nargs="?", help="用户实验描述"
    )
    parser.add_argument(
        "--detail", "-d", action="store_true", default=True,
        help="Phase 2: 匹配成功后加载设备详情",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="显示详细信息（包括 SKILL.md 内容预览）",
    )
    parser.add_argument(
        "--interactive", "-i", action="store_true",
        help="交互模式",
    )
    parser.add_argument(
        "--list", "-l", action="store_true",
        help="列出所有已注册设备",
    )
    parser.add_argument(
        "--top-k", "-k", type=int, default=5,
        help="返回前 k 个匹配结果 (默认: 5)",
    )
    parser.add_argument(
        "--skills-dir", type=str, default='/home/jpf/WS/mcp/.qoder/skills',
        help="Skills 目录路径",
    )

    args = parser.parse_args()

    matcher = EquipmentMatcher(skills_dir=args.skills_dir)

    if args.list:
        _cmd_list(matcher)
        return

    if args.interactive:
        _cmd_interactive(matcher, load_detail=args.detail, verbose=args.verbose)
        return

    if not args.description:
        parser.print_help()
        print("\n\u274c 请提供实验描述，或使用 --interactive 进入交互模式")
        sys.exit(1)

    _cmd_single_match(
        matcher,
        args.description,
        load_detail=args.detail,
        verbose=args.verbose,
        top_k=args.top_k,
    )


# ---- CLI 子命令 ----

def _cmd_list(matcher: EquipmentMatcher) -> None:
    """列出所有已注册设备"""
    print("\n\U0001f4cb 已注册设备列表:\n")
    for name, meta in matcher.registry.items():
        print(f"  \U0001f3f7\ufe0f  {name}")
        print(f"     描述: {meta.description}")
        print(f"     快速关键词: {', '.join(meta.quick_keywords)}")
        preview = ", ".join(meta.primary_keywords[:6])
        print(f"     主关键词: {preview}...")
        print(f"     典型实验: {', '.join(meta.typical_experiments)}")
        print()


def _cmd_single_match(
    matcher: EquipmentMatcher,
    description: str,
    load_detail: bool = False,
    verbose: bool = False,
    top_k: int = 5,
) -> list[MatchResult]:
    """执行单次匹配并可选加载所有匹配设备详情"""
    print(f'\n\U0001f50d 用户输入: "{description}"\n')

    results = matcher.match(description, top_k=top_k)
    print(matcher.format_results(results))

    if not results:
        return []

    if load_detail:
        loader = DetailLoader(skills_dir=str(matcher.skills_dir))
        matched_names = [r.equipment.name for r in results]
        print(
            f"\n\U0001f504 Phase 2: 正在加载 {len(matched_names)} 个匹配设备的详细信息..."
        )
        details = loader.load_all_matched(matched_names)
        for _name, detail in details.items():
            params = loader.extract_params(description, detail)
            print(loader.format_detail(detail, verbose=verbose, params=params))

    return results


def _cmd_interactive(
    matcher: EquipmentMatcher,
    load_detail: bool = False,
    verbose: bool = False,
) -> None:
    """交互模式"""
    loader = DetailLoader(skills_dir=str(matcher.skills_dir)) if load_detail else None

    print("\n\U0001f504 实验设备匹配器 - 交互模式")
    print("输入实验描述进行设备匹配，输入 quit/exit 退出\n")

    while True:
        try:
            user_input = input("\U0001f9ea 实验描述> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\U0001f44b 再见!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "q"):
            print("\U0001f44b 再见!")
            break

        results = matcher.match(user_input)
        print("\n" + matcher.format_results(results))

        if not results or not load_detail:
            print()
            continue

        choice = (
            input(f"\n\U0001f4d6 加载全部 {len(results)} 个匹配设备详情? (y/n, 默认 n): ")
            .strip()
            .lower()
        )
        if choice == "y":
            matched_names = [r.equipment.name for r in results]
            details = loader.load_all_matched(matched_names)  # type: ignore[union-attr]
            for _name, detail in details.items():
                params = loader.extract_params(user_input, detail)
                print(loader.format_detail(detail, verbose=verbose, params=params))
        print()


if __name__ == "__main__":
    main()
