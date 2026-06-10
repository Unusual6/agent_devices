# PCR Thermal Cycler Parsing Rules — PCR仪参数解析规则

---

## Keyword → Parameter Mapping

### PCR Type Detection

| Keyword / Pattern | → `pcr_type` |
|-------------------|-------------|
| PCR, 常规PCR, standard PCR | standard |
| qPCR, 实时定量, real-time, 荧光定量PCR | qPCR |
| RT-PCR, 逆转录PCR | RT-PCR |
| RT-qPCR, 实时逆转录定量 | RT-qPCR |
| 菌落PCR, colony PCR | standard (colony variant) |

### Fluorescence Detection

| Keyword | → `fluorescence_detection` |
|---------|---------------------------|
| SYBR Green, SYBR, 染料法 | SYBR_Green |
| TaqMan, 探针法, MGB探针 | TaqMan |
| FAM, HEX, ROX, Cy5 (探针荧光基团) | TaqMan |

### Temperature Detection

| Pattern | Extraction |
|---------|-----------|
| 退火{t}度, 退火{t}°C | annealing_temp: t |
| 变性{t}度 | denaturation_temp: t |
| 延伸{t}度 | extension_temp: t |
| Tm值{t} | 估算: annealing_temp ≈ t - 5 |

### Cycle Detection

| Pattern | Extraction |
|---------|-----------|
| {n}个循环, {n} cycles | cycles: n |
| 扩增{n}轮 | cycles: n |

### Melt Curve

| Pattern | Extraction |
|---------|-----------|
| 熔解曲线, melt curve, dissociation | melt_curve: true |
| 不需要熔解曲线 | melt_curve: false |

---

## Context-Aware Inference

### Rule 1: qPCR + SYBR → 自动开启熔解曲线

```
"qPCR用SYBR Green" → melt_curve: true (SYBR Green必须做)
```

### Rule 2: TaqMan → 不做熔解曲线

```
"TaqMan探针法" → melt_curve: false, fluorescence_detection: TaqMan
```

### Rule 3: RNA → RT-qPCR

```
"检测mRNA表达" → pcr_type: RT-qPCR (涉及RNA必须先逆转录)
```

### Rule 4: 退火温度估算

如果用户提供了引物Tm但没给退火温度：

```
"Tm=62°C" → annealing_temp: 57 (Tm - 5°C)
```

### Rule 5: 延伸时间与产物长度

```
"扩增2kb片段" → extension_time: 60 (30s/kb × 2kb)
```

---

## Common Ambiguity Resolution

| Ambiguous Input | Resolution |
|-----------------|-----------|
| "做PCR" (无更多细节) | 询问: 常规PCR / qPCR / RT-PCR? |
| "qPCR" (无探针信息) | 询问: SYBR Green / TaqMan? |
| "检测基因表达" | → RT-qPCR (涉及RNA) |
| "退火55度" | annealing_temp: 55 (直接使用) |
