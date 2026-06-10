# Microplate Reader Protocols — 酶标仪常用实验协议

Pre-defined protocol templates with default parameters for common microplate reader
experiments. When a protocol is specified, these defaults are loaded and then
overridden by any user-provided values.

---

## Protocol: ELISA (酶联免疫吸附测定)

**适用场景**: 检测样本中特定蛋白/细胞因子浓度

| Parameter | Default Value |
|-----------|--------------|
| `read_mode` | absorbance |
| `wavelength_primary` | 450 |
| `wavelength_reference` | 630 |
| `plate_type` | 96-well |
| `shaking` | { enabled: true, duration: 5, speed: "medium", mode: "orbital" } |
| `temperature` | off (读板阶段不控温) |
| `reads_per_well` | 1 |

**ELISA 子类型变体**:

| Sub-type | 差异 |
|----------|------|
| 间接法 (Indirect) | 默认参数 |
| 夹心法 (Sandwich) | 默认参数 |
| 竞争法 (Competitive) | 默认参数 |
| ALP酶标 | wavelength_primary: 405 (pNPP底物) |

**典型操作流程**:
1. 包被 → 封闭 → 加样 → 孵育 → 洗板
2. 加检测抗体 → 孵育 → 洗板
3. 加酶标抗体/HRP → 孵育 → 洗板
4. 加TMB底物 → 避光显色10-30min
5. 加终止液 (2M H₂SO₄) → **立即读板**
6. 计算标准曲线，换算浓度

---

## Protocol: BCA (BCA蛋白定量)

**适用场景**: 测定蛋白溶液浓度

| Parameter | Default Value |
|-----------|--------------|
| `read_mode` | absorbance |
| `wavelength_primary` | 562 |
| `wavelength_reference` | null (通常不需要) |
| `plate_type` | 96-well |
| `shaking` | { enabled: true, duration: 30, speed: "high", mode: "orbital" } |
| `temperature` | 37 (孵育阶段) |
| `reads_per_well` | 1 |

**BCA 子类型变体**:

| Sub-type | 差异 |
|----------|------|
| 微量法 (Micro BCA) | 灵敏度更高，样本体积少 |
| 标准法 | 默认参数 |

**典型操作流程**:
1. 配制BCA工作液 (A:B = 50:1)
2. 标准品梯度稀释
3. 各孔加 25μl 样品/标准品 + 200μl BCA工作液
4. 37°C 孵育 30min
5. **冷却至室温后读板**
6. 绘制标准曲线，计算蛋白浓度

---

## Protocol: Bradford (考马斯亮蓝蛋白定量)

**适用场景**: 快速测定蛋白浓度

| Parameter | Default Value |
|-----------|--------------|
| `read_mode` | absorbance |
| `wavelength_primary` | 595 |
| `wavelength_reference` | null |
| `plate_type` | 96-well |
| `shaking` | { enabled: true, duration: 10, speed: "medium", mode: "orbital" } |
| `temperature` | off |
| `reads_per_well` | 1 |

**注意**: Bradford 反应快速，加试剂后 5-60 min 内读板，超过 60 min 数据不可靠。

---

## Protocol: MTT (MTT细胞活力检测)

**适用场景**: 评估细胞增殖/毒性

| Parameter | Default Value |
|-----------|--------------|
| `read_mode` | absorbance |
| `wavelength_primary` | 570 |
| `wavelength_reference` | 630 |
| `plate_type` | 96-well |
| `shaking` | { enabled: true, duration: 10, speed: "medium", mode: "orbital" } |
| `temperature` | off |
| `reads_per_well` | 1 |

**典型操作流程**:
1. 细胞种板，处理 24-72h
2. 每孔加 10-20μl MTT 溶液 (5 mg/ml)
3. 37°C 孵育 2-4h
4. 吸弃上清，加 100-150μl DMSO 溶解甲臜结晶
5. 振荡 10min 使结晶完全溶解
6. **读板** 570nm (参比 630nm)
7. 计算细胞存活率 = (处理组OD / 对照组OD) × 100%

**动力学变体**: 如果用户要求连续监测，设置 `reads_per_well > 1`。

---

## Protocol: CCK-8 (CCK-8细胞活力检测)

**适用场景**: 比MTT更灵敏的细胞活力检测，无需溶解步骤

| Parameter | Default Value |
|-----------|--------------|
| `read_mode` | absorbance |
| `wavelength_primary` | 450 |
| `wavelength_reference` | null |
| `plate_type` | 96-well |
| `shaking` | { enabled: true, duration: 5, speed: "low", mode: "orbital" } |
| `temperature` | off |
| `reads_per_well` | 1 |

**与MTT的区别**: CCK-8 水溶性更好，不需要溶解步骤，可直接读板。加试剂后孵育1-4h即可。

---

## Protocol: GFP (GFP荧光检测)

**适用场景**: 检测GFP/RFP报告基因表达

| Parameter | Default Value |
|-----------|--------------|
| `read_mode` | fluorescence |
| `wavelength_primary` | 485 (Ex) / 535 (Em) |
| `plate_type` | 96-well (黑壁透明底) |
| `read_height` | bottom |
| `gain` | auto |
| `shaking` | { enabled: false } |
| `temperature` | off |
| `reads_per_well` | 1 |

**荧光蛋白变体**:

| 荧光蛋白 | Ex (nm) | Em (nm) |
|---------|---------|---------|
| GFP / EGFP | 485 | 535 |
| YFP | 500 | 540 |
| RFP / mCherry | 560 | 610 |
| CFP | 433 | 475 |

**注意**: 荧光检测建议使用黑壁板以减少交叉干扰。

---

## Protocol: ATP_luminescence (ATP化学发光检测)

**适用场景**: CellTiter-Glo 细胞活力/ATP检测

| Parameter | Default Value |
|-----------|--------------|
| `read_mode` | luminescence |
| `wavelength_primary` | — (全光谱) |
| `plate_type` | 96-well (白壁不透明板) |
| `gain` | auto |
| `integration_time` | 1.0 |
| `shaking` | { enabled: true, duration: 2, speed: "high", mode: "orbital" } |
| `temperature` | off |
| `reads_per_well` | 1 |

**典型操作流程**:
1. 试剂和板平衡至室温
2. 每孔加入等体积 CellTiter-Glo 试剂
3. 振荡 2min 诱导细胞裂解
4. 室温静置 10min 稳定发光信号
5. **读板** (integration time 1s)

**注意**: 化学发光建议使用白壁不透明板以增强信号收集。

---

## Protocol: beta_gal (β-半乳糖苷酶检测)

**适用场景**: 报告基因检测 (LacZ)

| Parameter | Default Value |
|-----------|--------------|
| `read_mode` | absorbance |
| `wavelength_primary` | 420 |
| `wavelength_reference` | null |
| `plate_type` | 96-well |
| `shaking` | { enabled: true, duration: 5, speed: "medium", mode: "orbital" } |
| `temperature` | off |
| `reads_per_well` | 1 |

---

## Custom Protocol Template

当用户描述的实验不在预设协议中时，使用此模板构建自定义协议：

```markdown
## Protocol: {自定义名称}

**适用场景**: {一句话描述}

| Parameter | Value | Source |
|-----------|-------|--------|
| `read_mode` | {从描述推断} | {来源} |
| `wavelength_primary` | {从描述推断} | {来源} |
| `wavelength_reference` | {从描述推断} | {来源} |
| `plate_type` | {从描述推断或默认} | {来源} |
| `shaking` | {默认或从描述推断} | {来源} |
| `temperature` | {默认或从描述推断} | {来源} |
| `reads_per_well` | {默认1} | {来源} |

**操作步骤**: {从描述中提取}
**注意事项**: {根据实验类型推断}
```
