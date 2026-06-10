"""
Phase 2 详情加载模块 — 匹配成功后的按需加载

加载 SKILL.md、references/parameters.md、references/protocols.md、
references/parsing-rules.md 等详细文档。
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml

try:
    from .parameter_extractor import ParameterExtractor
except ImportError:
    from parameter_extractor import ParameterExtractor  # 兼容直接执行 main.py

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.path.join(_PROJECT_ROOT, ".qoder", "skills")
skill_path = SKILLS_DIR  # 兼容旧引用

# ============================================================
# 数据模型
# ============================================================

@dataclass
class EquipmentDetail:
    """设备详细信息 — Phase 2 匹配成功后才加载"""

    name: str
    skill_md: str = ""
    skill_frontmatter: dict = field(default_factory=dict)
    parameters_md: str = ""
    protocols_md: str = ""
    parsing_rules_md: str = ""
    equipment_yaml: dict = field(default_factory=dict)


# ============================================================
# Phase 2: 详情加载器
# ============================================================

class DetailLoader:
    """Phase 2 详情加载器：匹配成功后按需加载 SKILL.md + references 文档"""

    def __init__(self, skills_dir: str | None = None):
        if skills_dir is None:
            skills_dir = SKILLS_DIR
        self.skills_dir = Path(skills_dir).resolve()

    def load(self, equipment_name: str) -> Optional[EquipmentDetail]:
        """加载单个设备的完整详情"""
        skill_dir = self.skills_dir / equipment_name
        if not skill_dir.exists():
            print(f"\u26a0\ufe0f 设备目录不存在: {skill_dir}")
            return None

        skill_md_path = skill_dir / "SKILL.md"
        if not skill_md_path.exists():
            print(f"\u26a0\ufe0f SKILL.md 不存在: {skill_md_path}")
            return None

        with open(skill_md_path, "r", encoding="utf-8") as f:
            skill_md = f.read()

        frontmatter = self._parse_frontmatter(skill_md)
        detail = EquipmentDetail(
            name=equipment_name,
            skill_md=skill_md,
            skill_frontmatter=frontmatter,
        )

        refs_dir = skill_dir / "references"
        detail.parameters_md = self._read_file_safe(refs_dir / "parameters.md")
        detail.protocols_md = self._read_file_safe(refs_dir / "protocols.md")
        detail.parsing_rules_md = self._read_file_safe(refs_dir / "parsing-rules.md")

        yaml_path = skill_dir / "equipment.yaml"
        if yaml_path.exists():
            try:
                with open(yaml_path, "r", encoding="utf-8") as f:
                    detail.equipment_yaml = yaml.safe_load(f) or {}
            except Exception:
                pass

        return detail

    def extract_params(self, user_input: str, detail: EquipmentDetail) -> dict:
        """从用户输入提取设备参数，缺失时回退到 equipment.yaml 默认值"""
        rules = detail.equipment_yaml.get("parameter_rules", {})
        if not rules:
            return {}
        extractor = ParameterExtractor(user_input)
        return extractor.extract(rules)

    def load_all_matched(
        self, matched_names: list[str]
    ) -> dict[str, EquipmentDetail]:
        """批量加载多个匹配设备的详情"""
        details: dict[str, EquipmentDetail] = {}
        for name in matched_names:
            d = self.load(name)
            if d:
                details[name] = d
        return details

    def format_detail(
        self, detail: EquipmentDetail,
        verbose: bool = False,
        params: dict | None = None,
    ) -> str:
        """格式化设备详情，可选附带提取的参数"""
        fm = detail.skill_frontmatter
        EQ = "=" * 60
        lines = [
            f"\n{EQ}",
            f"\U0001f4d6 设备详情: {detail.name}",
            f"{EQ}",
            "",
            f"名称: {fm.get('name', detail.name)}",
            f"描述: {fm.get('description', '无')}",
        ]

        if detail.equipment_yaml:
            yd = detail.equipment_yaml
            lines.append(
                f"典型实验: {', '.join(yd.get('typical_experiments', []))}"
            )
            lines.append(f"类别: {', '.join(yd.get('categories', []))}")

        # 展示提取的参数
        if params:
            lines.append(f"\n\U0001f4cb 实验参数:")
            for k, v in params.items():
                if isinstance(v, dict):
                    v_str = ", ".join(f"{kk}={vv}" for kk, vv in v.items())
                else:
                    v_str = str(v)
                lines.append(f"   {k}: {v_str}")

        CHECK = "\u2705 已加载"
        CROSS = "\u274c 未找到"
        lines.append("\n\U0001f4c4 参考文档状态:")
        for label, content in [
            ("SKILL.md", detail.skill_md),
            ("parameters.md", detail.parameters_md),
            ("protocols.md", detail.protocols_md),
            ("parsing-rules.md", detail.parsing_rules_md),
        ]:
            lines.append(
                f"   {label}: {CHECK if content else CROSS} "
                f"({len(content)} 字符)"
            )

        if verbose and detail.skill_md:
            body = re.sub(
                r"^---\s*\n.*?\n---\s*\n",
                "",
                detail.skill_md,
                flags=re.DOTALL,
            )
            preview = body[:400].strip()
            lines.append(f"\n\U0001f4dd SKILL.md 预览 ({len(body)} 字符总数):")
            lines.append(chr(0x2500) * 40)
            lines.append(preview)
            if len(body) > 400:
                lines.append("\n... (完整内容已加载，可通过编程接口获取)")

        return "\n".join(lines)

    # ---- 内部工具 ----

    @staticmethod
    def _parse_frontmatter(content: str) -> dict:
        m = re.match(r"^---\s*\n(.*?)\n---", content, re.DOTALL)
        if m:
            try:
                return yaml.safe_load(m.group(1)) or {}
            except Exception:
                pass
        return {}

    @staticmethod
    def _read_file_safe(path: Path) -> str:
        if path.exists():
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return f.read()
            except Exception:
                pass
        return ""
