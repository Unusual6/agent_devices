# Equipment Configuration Guide

This directory contains equipment skill definitions. Each equipment has its own subdirectory with metadata and reference documents.

## Directory Structure

```
.qoder/skills/
├── microplate-reader/
│   ├── equipment.yaml          # Equipment metadata (keywords, categories)
│   ├── SKILL.md                # Skill description and instructions
│   └── references/
│       ├── parameters.md       # Parameter definitions
│       ├── protocols.md        # Protocol defaults
│       └── parsing-rules.md    # Parsing rules
├── pcr-thermal-cycler/
│   ├── equipment.yaml
│   ├── SKILL.md
│   └── references/
├── centrifuge/
│   ├── equipment.yaml
│   ├── SKILL.md
│   └── references/
└── spectrophotometer/
    ├── equipment.yaml
    ├── SKILL.md
    └── references/
```

## Equipment Metadata Format

Each equipment directory must contain one of these metadata files:

### Option 1: `equipment.yaml` (Recommended)

```yaml
name: my-equipment
description: Equipment description

primary_keywords:
  - keyword1
  - keyword2

secondary_keywords:
  - keyword3
  - keyword4

categories:
  - category1
  - category2

conflicting_equipment:
  - other-equipment

typical_experiments:
  - experiment1
  - experiment2
```

### Option 2: `equipment.json`

```json
{
  "name": "my-equipment",
  "description": "Equipment description",
  "primary_keywords": ["keyword1", "keyword2"],
  "secondary_keywords": ["keyword3", "keyword4"],
  "categories": ["category1", "category2"],
  "conflicting_equipment": ["other-equipment"],
  "typical_experiments": ["experiment1", "experiment2"]
}
```

### Option 3: SKILL.md Frontmatter (Legacy)

```markdown
---
name: my-equipment
type: equipment
description: Equipment description
primary_keywords: keyword1, keyword2
secondary_keywords: keyword3, keyword4
categories: category1, category2
conflicting_equipment: other-equipment
---
```

## Keyword Matching

- **Primary keywords**: High confidence matches (+3 score)
- **Secondary keywords**: Lower confidence matches (+1 score)
- **Categories**: Medium confidence matches (+2 score)

## Adding New Equipment

1. Create a new directory: `.qoder/skills/my-equipment/`
2. Add `equipment.yaml` with metadata
3. Add `SKILL.md` with skill instructions
4. Add reference documents in `references/` subdirectory

The equipment will be automatically discovered and registered.
