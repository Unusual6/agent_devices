# Plate Washer Protocols

## 预设洗板协议

### ELISA Standard Wash
**用途**: 标准ELISA实验洗板

```yaml
protocol_name: "ELISA Standard"
wash_cycles: 3
wash_buffer: "PBST (PBS + 0.05% Tween-20)"
volume_per_well: "300 μl"
soak_time: "30 s"
residual_volume: "50 μl"
plate_type: "96-well"
notes:
  - "确保洗板针完全插入孔底"
  - "最后一拍干去除残余液体"
  - "避免孔间交叉污染"
```

### Cell Wash
**用途**: 细胞培养洗涤（去除培养基、试剂等）

```yaml
protocol_name: "Cell Wash"
wash_cycles: 2
wash_buffer: "PBS (pre-warmed to 37°C)"
volume_per_well: "200 μl"
soak_time: "0 s"
residual_volume: "50 μl"
plate_type: "96-well"
notes:
  - "动作轻柔，避免细胞脱落"
  - "PBS需预热至37°C"
  - "不使用Tween-20"
```

### Immunofluorescence Wash
**用途**: 免疫荧光染色洗板

```yaml
protocol_name: "IF Wash"
wash_cycles: 3
wash_buffer: "PBS + 0.1% BSA"
volume_per_well: "300 μl"
soak_time: "60 s"
residual_volume: "50 μl"
plate_type: "96-well"
notes:
  - "延长浸泡时间减少背景"
  - "避光操作"
  - "最后一次洗涤后尽快封片"
```

### Stringent Wash
**用途**: 严格洗涤（高背景时）

```yaml
protocol_name: "Stringent Wash"
wash_cycles: 5
wash_buffer: "PBST (PBS + 0.1% Tween-20)"
volume_per_well: "350 μl"
soak_time: "120 s"
residual_volume: "30 μl"
plate_type: "96-well"
notes:
  - "增加Tween-20浓度至0.1%"
  - "延长浸泡时间"
  - "增加洗涤次数"
```

### Quick Wash
**用途**: 快速洗涤（低背景实验）

```yaml
protocol_name: "Quick Wash"
wash_cycles: 2
wash_buffer: "PBS"
volume_per_well: "250 μl"
soak_time: "0 s"
residual_volume: "80 μl"
plate_type: "96-well"
notes:
  - "无浸泡，快速完成"
  - "适用于低背景实验"
  - "减少实验时间"
```

## 协议选择指南

| 实验类型 | 推荐协议 | 关键参数 |
|---------|---------|---------|
| 标准ELISA | ELISA Standard | 3 cycles, PBST, 30s soak |
| 细胞处理 | Cell Wash | 2 cycles, PBS, no soak |
| 免疫荧光 | IF Wash | 3 cycles, PBS+BSA, 60s soak |
| 高背景问题 | Stringent Wash | 5 cycles, 0.1% Tween, 120s soak |
| 快速检测 | Quick Wash | 2 cycles, PBS, no soak |
