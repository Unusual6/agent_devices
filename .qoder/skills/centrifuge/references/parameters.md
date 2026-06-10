# Centrifuge Parameters — 离心机参数定义

---

## Parameter Overview

| # | Parameter | Key | Type | Required | Default | Description |
|---|-----------|-----|------|----------|---------|-------------|
| 1 | 离心目的 | `purpose` | enum | ✅ | — | collect_pellet / collect_supernatant / density_gradient / desalting |
| 2 | 转速 | `speed` | object | ✅ | — | { value, unit: "rpm" / "×g" } |
| 3 | 时间 | `duration` | int (min) | ✅ | — | 离心时间 |
| 4 | 温度 | `temperature` | float (°C) | ❌ | room | 离心温度 |
| 5 | 转子类型 | `rotor_type` | enum | ❌ | swing_bucket | swing_bucket / fixed_angle / vertical |
| 6 | 离心管规格 | `tube_type` | enum | ❌ | 1.5ml | 1.5ml / 15ml / 50ml / plate / custom |
| 7 | 减速模式 | `brake` | enum | ❌ | on | on / off / slow (梯度离心用off或slow) |
| 8 | 样品类型 | `sample_type` | string | ❌ | — | 细胞/血液/组织裂解液等 |

---

## 转速说明

**rpm vs ×g (RCF) 换算公式：**

```
RCF = 1.118 × 10⁻⁵ × r × n²
```
其中 r = 旋转半径(cm), n = 转速(rpm)

**常用离心参数参考：**

| 用途 | 转速 | 时间 | 温度 |
|------|------|------|------|
| 细胞收集 | 300 ×g | 5 min | 4°C |
| 收集上清 | 3000 ×g | 10 min | 4°C |
| 蛋白沉淀 | 12000 ×g | 15 min | 4°C |
| 核酸沉淀 | 12000-15000 ×g | 15-30 min | 4°C |
| 细胞器分离 | 100000 ×g | 60 min | 4°C |
| 密度梯度 | 视梯度介质 | 视分离目标 | 4°C |
| 血液分离 | 2000 ×g | 10 min | RT |

---

## Parameter Validation Rules

1. 超速离心 (>30000 rpm) 需要专用转子
2. 密度梯度离心必须用 brake: off 或 slow
3. 4°C离心需冷冻离心机
4. 转速 + 转子类型必须兼容
5. 离心管规格决定最大转速
