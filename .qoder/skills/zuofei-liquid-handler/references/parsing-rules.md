# ZuoFei Liquid Handler Parsing Rules

## 参数解析规则

### 移液目的提取

**模式识别**:
```python
# 梯度稀释
r"(梯度稀释|serial\s+dilution|倍比稀释)"

# 加样
r"(加样|dispensing|添加到孔板|孔板加样)"

# 液体转移
r"(转移|transfer|从.*?到.*?)"

# 混合
r"(混合|mixing|吹打|混匀)"

# 分装
r"(分装|aliquot|分液)"
```

**示例**:
- "梯度稀释样品" → purpose: "serial_dilution"
- "向96孔板加样" → purpose: "plate_dispensing"
- "从A1转移到B1" → purpose: "liquid_transfer"

### 移液体积提取

**模式识别**:
```python
# 微升
r"(\d+(?:\.\d+)?)\s*(?:μl|ul|微升)"

# 毫升
r"(\d+(?:\.\d+)?)\s*(?:ml|mL|毫升)"

# 每孔体积
r"每孔\s*(\d+(?:\.\d+)?)\s*(?:μl|ul)"
```

**示例**:
- "移取100μl" → volume: "100 μl"
- "加50微升" → volume: "50 μl"
- "每孔200μl" → volume_per_well: "200 μl"
- "0.5 ml" → volume: "500 μl"（单位转换）

### 源/目标位置提取

**模式识别**:
```python
# 单孔
r"([A-Ha-h]\d+)"

# 孔范围
r"([A-Ha-h]\d+)\s*[-:至]\s*([A-Ha-h]\d+)"

# 从X到Y
r"从\s*([A-Ha-h]\d+)\s*(?:转移|移液|加)\s*到\s*([A-Ha-h]\d+)"

# 整列/整行
r"(整列|column|整行|row|全板|full\s+plate)"
```

**示例**:
- "从A1转移到B1" → source: "A1", target: "B1"
- "A1到H1" → source: "A1", target: "H1"
- "整列转移" → transfer_mode: "column"
- "全板加样" → transfer_mode: "full_plate"

### 混合参数提取

**模式识别**:
```python
# 混合次数
r"混合\s*(\d+)\s*(?:次|遍)"
r"吹打\s*(\d+)\s*次"

# 混合方法
r"(上下吹打|aspirate\s+dispense|圆周|circular)"
```

**示例**:
- "混合3次" → mix_cycles: 3
- "上下吹打5次" → mix_cycles: 5, mix_method: "aspirate_dispense"

### 移液模式提取

**模式识别**:
```python
# 精确模式
r"(精确|precise|准确)"

# 快速模式
r"(快速|fast|speed)"

# 粘性模式
r"(粘性|viscous|甘油|粘稠)"

# 反向移液
r"(反向|reverse|挥发性|DMSO|乙醇)"
```

**示例**:
- "精确移液" → pipetting_mode: "precise"
- "快速加样" → pipetting_mode: "fast"
- "移取甘油" → pipetting_mode: "viscous"

### 速度提取

**模式识别**:
```python
r"(慢速|slow|低速)"
r"(中速|medium|正常)"
r"(快速|fast|高速)"
```

**示例**:
- "慢速移液" → speed: "slow"
- "正常速度" → speed: "medium"

## 特殊处理规则

### 吸头类型自动推断

```python
def infer_tip_type(volume_ul):
    if volume_ul <= 10:
        return "10 μl tip"
    elif volume_ul <= 200:
        return "200 μl tip"
    elif volume_ul <= 1000:
        return "1000 μl tip"
    else:
        return None  # 超出量程
```

### 转移模式推断

| 用户表达 | transfer_mode |
|---------|---------------|
| "单个孔" | single |
| "整列" | column |
| "整行" | row |
| "全板"、"所有孔" | full_plate |
| 未指定 | single（默认） |

### 液体类型推断

| 关键词 | 液体类型 | pipetting_mode |
|-------|---------|----------------|
| "甘油" | viscous | viscous |
| "DMSO" | volatile | reverse |
| "乙醇" | volatile | reverse |
| "血清" | protein | precise |
| "细胞" | suspension | precise |
| 水、buffer | aqueous | precise |

### 稀释倍数提取

**模式识别**:
```python
r"(\d+)\s*倍稀释"
r"(\d+)\s*x\s*dilution"
r"稀释比例\s*[\(（](\d+)\s*[:：]\s*\d+[\)）]"
```

**示例**:
- "2倍稀释" → dilution_factor: 2
- "10倍梯度稀释" → dilution_factor: 10
- "1:5稀释" → dilution_factor: 5

## 验证规则

### 参数合理性检查

```python
# 体积范围
assert 0.5 <= volume_ul <= 1000

# 混合次数
assert 0 <= mix_cycles <= 20

# 孔板坐标
assert valid_well_position(position)  # A1-H12 for 96-well

# 源目标不同
assert source != target

# 吸头兼容性
assert volume_in_tip_range(volume_ul, tip_type)
```

### 孔板坐标验证

```python
def valid_well_position(pos):
    """验证96孔板坐标"""
    import re
    match = re.match(r'([A-Ha-h])(\d{1,2})', pos)
    if not match:
        return False
    row = match.group(1).upper()
    col = int(match.group(2))
    return row in 'ABCDEFGH' and 1 <= col <= 12
```

### 兼容性检查

| 条件 | 验证规则 |
|------|---------|
| 体积 > 1000 μl | "超出最大量程，请分多次移液" |
| 粘性液体 + fast模式 | "建议改用viscous模式" |
| 挥发性液体 + 非reverse | "建议使用reverse模式" |
| 混合 + 单通道 | "混合仅对单孔有效" |

## 默认值应用顺序

1. **用户明确指定** → 直接使用
2. **从上下文推断** → 应用推断值
3. **协议默认值** → 加载对应协议
4. **系统默认值** → 使用最通用默认值

## 典型移液场景

### 场景1: ELISA加样
```
输入: "向96孔板每孔加100μl样品"
输出:
  purpose: plate_dispensing
  volume: 100 μl
  transfer_mode: full_plate
  pipetting_mode: precise
  tip_type: 200 μl tip
  target_position: A1:H12
```

### 场景2: 梯度稀释
```
输入: "从A1开始做2倍梯度稀释，100μl"
输出:
  purpose: serial_dilution
  volume: 100 μl
  transfer_mode: column
  pipetting_mode: precise
  mix_cycles: 3
  dilution_factor: 2
  source_position: A1
  target_position: A1:A12
```

### 场景3: 液体转移
```
输入: "从A1转移50μl到B1"
输出:
  purpose: liquid_transfer
  volume: 50 μl
  transfer_mode: single
  source_position: A1
  target_position: B1
  pipetting_mode: precise
```

### 场景4: 粘性液体
```
输入: "移取100μl甘油，慢速"
输出:
  purpose: liquid_transfer
  volume: 100 μl
  pipetting_mode: viscous
  speed: slow
  tip_type: 200 μl tip
```

### 场景5: 混合
```
输入: "A1孔混合5次"
输出:
  purpose: mixing
  target_position: A1
  mix_cycles: 5
  mix_method: aspirate_dispense
```

## 常见错误提示

| 问题 | 建议 |
|------|------|
| 体积超出量程 | "请选择更大规格的吸头或分多次移液" |
| 孔板坐标无效 | "请检查坐标格式（如A1, B12）" |
| 缺少源位置 | "请指定液体来源位置" |
| 缺少目标位置 | "请指定液体目标位置" |
| 混合次数过多 | "建议混合3-5次即可" |
| 粘性液体用快速模式 | "建议改用viscous模式避免挂壁" |
