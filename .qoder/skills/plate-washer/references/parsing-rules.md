# Plate Washer Parsing Rules

## 参数解析规则

### 洗涤次数提取

**模式识别**:
```python
# 中文表达
r"洗[板涤]\s*(\d+)\s*(?:次|遍|回)"
r"洗涤\s*(\d+)\s*次"

# 英文表达
r"wash\s+(\d+)\s+times?"
r"(\d+)\s+washes?"
```

**示例**:
- "洗板3次" → wash_cycles: 3
- "洗涤5遍" → wash_cycles: 5
- "wash 3 times" → wash_cycles: 3

### 洗涤液提取

**关键词映射**:
| 用户表达 | 解析结果 |
|---------|---------|
| "用PBS洗" | PBS |
| "PBST洗涤" | PBST |
| "TBST" | TBST |
| "含Tween的PBS" | PBST |
| "PBS+BSA" | PBS + 0.1% BSA |

**上下文推断**:
- 提到"ELISA"但未指定洗涤液 → PBST
- 提到"细胞"但未指定洗涤液 → PBS
- 提到"荧光"但未指定洗涤液 → PBS + 0.1% BSA

### 浸泡时间提取

**模式识别**:
```python
r"浸泡\s*(\d+)\s*(?:秒|s|分钟|min)"
r"soak\s+for\s+(\d+)\s+(?:seconds?|minutes?)"
r"静置\s*(\d+)\s*(?:秒|s)"
```

**单位转换**:
- "浸泡1分钟" → 60 s
- "浸泡30秒" → 30 s
- "浸泡1 min" → 60 s

### 板型提取

**模式识别**:
```python
r"(\d+)\s*(?:-well|孔)"
r"(?:96|384|24)\s*(?:孔板|well)"
```

**示例**:
- "96孔板" → 96-well
- "384-well plate" → 384-well
- "24孔板" → 24-well

### 每孔体积提取

**模式识别**:
```python
r"(\d+(?:\.\d+)?)\s*(?:μl|ul|ml)"
r"(\d+)\s*微升"
```

**示例**:
- "每孔300μl" → 300 μl
- "add 200 ul" → 200 μl

## 特殊处理规则

### 洗涤强度推断

| 用户表达 | 洗涤强度 | 参数调整 |
|---------|---------|---------|
| "轻柔洗涤" | gentle | soak_time: 0, 减少振荡 |
| "剧烈洗涤" | vigorous | 增加volume_per_well |
| "严格洗涤" | stringent | wash_cycles: 5, 0.1% Tween |
| "快速洗" | quick | wash_cycles: 2, no soak |

### 温度推断

| 上下文 | 推断温度 |
|-------|---------|
| "细胞洗涤" | 37°C（预热） |
| "ELISA洗板" | 室温 |
| "4°C冷室洗板" | 4°C |

### 振荡模式推断

| 表达 | 振荡设置 |
|------|---------|
| "振荡洗涤" | shaking: on |
| "静置洗涤" | shaking: off |
| 未指定 | shaking: off（默认） |

## 验证规则

### 参数合理性检查

```python
# 洗涤次数
assert 1 <= wash_cycles <= 10

# 浸泡时间
assert 0 <= soak_time <= 300  # 秒

# 每孔体积（96孔板）
assert 100 <= volume_per_well <= 400  # μl

# 残余体积
assert residual_volume < volume_per_well
```

### 兼容性检查

| 条件 | 验证规则 |
|------|---------|
| 细胞洗涤 | wash_buffer 不应含 Tween-20 |
| ELISA | wash_buffer 应含 Tween-20 |
| 384孔板 | volume_per_well ≤ 100 μl |
| 免疫荧光 | 建议 soak_time ≥ 30 s |

## 默认值应用顺序

1. **用户明确指定** → 直接使用
2. **从上下文推断** → 应用推断值
3. **协议默认值** → 加载对应协议
4. **系统默认值** → 使用最通用默认值
