# Flow Cytometer Parameters

## 核心参数定义

### experiment_purpose (实验目的)
- **类型**: string
- **常用选项**:
  - `flow_analysis`: 流式检测
  - `cell_sorting`: 细胞分选
  - `cell_cycle`: 细胞周期
  - `apoptosis`: 细胞凋亡
  - `immunophenotyping`: 免疫分型

### mode (检测模式)
- **类型**: string
- **选项**: 
  - `analysis`: 仅检测分析
  - `sorting`: 细胞分选（FACS）
- **默认**: `analysis`

### fluorochromes (荧光染料)
- **类型**: list of strings
- **常用染料**:

| 染料 | 激发波长 (nm) | 发射波长 (nm) | 激光线 |
|------|--------------|--------------|--------|
| FITC | 495 | 519 | 488 nm (Blue) |
| PE | 496, 566 | 576 | 488/561 nm |
| PerCP | 482 | 675 | 488 nm |
| PE-Cy7 | 496, 566 | 780 | 488/561 nm |
| APC | 650 | 661 | 640 nm (Red) |
| APC-Cy7 | 650 | 778 | 640 nm |
| BV421 | 405 | 421 | 405 nm (Violet) |
| DAPI | 358 | 461 | 405 nm |
| PI | 535 | 617 | 488/561 nm |

### markers (细胞标记)
- **类型**: list of strings
- **常用标记**:
  - T细胞: CD3, CD4, CD8, CD25
  - B细胞: CD19, CD20
  - NK细胞: CD16, CD56
  - 干细胞: CD34, CD45
  - 活化标记: CD69, CD25, CD71

### viability_dye (活死染料)
- **类型**: string
- **常用选项**:
  - `DAPI`: 核酸染料，固定后使用
  - `PI`: 碘化丙啶，不能用于活细胞
  - `7-AAD`: 活细胞排除染料
  - `Zombie dye`: 活死染料（固定兼容）
  - `none`: 不使用

### cell_concentration (细胞浓度)
- **类型**: string
- **推荐范围**: 1×10^6 - 1×10^7 cells/mL
- **分选浓度**: 5×10^6 - 2×10^7 cells/mL

### events_to_collect (采集细胞数)
- **类型**: integer
- **典型值**: 
  - 简单检测: 10,000 events
  - 稀有细胞: 100,000+ events
  - 分选: 根据需求

## 激光器配置

### 标准4激光配置

| 激光 | 波长 (nm) | 功率 (mW) | 适用染料 |
|------|----------|----------|---------|
| Violet | 405 | 50-100 | BV421, BV510, DAPI |
| Blue | 488 | 20-50 | FITC, PE, PerCP |
| Yellow-Green | 561 | 20-50 | PE, mCherry, PI |
| Red | 640 | 20-40 | APC, APC-Cy7 |

### 检测通道（滤光片）

| 通道 | 滤光片 | 常用染料 |
|------|--------|---------|
| BL1 | 530/30 | FITC, GFP |
| BL2 | 585/42 | PE |
| BL3 | 670/30 | PerCP, PE-Cy5 |
| RL1 | 660/20 | APC |
| RL2 | 780/60 | APC-Cy7, PE-Cy7 |
| VL1 | 450/50 | BV421, DAPI |

## 荧光补偿

### 补偿原理
- 荧光光谱重叠需要补偿
- 使用单染对照计算补偿矩阵
- FMO (Fluorescence Minus One) 对照设门

### 必需对照

| 对照类型 | 用途 |
|---------|------|
| 未染色 | 设置阴性对照 |
| 单染 | 计算补偿 |
| FMO | 准确设门 |
| Isotype | 非特异结合对照 |

## Panel设计原则

### 多色Panel设计规则
1. **亮度匹配**: 强表达抗原用暗染料，弱表达用亮染料
2. **避免光谱重叠**: 减少补偿误差
3. **激光平衡**: 分散到不同激光线
4. **关键标记优先**: 重要标记用稳定染料

### 常见Panel配置

#### 3-Color T Cell Panel
```
CD3-FITC (BL1)
CD4-PE (BL2)
CD8-APC (RL1)
```

#### 6-Color Immunophenotyping
```
CD3-BV421 (VL1)
CD19-FITC (BL1)
CD4-PE (BL2)
CD8-PerCP (BL3)
CD45-PE-Cy7 (RL2)
CD14-APC (RL1)
```
