# Centrifuge Protocols — 离心机常用实验协议

---

## Protocol: 细胞收集

| Parameter | Default |
|-----------|---------|
| `purpose` | collect_pellet |
| `speed` | 300 ×g |
| `duration` | 5 |
| `temperature` | 4 |
| `rotor_type` | swing_bucket |
| `tube_type` | 15ml |
| `brake` | on |

**适用**: 贴壁细胞消化后收集、悬浮细胞收集

---

## Protocol: 收集上清

| Parameter | Default |
|-----------|---------|
| `purpose` | collect_supernatant |
| `speed` | 3000 ×g |
| `duration` | 10 |
| `temperature` | 4 |
| `rotor_type` | fixed_angle |
| `brake` | on |

**适用**: 细胞裂解液澄清、去除细胞碎片

---

## Protocol: 核酸提取离心

| Parameter | Default |
|-----------|---------|
| `purpose` | collect_supernatant |
| `speed` | 12000 ×g |
| `duration` | 15 |
| `temperature` | 4 |
| `tube_type` | 1.5ml |
| `brake` | on |

**适用**: DNA/RNA提取过程中的有机相分离

---

## Protocol: 密度梯度离心

| Parameter | Default |
|-----------|---------|
| `purpose` | density_gradient |
| `speed` | 视梯度介质 |
| `duration` | 视分离目标 |
| `temperature` | 4 |
| `rotor_type` | swing_bucket |
| `brake` | off (关键！) |

**适用**: 细胞器分离、外泌体分离、单核细胞分离

**注意**: 减速时必须关闭刹车(brake: off)，否则会破坏梯度。
