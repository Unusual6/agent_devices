# PCR Thermal Cycler Parameters — PCR仪参数定义

---

## Parameter Overview

| # | Parameter | Key | Type | Required | Default | Description |
|---|-----------|-----|------|----------|---------|-------------|
| 1 | PCR类型 | `pcr_type` | enum | ✅ | — | standard / qPCR / RT-PCR / RT-qPCR |
| 2 | 变性温度 | `denaturation_temp` | float (°C) | ❌ | 95 | 初始变性及循环变性温度 |
| 3 | 变性时间 | `denaturation_time` | int (s) | ❌ | 30 | 每循环变性时间 |
| 4 | 退火温度 | `annealing_temp` | float (°C) | ❌ | 60 | 引物退火温度 |
| 5 | 退火时间 | `annealing_time` | int (s) | ❌ | 30 | 每循环退火时间 |
| 6 | 延伸温度 | `extension_temp` | float (°C) | ❌ | 72 | 聚合酶延伸温度 |
| 7 | 延伸时间 | `extension_time` | int (s/kb) | ❌ | 30 | 每循环延伸时间 |
| 8 | 循环数 | `cycles` | int | ❌ | 35 | 扩增循环次数 |
| 9 | 初始变性 | `initial_denaturation` | object | ❌ | 95°C/5min | 预变性步骤 |
| 10 | 最终延伸 | `final_extension` | object | ❌ | 72°C/5min | 末次延伸步骤 |
| 11 | 荧光检测 | `fluorescence_detection` | enum | ❌ | — | SYBR_Green / TaqMan / none |
| 12 | 熔解曲线 | `melt_curve` | bool | ❌ | false | qPCR后熔解曲线分析 |
| 13 | 升温速率 | `ramp_rate` | float (°C/s) | ❌ | 2.5 | 温度变化速率 |
| 14 | 反应体积 | `reaction_volume` | int (μl) | ❌ | 25 | 每管反应体积 |
| 15 | 目标基因 | `target_gene` | string | ❌ | — | 检测目标基因名称 |

---

## PCR类型详解

| Type | 中文 | 说明 | 荧光检测 |
|------|------|------|---------|
| `standard` | 常规PCR | 终点法，无实时监测 | none |
| `qPCR` | 实时荧光定量PCR | 实时监测扩增曲线 | SYBR_Green / TaqMan |
| `RT-PCR` | 逆转录PCR | 先RT再PCR | none |
| `RT-qPCR` | 逆转录实时定量PCR | 先RT再qPCR | SYBR_Green / TaqMan |

---

## 典型循环程序

### Standard PCR

```
Step 1: 初始变性   95°C  5 min    (1次)
Step 2: 变性       95°C  30 s     ┐
Step 3: 退火       60°C  30 s     ├ 循环 35 次
Step 4: 延伸       72°C  30 s/kb  ┘
Step 5: 最终延伸   72°C  5 min    (1次)
Step 6: 保存       4°C   ∞        (1次)
```

### qPCR (SYBR Green)

```
Step 1: 初始变性   95°C  5 min    (1次)
Step 2: 变性       95°C  15 s     ┐
Step 3: 退火/延伸  60°C  30 s     ├ 循环 40 次 (每步采集荧光)
Step 4: 读板       —     —        ┘
Step 5: 熔解曲线   65-95°C 0.5°C/step
```

---

## Parameter Validation Rules

1. 退火温度通常在 50-72°C 之间
2. 延伸温度取决于聚合酶: Taq = 72°C, 高保真酶可能不同
3. 循环数: 常规PCR 25-35, qPCR 35-45
4. qPCR 必须指定 fluorescence_detection
5. 熔解曲线仅适用于 SYBR Green (不适用于 TaqMan 探针)
6. 反应体积通常 10-50 μl
7. 退火温度估算: Tm - 5°C (Tm为引物熔解温度)
