# Laas Social Security Classification Table

**Full Table Name**: `gold_data_eng_production.laas_social_security_classification`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 5,987

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `partner_id` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `legal_matter_type` | varchar | ✓ | - | - |
| `legal_matter_category` | varchar | ✓ | - | - |
| `justification` | varchar | ✓ | - | - |
| `timestamp` | timestamp(3) | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM gold_data_eng_production.laas_social_security_classification LIMIT 5;
```

| partner_id | claim_id | legal_matter_type | legal_matter_category | justification | timestamp |
| --- | --- | --- | --- | --- | --- |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9c | BPC LOAS | Doença Crônica Incapacitante | O usuário, Alex, relata hérnia de disco, proble... | 2025-05-14 19:20:13.752000 |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9d | OUTROS BENEFÍCIOS | Outros | Não há informações suficientes para determinar ... | 2025-05-14 19:20:07.593000 |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9e | BPC LOAS | Transtorno Mental Grave | O usuário Aparecido tem 62 anos e relata suspei... | 2025-06-08 23:00:17.456000 |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741fa0 | BPC LOAS | Doença Crônica Incapacitante | A usuária Luiza relata ter sofrido 3 aneurismas... | 2025-06-01 23:00:15.991000 |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741fa1 | BPC LOAS | Deficiência Física Permanente | O usuário relata que o filho 'teve fratura expo... | 2025-05-19 23:00:40.595000 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM gold_data_eng_production.laas_social_security_classification;
```

### Recent Data
```sql
SELECT *
FROM gold_data_eng_production.laas_social_security_classification
WHERE timestamp >= current_date - interval '7 days'
ORDER BY timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:15:35 UTC*
*Source: gold_data_eng_production.laas_social_security_classification*
