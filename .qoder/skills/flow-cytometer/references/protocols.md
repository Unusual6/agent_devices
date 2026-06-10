# Flow Cytometer Protocols

## 预设流式协议

### T Cell Subset Analysis
**用途**: T细胞亚群分析（CD3/CD4/CD8）

```yaml
protocol_name: "T Cell Subset"
experiment_purpose: "immunophenotyping"
mode: "analysis"
fluorochromes: ["FITC", "PE", "APC"]
markers: ["CD3", "CD4", "CD8"]
viability_dye: "DAPI"
cell_concentration: "1×10^6 cells/mL"
events_to_collect: 50000
panel:
  - marker: "CD3"
    fluorochrome: "FITC"
    channel: "BL1 (530/30)"
  - marker: "CD4"
    fluorochrome: "PE"
    channel: "BL2 (585/42)"
  - marker: "CD8"
    fluorochrome: "APC"
    channel: "RL1 (660/20)"
notes:
  - "设置FMO对照"
  - "采集50,000 events"
  - "淋巴细胞门设CD3+"
```

### Cell Cycle Analysis
**用途**: 细胞周期检测（PI染色）

```yaml
protocol_name: "Cell Cycle"
experiment_purpose: "cell_cycle"
mode: "analysis"
fluorochromes: ["PI"]
markers: []
viability_dye: "PI"
staining_protocol: "Ethanol fixation + PI/RNase A"
cell_concentration: "1×10^6 cells/mL"
events_to_collect: 10000
notes:
  - "70%乙醇固定过夜"
  - "PI染色前加RNase A"
  - "分析G0/G1, S, G2/M期"
  - "需要单参数直方图"
```

### Apoptosis Detection (Annexin V/PI)
**用途**: 细胞凋亡检测

```yaml
protocol_name: "Apoptosis"
experiment_purpose: "apoptosis"
mode: "analysis"
fluorochromes: ["FITC", "PI"]
markers: ["Annexin V"]
viability_dye: "PI"
cell_concentration: "1×10^6 cells/mL"
events_to_collect: 10000
staining_protocol: "Annexin V-FITC + PI in binding buffer"
quadrants:
  - "Annexin V- / PI-": "Viable"
  - "Annexin V+ / PI-": "Early apoptosis"
  - "Annexin V+ / PI+": "Late apoptosis"
  - "Annexin V- / PI+": "Necrotic"
notes:
  - "操作轻柔，避免人为凋亡"
  - "1小时内检测"
  - "设置单染对照"
```

### Cell Sorting (FACS)
**用途**: 荧光激活细胞分选

```yaml
protocol_name: "FACS Sorting"
experiment_purpose: "cell_sorting"
mode: "sorting"
fluorochromes: ["FITC", "APC"]
markers: ["CD4", "CD25"]
viability_dye: "DAPI"
cell_concentration: "1×10^7 cells/mL"
sort_purity: ">95%"
sort_speed: "Single cell mode"
collection_tube: "FBS-coated"
notes:
  - "分选前过滤(40 μm)"
  - "保持低温(4°C)"
  - "分选后验证纯度"
  - "无菌操作"
```

### Stem Cell Phenotyping
**用途**: 干细胞表型分析

```yaml
protocol_name: "Stem Cell"
experiment_purpose: "immunophenotyping"
mode: "analysis"
fluorochromes: ["BV421", "FITC", "PE", "APC"]
markers: ["CD34", "CD45", "CD133", "CD90"]
viability_dye: "DAPI"
cell_concentration: "1×10^6 cells/mL"
events_to_collect: 100000
gating_strategy:
  - "Live cells (DAPI-)"
  - "CD45+ hematopoietic"
  - "CD34+ stem cells"
  - "CD133+ primitive"
notes:
  - "稀有细胞，多采集events"
  - "设置严格对照"
  - "新鲜样品最佳"
```

### Intracellular Cytokine Staining
**用途**: 胞内细胞因子染色

```yaml
protocol_name: "Intracellular Cytokine"
experiment_purpose: "immunophenotyping"
mode: "analysis"
fluorochromes: ["FITC", "PE", "APC"]
markers: ["CD3", "IFN-γ", "IL-4"]
surface_markers: ["CD3"]
intracellular_markers: ["IFN-γ", "IL-4"]
viability_dye: "DAPI"
staining_protocol: "Surface stain → Fix/Perm → Intracellular stain"
cell_concentration: "1×10^6 cells/mL"
events_to_collect: 50000
notes:
  - "先染表面标记"
  - "固定破膜后染胞内"
  - "设置FMO对照"
  - "刺激后4-6小时检测"
```

### B Cell Immunophenotyping
**用途**: B细胞免疫分型

```yaml
protocol_name: "B Cell Panel"
experiment_purpose: "immunophenotyping"
mode: "analysis"
fluorochromes: ["BV421", "FITC", "PE", "PerCP", "APC"]
markers: ["CD19", "CD20", "CD27", "IgD", "CD38"]
viability_dye: "DAPI"
cell_concentration: "1×10^6 cells/mL"
events_to_collect: 50000
notes:
  - "区分naive/memory B细胞"
  - "CD27+IgD- = memory"
  - "CD38high = plasmablast"
```

## 协议选择指南

| 实验类型 | 推荐协议 | 关键参数 |
|---------|---------|---------|
| T细胞分析 | T Cell Subset | CD3/CD4/CD8, 3-color |
| 细胞周期 | Cell Cycle | PI染色, 10K events |
| 细胞凋亡 | Apoptosis | Annexin V/PI, 四象限 |
| 细胞分选 | FACS Sorting | 高浓度, 单细胞模式 |
| 干细胞 | Stem Cell | CD34/CD133, 100K events |
| 胞内因子 | Intracellular Cytokine | 固定破膜 |
| B细胞 | B Cell Panel | 5-color panel |

## 标准操作流程

### 流式检测流程
1. **样品准备**
   - 单细胞悬液
   - 过滤去除团块
   - 调整浓度

2. **抗体染色**
   - 加Fc受体阻断剂
   - 加抗体混合液
   - 4°C避光孵育20-30 min

3. **洗涤**
   - 加2 mL缓冲液
   - 离心300g, 5 min
   - 重悬于500 μL缓冲液

4. **活死染色**（可选）
   - 加DAPI或PI
   - 立即上机

5. **上机检测**
   - 设置对照
   - 调整电压
   - 补偿校准
   - 采集数据

### 细胞分选流程
1. **分选前准备**
   - 过滤样品(40 μm)
   - 高浓度重悬
   - 预冷收集管

2. **仪器准备**
   - 液鞘压力稳定
   - 喷嘴校准
   - 纯度验证

3. **分选执行**
   - 设置分选门
   - 单细胞模式
   - 低温操作

4. **分选后验证**
   - 纯度检测
   - 细胞活性
   - 下游实验
