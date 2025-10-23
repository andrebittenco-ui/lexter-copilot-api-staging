# Partners Table

**Full Table Name**: `silver_mongo_legal_core_production.partners`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 4

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `activity_areas` | varchar | ✓ | - | - |
| `cnpj` | varchar | ✓ | - | - |
| `name` | varchar | ✓ | - | - |
| `status` | varchar | ✓ | - | - |
| `partnership_type` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.partners LIMIT 5;
```

| _id | activity_areas | cnpj | name | status | partnership_type |
| --- | --- | --- | --- | --- | --- |
| 68499de774ee334b8f741f98 | ["SOCIAL_SECURITY"] | 12357031000183 | Carreira Advogados | ACTIVE | lexter_operated |
| 684ad9c979804ce9e1e7ad71 | ["SOCIAL_SECURITY"] | 14851674000104 | Tech Demo | ACTIVE | lexter_operated |
| 6866b285fd0185fb5bd22194 | ["SOCIAL_SECURITY"] | 37727974000181 | Lexter | ACTIVE | nan |
| 686d85acd315263efd54bc8e | ["SOCIAL_SECURITY"] | 36834326000161 | Lara Advogados | ACTIVE | partner_operated |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.partners;
```


---

*Documentation generated on 2025-07-15 21:25:12 UTC*
*Source: silver_mongo_legal_core_production.partners*
