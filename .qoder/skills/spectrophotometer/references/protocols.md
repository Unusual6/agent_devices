# Spectrophotometer Protocols — 分光光度计常用实验协议

---

## Protocol: 核酸浓度测定 (Nanodrop)

| Parameter | Default |
|-----------|---------|
| `measure_mode` | nucleic_acid |
| `wavelength_primary` | 260 |
| `wavelength_ref1` | 280 |
| `wavelength_ref2` | 230 |
| `sample_volume` | 1.5 |
| `path_length` | auto (Nanodrop自动) |
| `blank_correction` | true |

**适用**: DNA/RNA浓度及纯度检测

**操作要点:**
1. 用ddH₂O做空白
2. 加1-2μl样品到检测台
3. 降下检测臂
4. 读取A260, A280, A230及浓度

---

## Protocol: 核酸浓度测定 (比色皿)

| Parameter | Default |
|-----------|---------|
| `measure_mode` | nucleic_acid |
| `wavelength_primary` | 260 |
| `wavelength_ref1` | 280 |
| `sample_volume` | 500 |
| `path_length` | 1.0 |
| `blank_correction` | true |
| `dilution_factor` | 视实际 |

**适用**: 高精度核酸浓度检测

---

## Protocol: 蛋白A280直接法

| Parameter | Default |
|-----------|---------|
| `measure_mode` | protein |
| `wavelength_primary` | 280 |
| `sample_volume` | 1.5 (Nanodrop) |
| `blank_correction` | true |

**适用**: 纯化蛋白浓度快速测定

**注意**: 需要知道消光系数或选择预设蛋白类型。

---

## Protocol: BCA蛋白定量 (比色皿)

| Parameter | Default |
|-----------|---------|
| `measure_mode` | protein |
| `wavelength_primary` | 562 |
| `sample_volume` | 1000 |
| `path_length` | 1.0 |

**适用**: 总蛋白浓度测定（比色皿法）
