# Microplate Reader Parameters — 酶标仪参数定义

Complete parameter definitions for the microplate reader skill.

---

## Parameter Overview

| # | Parameter | Key | Type | Required | Default | Description |
|---|-----------|-----|------|----------|---------|-------------|
| 1 | 读取模式 | `read_mode` | enum | ✅ | — | absorbance / fluorescence / luminescence / time-resolved_fluorescence |
| 2 | 主波长 | `wavelength_primary` | int (nm) | ✅ | — | 主检测波长 |
| 3 | 参比波长 | `wavelength_reference` | int (nm) | ❌ | null | 参比/校正波长 |
| 4 | 板型 | `plate_type` | enum | ❌ | 96-well | 96-well / 384-well / 1536-well |
| 5 | 孔位布局 | `well_layout` | object | ❌ | all | 指定哪些孔位需要读取 |
| 6 | 读取高度 | `read_height` | enum | ❌ | bottom | bottom / top (荧光模式) |
| 7 | 增益 | `gain` | enum | ❌ | auto | auto / low / medium / high (荧光/化学发光) |
| 8 | 积分时间 | `integration_time` | float (s) | ❌ | 1.0 | 化学发光积分时间 |
| 9 | 振荡 | `shaking` | object | ❌ | 见下 | 读前振荡参数 |
| 10 | 温度控制 | `temperature` | float (°C) | ❌ | off | 孵育温度 |
| 11 | 读取次数 | `reads_per_well` | int | ❌ | 1 | 动力学模式读取次数 |
| 12 | 读取间隔 | `read_interval` | float (s) | ❌ | — | 动力学模式间隔 |
| 13 | 实验协议 | `protocol` | enum | ❌ | — | ELISA / BCA / Bradford / MTT / CCK-8 / GFP / ATP_luminescence / beta_gal |
| 14 | 目标分子 | `target_analyte` | string | ❌ | — | 检测目标名称（如 IL-6, TNF-α） |

---

## Detailed Parameter Specifications

### 1. `read_mode` — 读取模式

| Value | 中文 | 典型用途 | 典型波长 |
|-------|------|---------|---------|
| `absorbance` | 吸光度/光密度 | ELISA, 蛋白定量, 细胞活力 | 450, 570, 562 nm |
| `fluorescence` | 荧光强度 | 报告基因, 荧光蛋白, 钙流 | Ex/Em 对 |
| `luminescence` | 化学发光 | ATP检测, 荧光素酶报告基因 | 无波长（全光谱） |
| `time-resolved_fluorescence` | 时间分辨荧光 | TR-FRET, HTRF | 340/615 nm |

### 2. `wavelength_primary` — 主波长

**Absorbance mode 常用波长：**

| 波长 (nm) | 典型应用 |
|-----------|---------|
| 405 | pNPP 底物, ALP 活性 |
| 450 | TMB 底物（最常用 ELISA）, HRP 酶标 |
| 492 | OPD 底物 |
| 562 | BCA 蛋白定量 |
| 570 | MTT 细胞活力, 甲臜结晶 |
| 595 | Bradford 考马斯亮蓝 |
| 620 | Crystal Violet 结晶紫 |
| 630 | 常用作参比波长 |

**Fluorescence mode 需要激发/发射对 (Ex/Em)：**

| Ex (nm) | Em (nm) | 典型应用 |
|---------|---------|---------|
| 485 | 535 | GFP, FITC |
| 535 | 590 | RFP, TRITC |
| 360 | 460 | Hoechst, DAPI |
| 380 | 510 | Fura-2 (Ca²⁺) |
| 544 | 590 | TR-FRET donor |
| 615 | — | TR-FRET acceptor |

### 3. `wavelength_reference` — 参比波长

用于校正光路差异和板底不均匀。常用组合：

| 主波长 | 参比波长 | 应用 |
|--------|---------|------|
| 450 nm | 630 nm | ELISA (TMB) |
| 570 nm | 630 nm | MTT |
| 562 nm | 750 nm | BCA |

### 4. `plate_type` — 板型

| Value | 孔数 | 典型用途 | 每孔体积 |
|-------|------|---------|---------|
| `96-well` | 96 | 常规 ELISA, 蛋白定量 | 100-300 μl |
| `384-well` | 384 | 高通量筛选 | 25-100 μl |
| `1536-well` | 1536 | 超高通量筛选 | 2-10 μl |

### 5. `well_layout` — 孔位布局

```json
{
  "format": "range_or_list",
  "examples": [
    "A1-A12",        // 单行
    "A1-H12",        // 全板
    "A1-A8;B1-B8",   // 标准品+样品
    "all"            // 全部孔位（默认）
  ],
  "special_sections": {
    "blank": "用于零点校正的孔位",
    "standards": "标准曲线孔位",
    "samples": "待测样品孔位",
    "controls": "阳性/阴性对照孔位"
  }
}
```

### 6. `read_height` — 读取高度

| Value | 适用模式 | 说明 |
|-------|---------|------|
| `bottom` | 荧光 (细胞) | 从板底读取（贴壁细胞） |
| `top` | 荧光 (溶液) | 从板顶读取（均质溶液） |

Absorbance 模式始终为 bottom-to-top 光路，此参数不适用。

### 7. `gain` — 增益

| Value | 说明 |
|-------|------|
| `auto` | 自动增益（推荐） |
| `low` | 强信号样本 |
| `medium` | 中等信号 |
| `high` | 弱信号样本 |

仅适用于 fluorescence 和 luminescence 模式。

### 8. `integration_time` — 积分时间

仅适用于 luminescence 模式。范围：0.1 - 10.0 s，默认 1.0 s。

### 9. `shaking` — 振荡

```json
{
  "enabled": true,
  "duration": 5,        // seconds
  "speed": "medium",    // low / medium / high
  "mode": "orbital"     // orbital / linear
}
```

默认值：`{ enabled: true, duration: 5, speed: "medium", mode: "orbital" }`

### 10. `temperature` — 温度控制

- 范围：室温 - 50°C
- 默认：off（不控温）
- ELISA 常用：37°C（孵育阶段）或 off（读板阶段）

### 11-12. Kinetic Mode (`reads_per_well` + `read_interval`)

动力学/时间进程检测。如果 `reads_per_well > 1`，则进入动力学模式。

- `reads_per_well`: 读取次数 (1 = 终点法, >1 = 动力学法)
- `read_interval`: 两次读取之间的间隔 (s)

典型用法：
- MTT 动力学：每30s读一次，持续4h → reads=480, interval=30
- 酶动力学：每10s读一次，持续5min → reads=30, interval=10

### 13. `protocol` — 实验协议

预设协议名称，加载后自动填充参数默认值。详见 `protocols.md`。

| Protocol | 中文 | read_mode | wavelength_primary |
|----------|------|-----------|-------------------|
| `ELISA` | 酶联免疫吸附 | absorbance | 450 nm |
| `BCA` | BCA蛋白定量 | absorbance | 562 nm |
| `Bradford` | 考马斯亮蓝蛋白定量 | absorbance | 595 nm |
| `MTT` | MTT细胞活力 | absorbance | 570 nm |
| `CCK-8` | CCK-8细胞活力 | absorbance | 450 nm |
| `GFP` | GFP荧光检测 | fluorescence | 485/535 nm |
| `ATP_luminescence` | ATP化学发光 | luminescence | — |
| `beta_gal` | β-半乳糖苷酶 | absorbance | 420 nm |

### 14. `target_analyte` — 目标分子

自由文本字段，记录检测目标。常见示例：
- 细胞因子：IL-6, TNF-α, IFN-γ, IL-1β, IL-10
- 蛋白标志物：VEGF, PD-L1, AFP, CEA
- 药物代谢物：cAMP, cGMP, PGE2

---

## Parameter Validation Rules

1. `wavelength_primary` 必须在 230-900 nm 范围内
2. Fluorescence 模式必须提供 Ex/Em 波长对
3. Luminescence 模式不需要波长
4. 1536-well 板不支持所有读取模式（取决于仪器型号）
5. 动力学模式的 `read_interval` 必须 ≥ 1s
6. `temperature` 设为 off 时，不进行温控
7. 参比波长通常与主波长相差 ≥ 100nm
