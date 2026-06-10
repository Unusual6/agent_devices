# Particle Analyzer Protocols

## 预设测量协议

### Standard DLS Measurement
**用途**: 标准纳米颗粒粒径测量

```yaml
protocol_name: "Standard DLS"
measurement_mode: "DLS"
sample_type: "nanoparticle"
dispersant: "water"
temperature: 25
equilibration_time: "2 min"
measurement_runs: 3
sample_concentration: "0.5 mg/mL"
expected_size_range: "10-1000 nm"
notes:
  - "样品需0.22 μm过滤"
  - "避免气泡"
  - "浓度过高需稀释"
```

### Protein Aggregation Analysis
**用途**: 蛋白质聚集检测

```yaml
protocol_name: "Protein Aggregation"
measurement_mode: "DLS"
sample_type: "protein"
dispersant: "PBS"
temperature: 25
equilibration_time: "3 min"
measurement_runs: 5
sample_concentration: "1-5 mg/mL"
expected_size_range: "5-100 nm"
notes:
  - "低浓度测量，避免多重散射"
  - "关注PDI值判断聚集程度"
  - "建议过滤去除灰尘"
```

### Liposome Characterization
**用途**: 脂质体完整表征

```yaml
protocol_name: "Liposome Full"
measurement_mode: "DLS + Zeta"
sample_type: "liposome"
dispersant: "PBS"
temperature: 25
equilibration_time: "2 min"
measurement_runs: 3
sample_concentration: "0.2 mg/mL"
expected_size_range: "50-200 nm"
notes:
  - "先测DLS，再测Zeta"
  - "脂质体易聚集，新鲜制备"
  - "记录PDI和Zeta电位"
```

### Zeta Potential Only
**用途**: 仅测量Zeta电位

```yaml
protocol_name: "Zeta Only"
measurement_mode: "Zeta"
sample_type: "nanoparticle"
dispersant: "water"
temperature: 25
equilibration_time: "2 min"
measurement_runs: 3
sample_concentration: "0.05 mg/mL"
notes:
  - "低浓度测量"
  - "确保电导率适中"
  - "记录pH值"
```

### Temperature Ramp Study
**用途**: 温度梯度研究（相变检测）

```yaml
protocol_name: "Temperature Ramp"
measurement_mode: "DLS"
sample_type: "nanoparticle"
dispersant: "water"
temperature_range: [20, 25, 30, 35, 40, 45, 50]
equilibration_time: "5 min"
measurement_runs: 2
notes:
  - "每温度点平衡5分钟"
  - "观察粒径随温度变化"
  - "适用于温敏材料"
```

### Exosome Analysis
**用途**: 外泌体粒径分析

```yaml
protocol_name: "Exosome"
measurement_mode: "DLS"
sample_type: "exosome"
dispersant: "PBS"
temperature: 37
equilibration_time: "3 min"
measurement_runs: 3
sample_concentration: "10^8-10^9 particles/mL"
expected_size_range: "30-150 nm"
notes:
  - "外泌体较小，需高灵敏度"
  - "生理温度测量"
  - "注意区分蛋白聚集体"
```

### High Concentration Sample
**用途**: 高浓度样品测量（需稀释）

```yaml
protocol_name: "High Conc Dilution"
measurement_mode: "DLS"
sample_type: "nanoparticle"
dispersant: "water"
temperature: 25
dilution_factor: "1:10 to 1:100"
equilibration_time: "2 min"
measurement_runs: 3
notes:
  - "必须稀释至合适浓度"
  - "使用相同分散介质稀释"
  - "记录稀释倍数"
```

## 协议选择指南

| 样品类型 | 推荐协议 | 关键参数 |
|---------|---------|---------|
| 标准纳米颗粒 | Standard DLS | 0.5 mg/mL, 3 runs |
| 蛋白质 | Protein Aggregation | 1-5 mg/mL, 5 runs |
| 脂质体 | Liposome Full | DLS+Zeta, 0.2 mg/mL |
| Zeta电位 | Zeta Only | 0.05 mg/mL |
| 外泌体 | Exosome | 37°C, 30-150 nm |
| 温度研究 | Temperature Ramp | 多点测量 |
| 高浓度 | High Conc Dilution | 需稀释 |

## 测量流程

### DLS标准流程
1. 准备样品（过滤、稀释）
2. 设置参数（温度、介质）
3. 温度平衡（2-5 min）
4. 执行测量（3-5次）
5. 分析结果（粒径、PDI）

### Zeta电位标准流程
1. 准备样品（低浓度）
2. 插入Zeta电极
3. 温度平衡
4. 执行测量（3次）
5. 分析结果（Zeta电位、电导率）
