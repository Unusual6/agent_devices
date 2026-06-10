# Microplate Reader Parsing Rules — 酶标仪参数解析规则

Equipment-specific rules for extracting microplate reader parameters from
natural-language experiment descriptions.

---

## Keyword → Parameter Mapping

### Read Mode Detection

| Keyword / Pattern | → `read_mode` |
|-------------------|---------------|
| ELISA, 酶联免疫, 免疫吸附 | absorbance |
| 吸光度, 光密度, OD, Abs | absorbance |
| TMB, 显色, 终止液 | absorbance |
| BCA, 蛋白定量, 蛋白浓度 | absorbance |
| Bradford, 考马斯 | absorbance |
| MTT, 甲臜, 细胞活力 | absorbance |
| CCK-8, CCK8 | absorbance |
| 荧光, fluorescence, FL | fluorescence |
| GFP, EGFP, YFP, RFP, mCherry | fluorescence |
| FITC, TRITC, Cy3, Cy5 | fluorescence |
| 化学发光, luminescence, Lum | luminescence |
| 荧光素酶, luciferase, Lucifer | luminescence |
| CellTiter-Glo, CTG | luminescence |
| ATP检测 | luminescence |
| TR-FRET, HTRF, 时间分辨 | time-resolved_fluorescence |

### Wavelength Detection

**Pattern 1: Explicit wavelength**

| Pattern | Example | Extraction |
|---------|---------|-----------|
| `{n}nm` / `{n} nm` | "450nm", "450 nm" | wavelength_primary: 450 |
| `{n}波长` / `波长{n}` | "450波长", "波长450" | wavelength_primary: 450 |
| `Ex{m}/Em{n}` | "Ex485/Em535" | Ex: 485, Em: 535 |
| `{m}/{n}nm` (荧光) | "485/535nm" | Ex: 485, Em: 535 |

**Pattern 2: Protocol-inferred wavelength**

| Protocol | → wavelength_primary |
|----------|---------------------|
| ELISA | 450 |
| BCA | 562 |
| Bradford | 595 |
| MTT | 570 |
| CCK-8 | 450 |
| GFP | 485/535 |
| ATP_luminescence | — (no wavelength) |
| beta_gal | 420 |

**Pattern 3: Substrate-inferred wavelength**

| Substrate | → wavelength_primary |
|-----------|---------------------|
| TMB | 450 |
| OPD | 492 |
| pNPP | 405 |
| ONPG | 420 |
| X-gal | 615 (不宜酶标仪) |

### Plate Type Detection

| Keyword / Pattern | → `plate_type` |
|-------------------|----------------|
| 96孔, 96-well, 96孔板 | 96-well |
| 384孔, 384-well, 384孔板 | 384-well |
| 1536孔, 1536-well | 1536-well |
| 微孔板, 酶标板 | 96-well (默认) |
| 黑壁板, 黑板 | 96-well + 备注: 荧光用 |
| 白壁板, 白板 | 96-well + 备注: 发光用 |

### Shaking Detection

| Keyword / Pattern | → `shaking` |
|-------------------|-------------|
| 不振荡, 不振荡 | { enabled: false } |
| 振荡{t}s, 振荡{t}秒 | { enabled: true, duration: t } |
| 振荡{t}min | { enabled: true, duration: t*60 } |
| 轻摇 | { enabled: true, speed: "low" } |
| 剧烈振荡 | { enabled: true, speed: "high" } |
| 振荡 (无具体参数) | { enabled: true, duration: 5, speed: "medium" } |

### Temperature Detection

| Keyword / Pattern | → `temperature` |
|-------------------|----------------|
| 室温, RT, room temp | off |
| 37度, 37°C | 37 |
| 4度, 4°C | 4 |
| 孵育, 培养 | 37 (如果与读板同时) |

### Kinetic Mode Detection

| Keyword / Pattern | → Parameter |
|-------------------|-------------|
| 连续监测, 动力学, 时间进程 | reads_per_well: auto-calculate |
| 每{t}s读一次, 每{t}秒读 | read_interval: t |
| 持续{d}h, 持续{d}小时 | 计算 reads_per_well |
| 终点法, endpoint | reads_per_well: 1 |

---

## Context-Aware Inference Rules

### Rule 1: Substrate → Mode + Wavelength

If a substrate is mentioned, infer both read_mode and wavelength:

```
"TMB显色" → read_mode: absorbance, wavelength_primary: 450
"加DMSO溶解后测" → MTT protocol (甲臜溶解)
```

### Rule 2: Action Sequence → Protocol

If a sequence of actions matches a known protocol workflow, infer the protocol:

```
"包被→封闭→加样→洗板→加二抗→TMB显色→终止" → protocol: ELISA
"加MTT→孵育→DMSO溶解→测OD" → protocol: MTT
"加BCA工作液→37度孵育→读板" → protocol: BCA
```

### Rule 3: Reagent Kit Names

| Kit Name | → Protocol |
|----------|-----------|
| CellTiter-Glo, CTG | ATP_luminescence |
| CCK-8, CCK8, Cell Counting Kit-8 | CCK-8 |
| BCA试剂盒, BCA Protein Assay | BCA |
| Bradford试剂盒 | Bradford |
| ELISA Kit, ELISA试剂盒 | ELISA |

### Rule 4: Target Analyte Extraction

Pattern: "检测{X}", "测{X}浓度", "{X}表达", "X水平"

```
"检测IL-6" → target_analyte: IL-6
"测TNF-α浓度" → target_analyte: TNF-α
"看VEGF表达" → target_analyte: VEGF
```

### Rule 5: Reference Wavelength Inference

When a primary wavelength is known, infer the reference wavelength:

| Primary | → Reference | Reason |
|---------|-------------|--------|
| 450 | 630 | ELISA标准配置 |
| 570 | 630 | MTT标准配置 |
| 562 | 750 | BCA标准配置 |

---

## Multi-Step Experiment Handling

When the description contains sequential steps involving the microplate reader
at different stages:

```
"37度孵育30min后读一次，再37度孵育1h后读一次"
→ reads_per_well: 2, read_interval: 3600 (60min)
→ temperature: 37
```

---

## Common Ambiguity Resolution

| Ambiguous Input | Resolution | Reason |
|-----------------|-----------|--------|
| "测OD值" | read_mode: absorbance | OD通常指吸光度 |
| "看荧光" (无具体波长) | read_mode: fluorescence, 询问具体荧光基团 | 需要确认Ex/Em |
| "发光检测" | read_mode: luminescence | 无波长参数 |
| "做蛋白定量" | 询问：BCA(562nm) / Bradford(595nm) | 无法确定具体方法 |
| "测细胞活力" | 询问：MTT(570nm) / CCK-8(450nm) / ATP发光 | 需要确认检测方法 |
| "450nm读板" | protocol: ELISA 或 CCK-8, 询问 | 两者都是450nm |

---

## Validation Warnings

Generate warnings for these conditions:

1. **波长与协议不匹配**: "ELISA但570nm" → 提示ELISA通常用450nm，确认是否为特殊底物
2. **板型与通量不匹配**: "384孔板做MTT" → 提示MTT通常用96孔板
3. **动力学模式无间隔**: reads_per_well > 1 但没有 read_interval → 必须询问
4. **荧光无Ex/Em**: fluorescence 模式只有单波长 → 必须询问完整Ex/Em对
5. **化学发光指定了波长**: luminescence + wavelength → 提示化学发光通常不需要波长
6. **参比波长与主波长太近**: 差距 < 50nm → 提示参比波长通常与主波长差距较大
