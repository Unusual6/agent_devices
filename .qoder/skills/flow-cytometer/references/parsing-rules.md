# Flow Cytometer Parsing Rules

## 参数解析规则

### 实验目的提取

**模式识别**:
```python
# 细胞周期
r"(细胞周期|cell\s+cycle)"

# 细胞凋亡
r"(细胞凋亡|apoptosis|Annexin\s*V)"

# 免疫分型
r"(免疫分型|immunophenotyping|表型分析)"

# 细胞分选
r"(分选|sorting|FACS)"
```

**示例**:
- "流式检测细胞周期" → experiment_purpose: "cell_cycle"
- "Annexin V凋亡检测" → experiment_purpose: "apoptosis"
- "分选CD4细胞" → experiment_purpose: "cell_sorting"

### 荧光染料提取

**模式识别**:
```python
# 单个染料
r"\b(FITC|PE|APC|PerCP|BV421|DAPI|PI|Cy7|Cy5)\b"

# 多个染料（分隔符）
r"(FITC|PE|APC)[、,，及和]+(FITC|PE|APC)"

# 双标/三标
r"(\d+)\s*标"  # 推断染料数量
```

**示例**:
- "FITC标记" → fluorochromes: ["FITC"]
- "PE、APC双标" → fluorochromes: ["PE", "APC"]
- "三标检测" → 提示用户指定染料

### 细胞标记提取

**模式识别**:
```python
# CD标记
r"(CD\d+[a-z]?)"

# 多个CD标记
r"(CD\d+)\+?(?:\s*[+/]\s*CD\d+)+"

# 特定标记名
r"(IFN-γ|IL-4|TNF-α|Ki67)"
```

**示例**:
- "CD4阳性细胞" → markers: ["CD4"]
- "CD3+CD4+细胞" → markers: ["CD3", "CD4"]
- "CD3/CD4/CD8" → markers: ["CD3", "CD4", "CD8"]

### 活死染料提取

**模式识别**:
```python
r"(DAPI|PI|7-AAD|Zombie|死活|viability)"
```

**示例**:
- "DAPI染色" → viability_dye: "DAPI"
- "PI排除死细胞" → viability_dye: "PI"

### 细胞浓度提取

**模式识别**:
```python
r"(\d+)\s*×\s*10\^?(\d+)\s*cells?/mL"
r"(\d+)\s*万\s*细胞"
```

**示例**:
- "1×10^6 cells/mL" → cell_concentration: "1×10^6 cells/mL"
- "100万细胞" → cell_concentration: "1×10^6 cells/mL"

### 采集细胞数提取

**模式识别**:
```python
r"(\d+)\s*(?:events?|细胞数|采集)"
r"采集\s*(\d+)\s*个\s*events?"
```

**示例**:
- "采集50000 events" → events_to_collect: 50000
- "检测1万个细胞" → events_to_collect: 10000

## 特殊处理规则

### 抗体Panel推断

**CD标记与常用染料映射**:
| 标记 | 推荐染料 | 通道 |
|------|---------|------|
| CD3 | FITC | BL1 |
| CD4 | PE | BL2 |
| CD8 | APC | RL1 |
| CD19 | BV421 | VL1 |
| CD45 | PerCP | BL3 |

### 检测模式推断

| 用户表达 | 模式 |
|---------|------|
| "分选" | sorting |
| "FACS" | sorting |
| "检测" | analysis |
| "分析" | analysis |

### 对照要求推断

| 实验类型 | 必需对照 |
|---------|---------|
| 多色检测 | 单染对照 + FMO |
| 细胞周期 | 未染色对照 |
| 细胞凋亡 | 单染对照 |
| 胞内染色 | Isotype + FMO |

## 验证规则

### 参数合理性检查

```python
# 细胞浓度
assert 1e5 <= concentration <= 1e8  # cells/mL

# 采集细胞数
assert 1000 <= events <= 1e7

# 荧光染料数量（常规流式）
assert 1 <= len(fluorochromes) <= 30

# 染料兼容性检查
validate_laser_compatibility(fluorochromes)
```

### 染料-激光线兼容性

```python
laser_assignment = {
    "FITC": "488 nm",
    "PE": "488/561 nm",
    "APC": "640 nm",
    "BV421": "405 nm",
    "DAPI": "405 nm",
    "PI": "488/561 nm"
}

# 检查染料是否匹配可用激光
for dye in fluorochromes:
    assert dye in laser_assignment
```

### Panel设计验证

```python
# 检查光谱重叠
check_spectral_overlap(fluorochromes)

# 检查激光分配
laser_usage = count_lasers(fluorochromes)
assert max(laser_usage.values()) <= 5  # 单激光最多5色

# 关键标记优先
verify_critical_markers_bright_dyes(markers, fluorochromes)
```

## 默认值应用顺序

1. **用户明确指定** → 直接使用
2. **从上下文推断** → 应用推断值
3. **协议默认值** → 加载对应协议
4. **系统默认值** → 使用最通用默认值

## 典型实验场景

### 场景1: T细胞亚群分析
```
输入: "流式检测CD3+CD4+和CD3+CD8+T细胞"
输出:
  experiment_purpose: immunophenotyping
  mode: analysis
  markers: ["CD3", "CD4", "CD8"]
  fluorochromes: ["FITC", "PE", "APC"]
  events_to_collect: 50000
```

### 场景2: 细胞周期检测
```
输入: "PI染色做细胞周期分析"
输出:
  experiment_purpose: cell_cycle
  mode: analysis
  viability_dye: PI
  fluorochromes: ["PI"]
  events_to_collect: 10000
  notes: "需要乙醇固定和RNase A处理"
```

### 场景3: 细胞凋亡检测
```
输入: "Annexin V-FITC和PI检测凋亡"
输出:
  experiment_purpose: apoptosis
  mode: analysis
  fluorochromes: ["FITC", "PI"]
  markers: ["Annexin V"]
  viability_dye: PI
  analysis: "四象限分析"
```

### 场景4: 细胞分选
```
输入: "FACS分选CD4+CD25+调节性T细胞"
输出:
  experiment_purpose: cell_sorting
  mode: sorting
  markers: ["CD4", "CD25"]
  fluorochromes: ["FITC", "APC"]
  cell_concentration: "1×10^7 cells/mL"
  sort_purity: ">95%"
```

## 常见错误提示

| 问题 | 建议 |
|------|------|
| 染料超过单激光容量 | "建议减少染料数量或使用更多激光线" |
| 缺少必要对照 | "请准备单染对照用于补偿" |
| 细胞浓度过高 | "请稀释至1×10^6-1×10^7 cells/mL" |
| 未指定活死染料 | "建议添加DAPI或PI排除死细胞" |
| 光谱重叠严重 | "建议调整染料组合减少补偿误差" |
