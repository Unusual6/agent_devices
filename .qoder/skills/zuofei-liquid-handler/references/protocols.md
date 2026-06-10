# ZuoFei Liquid Handler Protocols

## 预设移液协议

### ELISA Plate Dispensing
**用途**: ELISA孔板加样

```yaml
protocol_name: "ELISA Dispensing"
purpose: "plate_dispensing"
volume: "100 μl"
transfer_mode: "full_plate"
pipetting_mode: "precise"
tip_type: "200 μl tip"
speed: "medium"
mix_cycles: 0
source_position: "reservoir"
target_position: "A1:H12"
notes:
  - "加样前润洗吸头"
  - "避免产生气泡"
  - "从A1开始逐孔加样"
  - "加样后检查均匀性"
```

### Serial Dilution
**用途**: 梯度稀释（2倍稀释）

```yaml
protocol_name: "Serial Dilution 2x"
purpose: "serial_dilution"
volume: "100 μl"
transfer_mode: "column"
pipetting_mode: "precise"
tip_type: "200 μl tip"
speed: "medium"
mix_cycles: 3
dilution_factor: 2
steps:
  - "在A1加入200 μl原液"
  - "在A2-A12各加入100 μl稀释液"
  - "从A1移取100 μl到A2，混合3次"
  - "从A2移取100 μl到A3，混合3次"
  - "依次类推至A12"
notes:
  - "每次移液前润洗吸头"
  - "充分混合确保均匀"
  - "最后一孔弃去100 μl"
```

### Liquid Transfer (Single Well)
**用途**: 单孔液体转移

```yaml
protocol_name: "Single Well Transfer"
purpose: "liquid_transfer"
volume: "50 μl"
transfer_mode: "single"
pipetting_mode: "precise"
tip_type: "200 μl tip"
speed: "medium"
mix_cycles: 0
source_position: "A1"
target_position: "B1"
notes:
  - "确认源孔有足够液体"
  - "转移后检查残留"
  - "避免交叉污染"
```

### Mixing
**用途**: 孔内混合

```yaml
protocol_name: "Well Mixing"
purpose: "mixing"
volume: "200 μl"
transfer_mode: "single"
pipetting_mode: "precise"
tip_type: "200 μl tip"
speed: "medium"
mix_cycles: 5
mix_method: "aspirate_dispense"
target_position: "A1"
notes:
  - "吸头浸入液面下2-3 mm"
  - "上下吹打5次"
  - "避免产生气泡"
  - "混合后静置10秒"
```

### Sample Aliquoting
**用途**: 样品分装

```yaml
protocol_name: "Sample Aliquot"
purpose: "aliquoting"
volume: "100 μl"
transfer_mode: "column"
pipetting_mode: "precise"
tip_type: "200 μl tip"
speed: "slow"
mix_cycles: 2
source_position: "reservoir"
target_position: "A1:A12"
notes:
  - "分装前混合均匀"
  - "每孔分装100 μl"
  - "避免气泡产生"
  - "标记分装孔"
```

### Column Transfer
**用途**: 整列转移

```yaml
protocol_name: "Column Transfer"
purpose: "liquid_transfer"
volume: "200 μl"
transfer_mode: "column"
pipetting_mode: "precise"
tip_type: "200 μl tip"
speed: "medium"
mix_cycles: 0
source_position: "A1:A12"
target_position: "B1:B12"
notes:
  - "使用多通道吸头"
  - "整列同时转移"
  - "检查每孔液面"
  - "避免交叉污染"
```

### Viscous Liquid Handling
**用途**: 粘性液体移液（如甘油）

```yaml
protocol_name: "Viscous Liquid"
purpose: "liquid_transfer"
volume: "100 μl"
transfer_mode: "single"
pipetting_mode: "viscous"
tip_type: "200 μl tip"
speed: "slow"
mix_cycles: 3
pre_wet: true
notes:
  - "使用粘性模式"
  - "慢吸慢放"
  - "移液前润洗3次"
  - "停留1秒后退出吸头"
  - "检查挂壁情况"
```

### Reverse Pipetting
**用途**: 反向移液（挥发性液体）

```yaml
protocol_name: "Reverse Pipetting"
purpose: "liquid_transfer"
volume: "50 μl"
transfer_mode: "single"
pipetting_mode: "reverse"
tip_type: "200 μl tip"
speed: "medium"
mix_cycles: 0
notes:
  - "先吸取过量液体"
  - "排出设定体积"
  - "剩余液体返回源孔"
  - "适用于DMSO、乙醇等"
```

### Plate Replication
**用途**: 孔板复制（源板→目标板）

```yaml
protocol_name: "Plate Replication"
purpose: "plate_dispensing"
volume: "50 μl"
transfer_mode: "full_plate"
pipetting_mode: "precise"
tip_type: "200 μl tip"
speed: "medium"
mix_cycles: 0
source_position: "Plate A (A1:H12)"
target_position: "Plate B (A1:H12)"
notes:
  - "逐列复制"
  - "每列更换吸头"
  - "确认源板孔位对应"
  - "复制后验证"
```

## 协议选择指南

| 实验类型 | 推荐协议 | 关键参数 |
|---------|---------|---------|
| ELISA加样 | ELISA Dispensing | 100 μl, full_plate |
| 梯度稀释 | Serial Dilution | 100 μl, 混合3次 |
| 单孔转移 | Single Well Transfer | 50 μl, precise |
| 孔内混合 | Well Mixing | 混合5次 |
| 样品分装 | Sample Aliquot | 100 μl, column |
| 整列转移 | Column Transfer | 200 μl, column |
| 粘性液体 | Viscous Liquid | viscous模式, slow |
| 挥发性液体 | Reverse Pipetting | reverse模式 |
| 孔板复制 | Plate Replication | full_plate |

## 标准操作流程

### 移液前准备
1. **检查设备**
   - 确认移液站在线
   - 检查吸头安装
   - 校准移液体积

2. **准备液体**
   - 液体温度平衡
   - 混合均匀
   - 去除气泡

3. **设置参数**
   - 选择协议
   - 确认体积
   - 设置源/目标位置

### 移液执行
1. **吸头润洗**（可选）
   - 吸取液体
   - 排出液体
   - 重复2-3次

2. **吸取液体**
   - 垂直浸入液面
   - 缓慢吸取
   - 停留1秒

3. **转移液体**
   - 移动到目标位置
   - 缓慢排出
   - 停留1秒

4. **混合**（如需要）
   - 上下吹打
   - 指定次数
   - 避免气泡

### 移液后处理
1. **检查质量**
   - 检查残留
   - 确认体积
   - 检查气泡

2. **清理**
   - 废弃吸头
   - 清洁工作区
   - 记录操作
