"""
参数提取器 — 从用户实验描述中提取设备参数，缺失时回退到 equipment.yaml 默认值

支持的参数规则类型:
  - keyword_inference : 关键词 → 值映射
  - default_value     : 静态默认值
  - conditional_default: 依赖其他参数的动态默认值
  - from_extracted    : 正则从用户输入提取
"""

from __future__ import annotations

import re
from typing import Any


class ParameterExtractor:
    """从实验描述中提取设备参数"""

    def __init__(self, user_input: str):
        self.user_lower = user_input.lower()

    def extract(
        self, parameter_rules: dict, resolved_params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        从用户输入中提取所有参数，缺失的使用默认值

        Args:
            parameter_rules: equipment.yaml 中的 parameter_rules
            resolved_params: 已解析的参数（用于 conditional_default 的依赖查找）

        Returns:
            {param_name: value} 字典
        """
        if not parameter_rules:
            return {}

        resolved = dict(resolved_params or {})
        result: dict[str, Any] = {}

        # 第一遍：处理不依赖其他参数的规则
        for param_name, rule in parameter_rules.items():
            if not isinstance(rule, dict):
                continue
            rule_type = rule.get("type", "")
            if rule_type in ("conditional_default",):
                continue  # 第二遍处理

            value = self._resolve(param_name, rule, resolved)
            resolved[param_name] = value
            result[param_name] = value

        # 第二遍：处理 conditional_default（依赖已解析的参数）
        for param_name, rule in parameter_rules.items():
            if not isinstance(rule, dict):
                continue
            if rule.get("type") != "conditional_default":
                continue
            value = self._resolve(param_name, rule, resolved)
            resolved[param_name] = value
            result[param_name] = value

        return result

    # ---- 规则分发 ----

    def _resolve(
        self, param_name: str, rule: dict, resolved: dict[str, Any]
    ) -> Any:
        rule_type = rule.get("type", "default_value")

        handlers = {
            "keyword_inference": self._handle_keyword_inference,
            "default_value": self._handle_default_value,
            "conditional_default": self._handle_conditional_default,
            "from_extracted": self._handle_from_extracted,
        }

        handler = handlers.get(rule_type)
        if handler:
            return handler(param_name, rule, resolved)
        return rule.get("default", None)

    # ---- 各规则类型处理 ----

    def _handle_keyword_inference(
        self, _name: str, rule: dict, _resolved: dict
    ) -> Any:
        """关键词匹配 → 值"""
        for entry in rule.get("rules", []):
            keywords = entry.get("keywords", [])
            if any(kw.lower() in self.user_lower for kw in keywords):
                return entry["value"]
        return rule.get("default")

    def _handle_default_value(
        self, _name: str, rule: dict, _resolved: dict
    ) -> Any:
        """直接返回默认值"""
        return rule.get("default")

    def _handle_conditional_default(
        self, _name: str, rule: dict, resolved: dict
    ) -> Any:
        """根据已解析参数的值选择默认值"""
        depends_on = rule.get("depends_on", "")
        dep_value = resolved.get(depends_on)

        if dep_value is None:
            return rule.get("default")

        # 支持 rules 列表（如 centrifuge brake）
        for entry in rule.get("rules", []):
            if entry.get("condition") == dep_value:
                return entry.get("value")

        # 支持 defaults 字典（如 centrifuge speed）
        defaults_map = rule.get("defaults", {})
        if dep_value in defaults_map:
            return defaults_map[dep_value]

        return rule.get("fallback", rule.get("default"))

    def _handle_from_extracted(
        self, _name: str, rule: dict, _resolved: dict
    ) -> Any:
        """从用户输入中提取值，缺失时用 fallback"""
        source = rule.get("source", "")
        index = rule.get("index", 0)
        suffix = rule.get("suffix", "")
        fallback = rule.get("fallback")

        handlers = {
            "wavelength": self._extract_wavelengths,
        }
        handler = handlers.get(source)
        if handler:
            values = handler()
            if index < len(values):
                val = values[index]
                return f"{val}{suffix}" if suffix else val

        return fallback

    # ---- 具体提取函数 ----

    def _extract_wavelengths(self) -> list[int]:
        """从用户输入提取波长值，如 450nm, 630 nm → [450, 630]"""
        pattern = re.compile(r"(\d{3,4})\s*nm", re.IGNORECASE)
        matches = pattern.findall(self.user_lower)
        return [int(m) for m in matches]

    # ---- 从用户输入中以文本方式提取（通用模糊匹配） ----

    def extract_text_hints(self, hints: list[str]) -> list[str]:
        """检查用户输入中是否包含指定提示词"""
        return [h for h in hints if h.lower() in self.user_lower]
