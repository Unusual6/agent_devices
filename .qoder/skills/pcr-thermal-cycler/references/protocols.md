# PCR Thermal Cycler Protocols — PCR仪常用实验协议

---

## Protocol: Standard PCR

| Parameter | Default |
|-----------|---------|
| `pcr_type` | standard |
| `denaturation_temp` | 95 |
| `denaturation_time` | 30 |
| `annealing_temp` | 60 |
| `annealing_time` | 30 |
| `extension_temp` | 72 |
| `extension_time` | 30 (per kb) |
| `cycles` | 35 |
| `initial_denaturation` | 95°C / 5min |
| `final_extension` | 72°C / 5min |
| `fluorescence_detection` | none |
| `melt_curve` | false |

**适用**: 常规DNA扩增、基因克隆、菌落PCR

---

## Protocol: qPCR (SYBR Green)

| Parameter | Default |
|-----------|---------|
| `pcr_type` | qPCR |
| `denaturation_temp` | 95 |
| `denaturation_time` | 15 |
| `annealing_temp` | 60 |
| `annealing_time` | 30 (含延伸) |
| `extension_temp` | — (两步法) |
| `cycles` | 40 |
| `initial_denaturation` | 95°C / 5min |
| `fluorescence_detection` | SYBR_Green |
| `melt_curve` | true |

**适用**: 基因表达定量、拷贝数检测

**注意**: SYBR Green 非特异性结合，必须做熔解曲线验证产物特异性。

---

## Protocol: qPCR (TaqMan Probe)

| Parameter | Default |
|-----------|---------|
| `pcr_type` | qPCR |
| `denaturation_temp` | 95 |
| `denaturation_time` | 15 |
| `annealing_temp` | 60 |
| `annealing_time` | 60 (含延伸) |
| `cycles` | 40 |
| `fluorescence_detection` | TaqMan |
| `melt_curve` | false |

**适用**: 高特异性定量检测、SNP分型、病原体检测

**注意**: TaqMan探针特异性高，不需要熔解曲线。

---

## Protocol: RT-qPCR (One-Step)

| Parameter | Default |
|-----------|---------|
| `pcr_type` | RT-qPCR |
| 逆转录 | 50°C / 15min |
| 酶失活 | 95°C / 2min |
| 后续步骤 | 同 qPCR (SYBR Green 或 TaqMan) |

**适用**: RNA病毒检测、mRNA表达分析

---

## Protocol: Colony PCR (菌落PCR)

| Parameter | Default |
|-----------|---------|
| `pcr_type` | standard |
| `initial_denaturation` | 95°C / 10min (裂解细胞) |
| `cycles` | 30 |
| `annealing_temp` | 根据引物Tm |

**适用**: 阳性克隆筛选
