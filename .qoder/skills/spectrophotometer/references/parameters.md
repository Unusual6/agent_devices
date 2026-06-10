# Spectrophotometer Parameters — 分光光度计参数定义

---

## Parameter Overview

| # | Parameter | Key | Type | Required | Default | Description |
|---|-----------|-----|------|----------|---------|-------------|
| 1 | 测定模式 | `measure_mode` | enum | ✅ | — | nucleic_acid / protein / custom_wavelength |
| 2 | 主波长 | `wavelength_primary` | int (nm) | ✅ | — | 主检测波长 |
| 3 | 参比波长1 | `wavelength_ref1` | int (nm) | ❌ | — | 参比波长 (如280nm) |
| 4 | 参比波长2 | `wavelength_ref2` | int (nm) | ❌ | — | 参比波长 (如230nm) |
| 5 | 样品类型 | `sample_type` | enum | ❌ | — | dsDNA / ssDNA / RNA / protein / custom |
| 6 | 比色皿光径 | `path_length` | float (cm) | ❌ | 1.0 | 比色皿光径长度 |
| 7 | 稀释倍数 | `dilution_factor` | float | ❌ | 1.0 | 样品稀释倍数 |
| 8 | 样品体积 | `sample_volume` | float (μl) | ❌ | — | Nanodrop: 1-2μl, 比色皿: ≥500μl |
| 9 | 空白校正 | `blank_correction` | bool | ❌ | true | 是否做空白校正 |

---

## 常用测定模式

### 核酸浓度测定

| 波长 | 用途 |
|------|------|
| 260 nm | 核酸主吸收峰 |
| 280 nm | 蛋白质吸收峰 (用于纯度比) |
| 230 nm | 有机物/盐吸收峰 (用于纯度比) |

**纯度判定：**
- A260/A280 = 1.8-2.0 → dsDNA 纯度良好
- A260/A280 = 2.0-2.2 → RNA 纯度良好
- A260/A280 < 1.8 → 蛋白质污染
- A260/A230 < 2.0 → 有机物/盐污染

### 蛋白浓度测定

| 方法 | 主波长 | 检测范围 |
|------|--------|---------|
| A280直接法 | 280 nm | 0.1-2 mg/ml |
| Lowry法 | 750 nm | 0.01-1 mg/ml |
| BCA法 | 562 nm | 0.02-2 mg/ml |
| Bradford法 | 595 nm | 0.1-1.5 mg/ml |

---

## Nanodrop vs 传统分光光度计

| 特性 | Nanodrop | 传统分光光度计 |
|------|----------|---------------|
| 样品体积 | 1-2 μl | ≥500 μl |
| 光径 | 0.05-1 cm (可变) | 固定 (通常1 cm) |
| 比色皿 | 不需要 | 需要 |
| 浓度范围 | 2-15000 ng/μl (dsDNA) | 较窄 |
| 优点 | 微量、快速 | 精度高、可做动力学 |

---

## Parameter Validation Rules

1. 核酸测定: 主波长必须为260nm
2. 纯度比A260/A280需要同时测量260nm和280nm
3. Nanodrop模式不需要比色皿参数
4. 波长范围: 190-1100 nm (UV-Vis), 190-340 nm (UV only)
5. A260/A280 > 3.0 可能表示样品降解或测量异常
