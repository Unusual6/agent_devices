# Spectrophotometer Parsing Rules — 分光光度计参数解析规则

---

## Keyword → Parameter Mapping

### Measure Mode Detection

| Keyword | → `measure_mode` |
|---------|-----------------|
| 核酸浓度, DNA浓度, RNA浓度, OD260 | nucleic_acid |
| 蛋白浓度, A280, OD280 | protein |
| A260/A280, 纯度比 | nucleic_acid |
| Nanodrop, 微量分光 | nucleic_acid (Nanodrop variant) |
| 比色皿, 分光光度 | 基于上下文 |
| BCA, Bradford, Lowry (比色皿版) | protein |

### Wavelength Detection

| Pattern | Extraction |
|---------|-----------|
| 260nm, A260, OD260 | wavelength_primary: 260 |
| 280nm, A280, OD280 | wavelength_ref1: 280 |
| 230nm, A230, OD230 | wavelength_ref2: 230 |
| 562nm (比色皿) | wavelength_primary: 562 |

### Instrument Type

| Keyword | → Inference |
|---------|------------|
| Nanodrop, 微量, 1μl, 2μl | Nanodrop模式: sample_volume 1-2μl, 无需比色皿 |
| 比色皿, cuvette | 传统模式: 需要比色皿参数 |

### Sample Type

| Keyword | → `sample_type` |
|---------|----------------|
| DNA, dsDNA, 双链DNA | dsDNA |
| RNA, mRNA, 总RNA | RNA |
| ssDNA, 单链DNA | ssDNA |
| 蛋白, protein | protein |

---

## Context-Aware Inference

### Rule 1: A260/A280 → 核酸模式 + 双波长

```
"测A260/A280" → measure_mode: nucleic_acid, wavelength_primary: 260, wavelength_ref1: 280
```

### Rule 2: Nanodrop → 微量体积

```
"用Nanodrop测DNA" → sample_volume: 1.5, 无需比色皿, measure_mode: nucleic_acid
```

### Rule 3: 与酶标仪区分

```
"96孔板测吸光度" → 不匹配分光光度计 (应匹配酶标仪)
"比色皿测OD" → 匹配分光光度计
"Nanodrop测浓度" → 匹配分光光度计
```

---

## Common Ambiguity Resolution

| Ambiguous Input | Resolution |
|-----------------|-----------|
| "测蛋白浓度" | 询问: A280直接法 / BCA比色法 / Bradford法? |
| "测核酸" | → nucleic_acid, 260nm + 280nm + 230nm |
| "测OD" | 询问: 核酸(260nm) / 蛋白(280nm) / 其他波长? |
| "测DNA和蛋白" | → nucleic_acid + protein 两个模式
