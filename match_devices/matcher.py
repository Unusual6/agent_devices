"""
Phase 1 设备匹配模块 — 数据模型 + 关键词匹配引擎

仅依赖 equipment.yaml 的高层关键词（quick/primary/secondary/categories），
不加载 references 详情文档。
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(_PROJECT_ROOT, ".qoder", "skills")


# ============================================================
# 数据模型
# ============================================================

@dataclass
class EquipmentMeta:
    """设备元数据 — Phase 1 匹配阶段仅使用这些高层信息"""

    name: str
    skill_dir: str
    description: str = ""
    quick_keywords: list[str] = field(default_factory=list)
    primary_keywords: list[str] = field(default_factory=list)
    secondary_keywords: list[str] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)
    conflicting_equipment: list[str] = field(default_factory=list)
    typical_experiments: list[str] = field(default_factory=list)


@dataclass
class MatchResult:
    """单个设备的匹配结果"""

    equipment: EquipmentMeta
    score: int
    matched_keywords: dict[str, list[str]]  # {keyword_type: [matched_keywords]}


# ============================================================
# Phase 1: 设备注册表扫描 & 关键词匹配
# ============================================================

class EquipmentMatcher:
    """Phase 1 匹配器：仅用 equipment.yaml 的高层关键词，不触碰 references 详情"""

    # 打分权重
    SCORE_QUICK = 4       # quick_keywords — 最高信度快速筛选
    SCORE_PRIMARY = 3     # primary_keywords
    SCORE_CATEGORY = 2    # categories
    SCORE_SECONDARY = 1   # secondary_keywords

    MIN_SCORE_THRESHOLD = 2  # 低于此分数的设备直接过滤

    # 格式化常量
    _SEP = chr(0x2500) * 55  # ───

    def __init__(self, skills_dir: str | None = None):
        if skills_dir is None:
            skills_dir = SKILLS_DIR
        self.skills_dir = Path(skills_dir).resolve()
        self.registry: dict[str, EquipmentMeta] = {}
        self._load_registry()

    # ---- 注册表加载（仅 equipment.yaml） ----

    def _load_registry(self) -> None:
        """扫描 skills 目录，只解析 equipment.yaml 获取高层元数据"""
        if not self.skills_dir.exists():
            print(f"\u26a0\ufe0f Skills 目录不存在: {self.skills_dir}")
            return

        for item in sorted(self.skills_dir.iterdir()):
            if not item.is_dir() or item.name.startswith("."):
                continue

            yaml_path = item / "equipment.yaml"
            skill_md = item / "SKILL.md"
            if not yaml_path.exists():
                continue

            meta = self._parse_equipment(item.name, str(item), yaml_path, skill_md)
            if meta:
                self.registry[meta.name] = meta

        print(f"\U0001f4cb 已加载 {len(self.registry)} 个设备注册项（仅高层元数据）:")
        for name, meta in self.registry.items():
            kw_count = (
                len(meta.quick_keywords)
                + len(meta.primary_keywords)
                + len(meta.secondary_keywords)
            )
            print(f"   \u2022 {name}: {meta.description[:45]}... ({kw_count} 关键词)")

    @staticmethod
    def _parse_equipment(
        dir_name: str, skill_dir: str, yaml_path: Path, skill_md_path: Path
    ) -> Optional[EquipmentMeta]:
        """解析 equipment.yaml，并从 SKILL.md frontmatter 补充 description"""
        try:
            with open(yaml_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}
        except Exception as exc:
            print(f"\u26a0\ufe0f 无法解析 {yaml_path}: {exc}")
            return None

        name = data.get("name", dir_name)
        description = data.get("description", "")

        # 如果 equipment.yaml 没有 description，从 SKILL.md frontmatter 补充
        if not description and skill_md_path.exists():
            fm_desc = EquipmentMatcher._parse_frontmatter_description(skill_md_path)
            if fm_desc:
                description = fm_desc

        return EquipmentMeta(
            name=name,
            skill_dir=skill_dir,
            description=description,
            quick_keywords=data.get("quick_keywords", []),
            primary_keywords=data.get("primary_keywords", []),
            secondary_keywords=data.get("secondary_keywords", []),
            categories=data.get("categories", []),
            conflicting_equipment=data.get("conflicting_equipment", []),
            typical_experiments=data.get("typical_experiments", []),
        )

    @staticmethod
    def _parse_frontmatter_description(md_path: Path) -> str:
        """从 SKILL.md YAML frontmatter 提取 description"""
        try:
            with open(md_path, "r", encoding="utf-8") as f:
                content = f.read()
            m = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
            if m:
                fm = yaml.safe_load(m.group(1)) or {}
                return fm.get("description", "")
        except Exception:
            pass
        return ""

    # ---- 匹配逻辑 ----

    def match(
        self,
        user_input: str,
        top_k: int = 5,
        min_score: int | None = None,
    ) -> list[MatchResult]:
        """
        Phase 1 快速关键词匹配

        Args:
            user_input:  用户实验描述
            top_k:       返回前 k 个结果
            min_score:   最低分数阈值（默认 MIN_SCORE_THRESHOLD）

        Returns:
            按分数降序排列的 MatchResult 列表
        """
        if min_score is None:
            min_score = self.MIN_SCORE_THRESHOLD

        user_lower = user_input.lower()
        results: list[MatchResult] = []

        for _name, meta in self.registry.items():
            matched: dict[str, list[str]] = {
                "quick": [],
                "primary": [],
                "category": [],
                "secondary": [],
            }
            score = 0

            for kw in meta.quick_keywords:
                if kw.lower() in user_lower:
                    matched["quick"].append(kw)
                    score += self.SCORE_QUICK

            for kw in meta.primary_keywords:
                if kw.lower() in user_lower:
                    matched["primary"].append(kw)
                    score += self.SCORE_PRIMARY

            for cat in meta.categories:
                if cat.lower() in user_lower:
                    matched["category"].append(cat)
                    score += self.SCORE_CATEGORY

            for kw in meta.secondary_keywords:
                if kw.lower() in user_lower:
                    matched["secondary"].append(kw)
                    score += self.SCORE_SECONDARY

            if score >= min_score:
                results.append(
                    MatchResult(equipment=meta, score=score, matched_keywords=matched)
                )

        results.sort(key=lambda r: r.score, reverse=True)
        results = self._disambiguate(results, user_lower)
        return results[:top_k]

    def _disambiguate(
        self, results: list[MatchResult], user_lower: str
    ) -> list[MatchResult]:
        """
        消歧处理：当存在 conflicting_equipment 的设备同时匹配时，
        根据消歧关键词给更匹配的设备加分

        例: microplate-reader vs spectrophotometer
            "96孔板/ELISA" → microplate-reader 加分
            "Nanodrop/比色皿" → spectrophotometer 加分
        """
        if len(results) <= 1:
            return results

        DISAMBIGUATION_KW: dict[str, list[str]] = {
            "microplate-reader": [
                "96孔板", "384孔板", "酶标板", "elisa", "mtt", "cck-8",
            ],
            "spectrophotometer": [
                "nanodrop", "比色皿", "1μl", "2μl", "微量",
            ],
        }

        for r in results:
            for conflict_name in r.equipment.conflicting_equipment:
                other = next(
                    (x for x in results if x.equipment.name == conflict_name), None
                )
                if other is None:
                    continue

                bonus_a = sum(
                    3 for kw in DISAMBIGUATION_KW.get(r.equipment.name, [])
                    if kw.lower() in user_lower
                )
                bonus_b = sum(
                    3 for kw in DISAMBIGUATION_KW.get(other.equipment.name, [])
                    if kw.lower() in user_lower
                )

                if bonus_a > bonus_b:
                    r.score += bonus_a
                elif bonus_b > bonus_a:
                    other.score += bonus_b

        results.sort(key=lambda r: r.score, reverse=True)
        return results

    # ---- 输出格式化 ----

    def format_results(self, results: list[MatchResult]) -> str:
        """将匹配结果格式化为可读文本"""
        if not results:
            return (
                "\u274c 未匹配到任何设备。\n\n"
                "请尝试更具体的实验描述，例如：\n"
                '  \u2022 "做ELISA检测IL-6"\n'
                '  \u2022 "PCR扩增目的基因"\n'
                '  \u2022 "离心取上清"\n'
                '  \u2022 "Nanodrop测DNA浓度"\n'
            )

        SEP = self._SEP
        lines = [
            "\U0001f52c 实验设备识别结果\n",
            f"检测到 {len(results)} 个可能的设备匹配：\n",
        ]

        for i, r in enumerate(results, 1):
            meta = r.equipment
            lines.append(SEP)
            lines.append(f"  #{i}  {meta.name}")
            lines.append(f"     描述: {meta.description}")
            lines.append(f"     匹配分数: {r.score}")

            if r.matched_keywords.get("quick"):
                lines.append(
                    f"     \u2714 快速关键词: {', '.join(r.matched_keywords['quick'])}"
                )
            if r.matched_keywords.get("primary"):
                lines.append(
                    f"     \u2714 主关键词: {', '.join(r.matched_keywords['primary'])}"
                )
            if r.matched_keywords.get("category"):
                lines.append(
                    f"     \u2714 类别: {', '.join(r.matched_keywords['category'])}"
                )
            if r.matched_keywords.get("secondary"):
                lines.append(
                    f"     \u2714 辅助关键词: {', '.join(r.matched_keywords['secondary'])}"
                )

            if meta.typical_experiments:
                lines.append(f"     典型实验: {', '.join(meta.typical_experiments)}")

        lines.append(f"\n{SEP}")

        # 冲突提示
        conflicting = [r for r in results if r.equipment.conflicting_equipment]
        if len(conflicting) > 1:
            lines.append("\n\u26a0\ufe0f 注意: 以下设备存在冲突关系，已自动消歧：")
            for c in conflicting:
                lines.append(
                    f"   \u2022 {c.equipment.name} \u2194 "
                    f"{', '.join(c.equipment.conflicting_equipment)}"
                )

        return "\n".join(lines)
