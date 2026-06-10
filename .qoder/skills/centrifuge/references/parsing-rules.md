# Centrifuge Parsing Rules — 离心机参数解析规则

---

## Keyword → Parameter Mapping

### Purpose Detection

| Keyword | → `purpose` |
|---------|-----------|
| 收集细胞, 沉淀细胞, 收集沉淀 | collect_pellet |
| 取上清, 收集上清, 离心取上清 | collect_supernatant |
| 密度梯度, 梯度离心, Ficoll, Percoll | density_gradient |
| 脱盐, 柱离心 | desalting |

### Speed Detection

| Pattern | Extraction |
|---------|-----------|
| {n}g, {n}×g, {n}rcf | speed: { value: n, unit: "×g" } |
| {n}rpm, {n}转 | speed: { value: n, unit: "rpm" } |
| 低速离心 | speed: { value: 3000, unit: "×g" } |
| 高速离心 | speed: { value: 12000, unit: "×g" } |
| 超速离心 | speed: { value: 100000, unit: "×g" } |

### Temperature Detection

| Pattern | Extraction |
|---------|-----------|
| 4度, 4°C, 冷冻离心 | temperature: 4 |
| 室温, RT | temperature: room |
| {t}°C | temperature: t |

### Brake Detection

| Pattern | Extraction |
|---------|-----------|
| 梯度离心 | brake: off (强制) |
| 减速, 慢减速 | brake: slow |
| 急停 | brake: on |

---

## Context-Aware Inference

### Rule 1: 密度梯度 → brake: off

```
"Ficoll分离PBMC" → purpose: density_gradient, brake: off (强制)
```

### Rule 2: 取上清暗示目的

```
"离心取上清做ELISA" → purpose: collect_supernatant
```

### Rule 3: 温度推断

```
"4度离心" → temperature: 4
无温度描述 + 涉及蛋白/核酸 → temperature: 4 (默认低温)
无温度描述 + 涉及血液分离 → temperature: room
```
