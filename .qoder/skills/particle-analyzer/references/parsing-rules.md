# Particle Analyzer Parsing Rules

## 参数解析规则

### 测量模式提取

**模式识别**:
```python
# DLS相关
r"(DLS|动态光散射|dynamic\s+light\s+scattering)"

# Zeta电位
r"(Zeta\s*(?:电位)?|zeta\s+potential)"

# 静态光散射
r"(SLS|静态光散射|static\s+light\s+scattering)"

# 组合测量
r"(DLS.*Zeta|Zeta.*DLS|粒径.*Zeta)"
```

**示例**:
- "DLS检测" → measurement_mode: "DLS"
- "测Zeta电位" → measurement_mode: "Zeta"
- "粒径和Zeta" → measurement_mode: "DLS + Zeta"

### 样品类型提取

**关键词映射**:
| 用户表达 | 解析结果 |
|---------|---------|
| "纳米颗粒" | nanoparticle |
| "nanoparticle" | nanoparticle |
| "蛋白质" | protein |
| "protein" | protein |
| "脂质体" | liposome |
| "外泌体" | exosome |
| "聚合物微球" | polymer_beads |

### 分散介质提取

**模式识别**:
```python
r"在\s*(水|PBS|乙醇|缓冲液)\s*中"
r"dispersed\s+in\s+(water|PBS|ethanol|buffer)"
r"(水|PBS|乙醇)\s*分散"
```

**示例**:
- "水中分散" → dispersant: "water"
- "PBS中" → dispersant: "PBS"
- "分散在乙醇中" → dispersant: "ethanol"

### 温度提取

**模式识别**:
```python
r"(\d+)\s*°?C\s*(?:测量|检测|温度)"
r"(?:温度|temperature)\s*[:=]?\s*(\d+)\s*°?C"
r"(\d+)\s*度"
```

**示例**:
- "25°C测量" → temperature: 25
- "温度37度" → temperature: 37
- "4°C检测" → temperature: 4

### 浓度提取

**模式识别**:
```python
r"(\d+(?:\.\d+)?)\s*(?:mg/mL|mg/ml|μg/mL)"
r"浓度\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(?:mg/mL|μg/mL)"
```

**示例**:
- "浓度0.5 mg/mL" → sample_concentration: "0.5 mg/mL"
- "1 mg/mL样品" → sample_concentration: "1 mg/mL"

### 预期粒径提取

**模式识别**:
```python
r"(\d+)\s*[-~至]+\s*(\d+)\s*nm"
r"粒径\s*(\d+)\s*nm"
r"预期.*?(\d+)\s*[-~至]+\s*(\d+)\s*nm"
```

**示例**:
- "粒径50-200nm" → expected_size_range: "50-200 nm"
- "约100nm" → expected_size_range: "~100 nm"

## 特殊处理规则

### 样品预处理推断

| 用户表达 | 预处理要求 |
|---------|-----------|
| "过滤后测量" | filtration: 0.22 μm |
| "稀释10倍" | dilution: 1:10 |
| "超声分散" | sonication: yes |
| 未指定 | filtration: recommended |

### 测量质量要求

| 用户表达 | 质量指标 |
|---------|---------|
| "高精度" | measurement_runs: 5+ |
| "快速检测" | measurement_runs: 1-2 |
| "详细表征" | measurement_mode: "DLS + Zeta" |

### PDI阈值判断

```python
if PDI < 0.05:
    quality = "excellent (monodisperse)"
elif PDI < 0.1:
    quality = "good (narrow distribution)"
elif PDI < 0.25:
    quality = "moderate"
else:
    quality = "broad distribution, may need filtration"
```

## 验证规则

### 参数合理性检查

```python
# 温度范围
assert 4 <= temperature <= 90

# 测量次数
assert 1 <= measurement_runs <= 20

# 平衡时间
assert 1 <= equilibration_time_min <= 10

# 浓度范围（DLS）
assert 0.01 <= concentration_mg_ml <= 10

# 预期粒径
assert 0.3 <= size_nm <= 10000
```

### 兼容性检查

| 条件 | 验证规则 |
|------|---------|
| Zeta测量 | 需要电导率适中，不能纯水 |
| 外泌体 | 温度建议37°C，粒径30-150 nm |
| 蛋白质 | 浓度1-10 mg/mL，避免聚集 |
| 高浓度 | 必须稀释后测量 |
| 小颗粒(<10nm) | 需高灵敏度模式 |

## 默认值应用顺序

1. **用户明确指定** → 直接使用
2. **从上下文推断** → 应用推断值
3. **协议默认值** → 加载对应协议
4. **系统默认值** → 使用最通用默认值

## 典型测量场景

### 场景1: 标准纳米颗粒表征
```
输入: "测一下纳米颗粒的粒径，水中分散"
输出:
  measurement_mode: DLS
  sample_type: nanoparticle
  dispersant: water
  temperature: 25°C
  sample_concentration: 0.5 mg/mL
```

### 场景2: 蛋白质聚集分析
```
输入: "蛋白质样品在PBS中，看看有没有聚集"
输出:
  measurement_mode: DLS
  sample_type: protein
  dispersant: PBS
  temperature: 25°C
  sample_concentration: 1-5 mg/mL
  focus: aggregation_detection
```

### 场景3: 完整表征
```
输入: "测脂质体的粒径和Zeta电位"
输出:
  measurement_mode: DLS + Zeta
  sample_type: liposome
  dispersant: PBS
  temperature: 25°C
  expected_size_range: 50-200 nm
```
