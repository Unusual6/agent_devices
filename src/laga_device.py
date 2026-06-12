"""LangGraph workflow for experiment device dispatch.

Hybrid matching: rule-based keyword scoring → LLM validation → Human-in-the-loop.
Prevents hallucination by limiting LLM choices to devices registered in .qoder/skills/.

Flow:
  1. Agent_node:        rule-based keyword matching → LLM validation (constrained pool)
  2. human_confirm_node: HITL — confirm or modify matched devices + params (y/n/corrections)
  3. run_device:        generic device execution

Key features:
  - Phase 1: EquipmentMatcher keyword scoring — fast, deterministic, zero hallucination
  - Phase 2: LLM validates/corrects rule matches — device pool injected into prompt
  - Human-in-the-loop: confirm (y) / reject (n) / modify devices + params
  - Device names validated against registry before acceptance (anti-hallucination)
  - Parameters auto-extracted via ParameterExtractor (rule-based, not LLM)
  - New devices auto-discovered from .qoder/skills/
"""

import sys, os, importlib.util
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

_SKILLS_DIR = os.path.join(_PROJECT_ROOT, ".qoder", "skills")

from typing import Annotated, Optional, Dict, Literal, Any, List
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END, START
from langgraph.graph.message import add_messages
from langgraph.types import interrupt
import time, json, uuid
from langchain_openai import ChatOpenAI
from langchain_core.messages import AnyMessage, AIMessage, SystemMessage, HumanMessage

from src.utils import JSONParseError, parse_json_from_response
from match_devices.matcher import EquipmentMatcher
from match_devices.detail_loader import DetailLoader

# --- LLM (Phase 2 fallback only — constrained to device pool) ---
LLM = ChatOpenAI(
    model=os.getenv("XDL_LLM_MODEL"),
    api_key=os.getenv("XDL_LLM_API_KEY"),
    openai_api_base=os.getenv("XDL_LLM_API_BASE"),
    temperature=0.1,
)

# --- Rule-based matcher + detail loader (Phase 1) ---
_matcher = EquipmentMatcher()
_loader = DetailLoader(skills_dir=str(_matcher.skills_dir))

# Dynamic node name for the generic device runner
RUN_DEVICE_NODE = "run_device"


# ====================== State ======================
class ProgramState(BaseModel):
    """Workflow state: stores experiment plan, equipment routing, and results."""

    # Conversation
    messages: Annotated[list[AnyMessage], add_messages]

    # Intent & routing
    intent: Literal["start", "not_start"] = None
    equipment_names: List[str] = Field(
        default_factory=list,
        description="Identified equipment skill names in workflow order",
    )
    experiment_plan: Optional[str] = Field(
        default=None, description="Serialized ExperimentPlan JSON"
    )
    all_params: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Per-device extracted params (keyed by equipment name)",
    )
    all_results: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Per-device execution results (keyed by equipment name)",
    )
    # Human-in-the-loop
    human_confirmed: bool = Field(
        default=False, description="Human has confirmed the device/param plan"
    )

    # Device connection
    connected: bool = False

    # Session
    thread_id: Optional[str] = None
    start_from_configurable: Optional[bool] = Field(
        default=False, description="Started via configurable"
    )

    # Logging
    error_message: Optional[str] = Field(default=None, description="Error info")
    created_at: Optional[int] = Field(default=None, description="Experiment start time (ms)")
    finished_at: Optional[int] = Field(default=None, description="Experiment end time (ms)")
    ai4s_request_id: Optional[str] = Field(default=None, description="Request ID")


# ====================== Nodes ======================

# --- Helper: 构建 LLM 设备池文本 ---

def _build_device_pool_text(registry: dict) -> str:
    """将 EquipmentMatcher.registry 格式化为 LLM prompt 可用的设备列表。"""
    lines: list[str] = []
    for name, meta in registry.items():
        lines.append(f"- **{name}**: {meta.description}")
        if meta.typical_experiments:
            lines.append(f"  典型实验: {', '.join(meta.typical_experiments)}")
        kw_preview = meta.primary_keywords[:6]
        if kw_preview:
            lines.append(f"  关键词: {', '.join(kw_preview)}")
    return "\n".join(lines)


def _validate_equipment_names(names: list[str], registry: dict) -> list[str]:
    """过滤 LLM 输出，只保留在 registry 中存在的设备名 — 防止幻觉。"""
    return [n for n in names if n in registry]


def _build_validation_prompt(rule_names: list[str], device_pool: str, user_input: str) -> str:
    """构建「规则校验」模式的 LLM prompt：让 LLM 判断规则匹配是否合理。"""
    rule_list = "\n".join(f"  - {n}" for n in rule_names)
    return f"""你是实验设备匹配验证器。你必须**仅从以下设备池**中选择，绝对不要编造或猜测设备名称。

## 用户输入
{user_input}

## 规则系统匹配结果（待校验）
{rule_list}

## 完整设备池（仅限以下设备）
{device_pool}

## 任务
判断规则系统的匹配是否合理。
- 如果匹配正确 → rule_match_valid=true，equipment_names 保持规则结果
- 如果部分错误（多选了、漏选了、选错了） → rule_match_valid=false，equipment_names 更正为正确结果
- equipment_names 只能填上面设备池中列出的设备名，不要编造
- 如果用户输入完全不涉及实验 → rule_match_valid=false，equipment_names=[]

## 输出（纯 JSON，不要包含其他文字）
{{"rule_match_valid":true|false,"equipment_names":["设备名",...],"reason":"一句中文判断理由"}}
"""


def _build_selection_prompt(device_pool: str, user_input: str) -> str:
    """构建「设备选取」模式的 LLM prompt：规则未匹配时让 LLM 从池中选。"""
    return f"""你是实验设备意图解析器。你必须**仅从以下设备池**中选择，绝对不要编造或猜测设备名称。

## 用户输入
{user_input}

## 可用设备池（仅限以下设备）
{device_pool}

## 任务
- 用户输入涉及上述设备的实验 → equipment_names 从池中选
- 用户输入不涉及实验（闲聊、问询） → equipment_names=[]
- equipment_names 只能填上面设备池中列出的设备名，不要编造
- 匹配不到任何设备 → equipment_names=[]

## 输出（纯 JSON，不要包含其他文字）
{{"equipment_names":["设备名",...],"reason":"一句中文理由"}}
"""


def _populate_params_and_plan(
    state: ProgramState, user_input: str, equipment_names: list[str], match_method: str
) -> None:
    """根据最终设备列表提取参数并填充 experiment_plan。"""
    state.intent = "start"
    state.equipment_names = equipment_names

    details = _loader.load_all_matched(equipment_names)
    all_params: dict[str, dict] = {}
    for name, detail in details.items():
        params = _loader.extract_params(user_input, detail)
        params['examId'] = state.thread_id
        if params:
            all_params[name] = params
    state.all_params = all_params

    state.experiment_plan = json.dumps({
        "raw_input": user_input,
        "match_method": match_method,
        "equipment_names": equipment_names,
        "all_params": all_params,
    }, ensure_ascii=False)


# --- Human-in-the-loop: 确认/修改设备与参数 ---

# 展示用的分隔线常量
_HL = chr(0x2500) * 60


def _format_confirm_display(state: ProgramState) -> str:
    """格式化人工确认界面：展示匹配到的设备及参数。"""
    plan = json.loads(state.experiment_plan) if state.experiment_plan else {}
    match_method = plan.get("match_method", "unknown")
    all_params = state.all_params

    method_label = {
        "rule_validated": "规则匹配 + LLM 确认",
        "llm_corrected": "规则匹配 → LLM 纠正",
        "llm_selected": "LLM 从池中选取",
    }.get(match_method, match_method)

    lines = [
        f"\n{_HL}",
        "\U0001f916 实验设备匹配结果（待人工确认）",
        f"{_HL}",
        f"匹配方式: {method_label}",
        "",
    ]

    for i, name in enumerate(state.equipment_names, 1):
        meta = _matcher.registry.get(name)
        desc = meta.description if meta else name
        lines.append(f"  [{i}] {name} — {desc}")
        params = all_params.get(name, {})
        if params:
            param_str = ", ".join(f"{k}={v}" for k, v in params.items())
            lines.append(f"      参数: {param_str}")
        else:
            lines.append(f"      参数: (使用默认值)")
        lines.append("")

    lines.append(_HL)
    lines.append("输入 y 确认  /  n 拒绝  /  或输入修正内容:")
    lines.append("  例: microplate-reader|wavelength_primary=570,centrifuge|speed=5000")
    lines.append("> ")

    return "\n".join(lines)


def _try_parse_value(v: str):
    """尝试将字符串值转为 int / float / bool，失败则原样返回。"""
    if v.lower() in ("true", "yes"):
        return True
    if v.lower() in ("false", "no"):
        return False
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        pass
    return v


def _apply_human_corrections(
    state: ProgramState, corrections: str, registry: dict
) -> None:
    """解析人工修正输入：提取设备名 + 可选参数覆盖。

    格式（逗号分隔多设备，| 或 ; 分隔设备名与参数）:
      "centrifuge,microplate-reader"
          → 仅替换设备列表
      "centrifuge|speed=5000,microplate-reader"
          → 离心机覆盖 speed=5000，酶标仪用默认参数
      "centrifuge|speed=5000,temp=4,microplate-reader|wavelength_primary=570"
          → 各设备各自覆盖不同参数
      "centrifuge;speed=5000"
          → ; 是 | 的别名，等价于 centrifuge|speed=5000
    """
    corrections = corrections.strip()

    # ── 1. 逐段解析：设备名 + 可选参数 ──────────────────
    # 每段格式:  device_name  或  device_name|key=val,key=val
    per_device_overrides: dict[str, dict[str, str]] = {}
    raw_names: list[str] = []

    for segment in corrections.split(","):
        segment = segment.strip()
        if not segment:
            continue

        # | 或 ; 分隔设备名与参数
        sep_pos = -1
        for sep in ("|", ";"):
            pos = segment.find(sep)
            if pos != -1:
                sep_pos = pos
                break

        if sep_pos != -1:
            name_part = segment[:sep_pos].strip()
            param_part = segment[sep_pos + 1:].strip()
        else:
            name_part = segment
            param_part = ""

        raw_names.append(name_part)

        # 解析该设备的参数覆盖
        if param_part:
            overrides: dict[str, str] = {}
            for pair in param_part.split(","):
                pair = pair.strip()
                if "=" in pair:
                    k, v = pair.split("=", 1)
                    overrides[k.strip()] = v.strip()
            if overrides:
                per_device_overrides[name_part] = overrides

    # ── 2. 校验设备名 ────────────────────────────────
    new_names = _validate_equipment_names(raw_names, registry)
    rejected = [n for n in raw_names if n not in registry]
    if rejected:
        print(f"[human_confirm] ⚠️ 无效设备名已忽略: {rejected}")
    if not new_names:
        print("[human_confirm] ⚠️ 没有有效设备名，保持原匹配不变")
        return

    # ── 3. 重新提取参数（全量重建） ────────────────────
    user_input = state.messages[-1].content if state.messages else ""
    _populate_params_and_plan(state, str(user_input), new_names, "human_corrected")

    # ── 4. 将用户覆盖应用到对应设备的 all_params ─────
    if per_device_overrides:
        for dev_name, overrides in per_device_overrides.items():
            if dev_name in state.all_params:
                # 自动类型转换：尝试把字符串值转为数值
                converted: dict[str, Any] = {}
                for k, v in overrides.items():
                    converted[k] = _try_parse_value(v)
                state.all_params[dev_name].update(converted)
                print(
                    f"[human_confirm] 🔄 {dev_name} 参数覆盖: {converted}"
                )
            else:
                # 设备名不在 all_params 中（可能被 _validate 过滤了）
                print(
                    f"[human_confirm] ⚠️ 设备 '{dev_name}' 无参数可覆盖，已忽略"
                )

        # 同步更新 experiment_plan
        plan = json.loads(state.experiment_plan) if state.experiment_plan else {}
        plan["all_params"] = dict(state.all_params)
        plan["match_method"] = "human_corrected"
        state.experiment_plan = json.dumps(plan, ensure_ascii=False)

    print(f"[human_confirm] 🔄 用户修正设备: {state.equipment_names}")


# --- Human confirm node ---

def human_confirm_node(state: ProgramState) -> ProgramState:
    """Human-in-the-loop：展示匹配结果，等待人工确认或修改。

    用户输入:
      y / yes         → 确认，继续执行
      n / no          → 拒绝，终止实验
      <修正内容>       → 修改设备/参数后重新展示确认界面，循环直到 y
                        例: microplate-reader|wavelength_primary=570,centrifuge|speed=5000
    """
    while True:
        display = _format_confirm_display(state)

        # LangGraph interrupt：图在此暂停，等待外部 Command(resume=...)
        human_input = interrupt(display)

        response = str(human_input).strip().lower()

        if response in ("y", "yes"):
            state.human_confirmed = True
            print(f"[human_confirm] ✅ 用户确认，设备: {state.equipment_names}")
            break

        if response in ("n", "no"):
            state.human_confirmed = False
            state.intent = "not_start"
            print("[human_confirm] ❌ 用户拒绝，终止实验")
            break

        if response:
            # 用户输入了修正内容 → 应用修改，循环回到展示界面
            _apply_human_corrections(state, response, _matcher.registry)
            print(f"[human_confirm] 🔄 修改已应用，重新展示确认界面...")
            continue

        # 空输入 → 默认拒绝
        state.human_confirmed = False
        state.intent = "not_start"
        print("[human_confirm] ⚠️ 空输入，默认拒绝")
        break

    return state


# --- Agent node: 规则初筛 → LLM 校验 ---

def Agent_node(state: ProgramState, config) -> ProgramState:
    """规则初筛 → LLM 校验：规则匹配结果由 LLM 判断是否合理。

    Flow:
      1. EquipmentMatcher 规则匹配 → candidate devices
      2. LLM 校验规则结果是否合理 → 确认 / 纠正
         - 规则命中 + LLM 认可 → match_method="rule_validated"
         - 规则命中 + LLM 纠正 → match_method="llm_corrected"
         - 规则未命中 + LLM 选取 → match_method="llm_selected"
      3. 最终设备名经 _validate_equipment_names 硬过滤（防幻觉）
      4. 参数由 ParameterExtractor 提取（不是 LLM）
    """
    user_input = state.messages[-1].content
    state.thread_id = config["configurable"]["thread_id"]
    state.start_from_configurable = config["configurable"].get("start_from_configurable", False)
    state.created_at = int(time.time() * 1000)
    state.finished_at = None

    print(f"[Agent_node] 当前执行ID: {state.thread_id}")
    print(f"[Agent_node] 用户输入: {user_input}")

    # Shortcut: configurable direct start
    if state.start_from_configurable:
        state.intent = "start"
        print("[Agent_node] 从 configurable 直接启动")
        return state

    # ================================================================
    # Phase 1: Rule-based keyword matching
    # ================================================================
    results = _matcher.match(user_input, top_k=3, min_score=1)
    rule_names = [r.equipment.name for r in results] if results else []

    # ================================================================
    # Phase 2: LLM 校验规则匹配是否合理 / 从池中选取
    # ================================================================
    registry = _matcher.registry
    device_pool = _build_device_pool_text(registry)

    if rule_names:
        system_prompt = _build_validation_prompt(rule_names, device_pool, user_input)
        mode_label = "校验"
    else:
        system_prompt = _build_selection_prompt(device_pool, user_input)
        mode_label = "选取"

    print(f"[Agent_node] 规则匹配: {rule_names if rule_names else '无'}")
    print(f"[Agent_node] 启动 LLM {mode_label}...")

    msgs = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"用户输入：{user_input}"),
    ]
    state.ai4s_request_id = state.thread_id + "$$" + config["configurable"].get("ai4s_request_id", "")
    resp = LLM.invoke(
        msgs,
        extra_headers={"ai4s_request_id": state.ai4s_request_id or ""},
    )
    raw = resp.content
    if not isinstance(raw, str):
        raw = str(raw) if raw is not None else ""

    try:
        print("===" * 20, raw)
        data = parse_json_from_response(raw)

        if rule_names:
            # 校验模式：LLM 判断规则匹配是否合理
            rule_valid = data.get("rule_match_valid", False)
            reason = data.get("reason", "")
            if rule_valid:
                # ✅ LLM 认可规则匹配
                _populate_params_and_plan(state, user_input, rule_names, "rule_validated")
                print(f"[Agent_node] [LLM 校验] ✅ 规则匹配合理: {rule_names}")
            else:
                # ❌ LLM 认为规则匹配有问题 → 用 LLM 纠正后的结果
                raw_names = data.get("equipment_names", [])
                corrected = _validate_equipment_names(raw_names, registry)
                rejected = [n for n in raw_names if n not in registry]
                if rejected:
                    print(f"[Agent_node] [LLM 校验] ⚠️ 拒绝幻觉设备名: {rejected}")
                if corrected:
                    _populate_params_and_plan(state, user_input, corrected, "llm_corrected")
                    print(f"[Agent_node] [LLM 校验] 🔄 规则匹配被纠正: {rule_names} → {corrected}")
                    print(f"[Agent_node] [LLM 校验] 理由: {reason}")
                else:
                    state.intent = "not_start"
                    print(f"[Agent_node] [LLM 校验] ❌ 规则不匹配且无有效替代设备")
        else:
            # 选取模式：规则未命中，LLM 从池中选
            raw_names = data.get("equipment_names", [])
            selected = _validate_equipment_names(raw_names, registry)
            rejected = [n for n in raw_names if n not in registry]
            if rejected:
                print(f"[Agent_node] [LLM 选取] ⚠️ 拒绝幻觉设备名: {rejected}")
            if selected:
                _populate_params_and_plan(state, user_input, selected, "llm_selected")
                print(f"[Agent_node] [LLM 选取] 设备: {selected}")
            else:
                state.intent = "not_start"
                print(f"[Agent_node] [LLM 选取] 未匹配到任何设备")

    except JSONParseError:
        state.intent = "not_start"
        print(f"[Agent_node] [LLM {mode_label}] JSON 解析失败")

    return state


def _load_steps_module(equipment_name: str):
    """Dynamically load steps.py from the device skill directory.

    Returns the module object if found (must expose a ``run(params)`` function),
    or None if the file does not exist.
    """
    steps_path = os.path.join(_SKILLS_DIR, equipment_name, "app", "steps.py")
    if not os.path.isfile(steps_path):
        print(f"[run_device] ⚠️ steps.py 不存在: {steps_path}")
        return None

    module_name = f"skills_steps.{equipment_name}"
    spec = importlib.util.spec_from_file_location(module_name, steps_path)
    if spec is None:
        return None
    module = importlib.util.module_from_spec(spec)

    # Ensure ``shared/`` and ``app/`` directories are importable
    skills_root = _SKILLS_DIR
    app_dir = os.path.dirname(steps_path)
    for p in (skills_root, app_dir):
        if p not in sys.path:
            sys.path.insert(0, p)

    spec.loader.exec_module(module)
    if not hasattr(module, "run"):
        print(f"[run_device] ⚠️ steps.py 缺少 run(params) 函数: {steps_path}")
        return None
    return module


def run_device_node(state: ProgramState) -> ProgramState:
    """Serial multi-device execution — iterates all matched devices in order.

    Flow:
      1. Iterate over each device in ``state.equipment_names``
      2. For each device, load its ``app/steps.py`` and call ``steps.run(params)``
      3. Collect per-device results into ``state.all_results``
      4. Abort on first failure (fail-fast)
    """
    all_names = state.equipment_names
    if not all_names:
        state.error_message = "没有匹配到任何设备"
        state.messages.append(AIMessage(content="❌ 没有匹配到任何设备"))
        state.connected = False
        return state

    if state.created_at is None:
        state.created_at = int(time.time() * 1000)

    # all_results: dict[str, dict] = {}
    SEP = chr(0x2500) * 40

    print(f"\n{SEP}")
    print(f"[run_device] 串行执行 {len(all_names)} 个设备: {all_names}")
    print(f"{SEP}")

    for i, device_name in enumerate(all_names, 1):
        params = state.all_params.get(device_name, {})
        print(f"\n[run_device] [{i}/{len(all_names)}] 设备: {device_name}")
        print(f"[run_device] [{i}/{len(all_names)}] 参数: {params}")

        try:
            steps_module = _load_steps_module(device_name)

            if steps_module is None:
                # No steps.py — fall back to simulated execution
                print(f"[run_device] [{i}/{len(all_names)}] ⚠️ 无 steps.py，模拟执行")
                state.all_results[device_name] = {
                    "status": "simulated",
                    "params": params,
                }
                state.messages.append(
                    AIMessage(
                        content=(
                            f"✅ [{i}/{len(all_names)}] {device_name} — 模拟完成\n"
                            f"参数: {json.dumps(params, ensure_ascii=False)}"
                        )
                    )
                )
            else:
                result = steps_module.run(params)
                state.connected = result.get("connected", False)
                if result.get("success"):
                    result_data = result.get("result")
                    result_str = (
                        json.dumps(result_data, ensure_ascii=False)
                        if isinstance(result_data, (dict, list))
                        else str(result_data)
                    )
                    state.all_results[device_name] = {
                        "status": "success",
                        "params": params,
                        "result": result_data,
                    }
                    state.messages.append(
                        AIMessage(
                            content=(
                                f"✅ [{i}/{len(all_names)}] {device_name} — 执行完成\n"
                                f"参数: {json.dumps(params, ensure_ascii=False)}\n"
                                f"结果: {result_str}"
                            )
                        )
                    )
                else:
                    # Device returned failure → abort the entire pipeline
                    error = result.get("error", "未知错误")
                    state.all_results[device_name] = {
                        "status": "failed",
                        "error": str(error),
                    }
                    state.error_message = (
                        f"设备 [{device_name}] (第 {i}/{len(all_names)} 个) 执行失败: {error}"
                    )
                    state.messages.append(
                        AIMessage(
                            content=f"❌ [{i}/{len(all_names)}] {device_name} — 执行失败: {error}"
                        )
                    )
                    print(f"[run_device] ❌ 流水线中断于设备 [{device_name}]，后续设备不再执行")
                    break

        except Exception as e:
            state.all_results[device_name] = {
                "status": "error",
                "error": str(e),
            }
            state.error_message = (
                f"设备 [{device_name}] (第 {i}/{len(all_names)} 个) 执行异常: {str(e)}"
            )
            state.messages.append(
                AIMessage(
                    content=f"❌ [{i}/{len(all_names)}] {device_name} — 执行异常: {e}"
                )
            )
            print(f"[run_device] ❌ 流水线中断于设备 [{device_name}]，后续设备不再执行")
            break

    # Final summary
    state.finished_at = int(time.time() * 1000)
    state.connected = False

    completed = sum(1 for r in state.all_results.values() if r.get("status") in ("success", "simulated"))
    print(f"\n{SEP}")
    print(f"[run_device] 执行完毕: {completed}/{len(all_names)} 成功")
    if state.error_message:
        print(f"[run_device] 错误: {state.error_message}")
    print(f"{SEP}\n")

    return state


# ====================== Routing ======================

def route_after_agent(state: ProgramState) -> str:
    """After Agent: intent=start → human confirm, else → END."""
    if state.intent == "start":
        return "human_confirm"
    return END


def route_after_human(state: ProgramState) -> str:
    """After human confirm: confirmed → run_device, else → END."""
    if state.human_confirmed and state.intent == "start":
        return RUN_DEVICE_NODE
    return END


# ====================== Build Graph ======================

def build_graph() -> StateGraph:
    """Build the LangGraph workflow.

    Flow:
      START → Agent → human_confirm → run_device → END

    To add a new device: simply register it in .qoder/skills/.
    The dispatcher auto-discovers it via EquipmentRegistry.
    No code changes needed here — all devices share the same run_device node.
    """
    builder = StateGraph(ProgramState)

    builder.add_node("Agent", Agent_node)
    builder.add_node("human_confirm", human_confirm_node)
    builder.add_node(RUN_DEVICE_NODE, run_device_node)

    builder.add_edge(START, "Agent")
    builder.add_conditional_edges("Agent", route_after_agent, ["human_confirm", END])
    builder.add_conditional_edges("human_confirm", route_after_human, [RUN_DEVICE_NODE, END])
    builder.add_edge(RUN_DEVICE_NODE, END)

    return builder


graph_builder = build_graph()
graph = graph_builder.compile()