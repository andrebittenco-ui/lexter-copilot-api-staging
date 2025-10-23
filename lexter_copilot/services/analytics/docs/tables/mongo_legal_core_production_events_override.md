# Mongo Legal Core Production Events Override Table

**Full Table Name**: `ftran_google_sheets.mongo_legal_core_production_events_override`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 187

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `reason` | varchar | ✓ | - | - |
| `event_id` | varchar | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `operation_reason` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `event_name` | varchar | ✓ | - | - |
| `created_at` | varchar | ✓ | - | - |
| `category` | varchar | ✓ | - | - |
| `operation` | varchar | ✓ | - | - |
| `reason_details` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.mongo_legal_core_production_events_override LIMIT 5;
```

| _row | _fivetran_synced | reason | event_id | partner_id | operation_reason | claim_id | event_name | created_at | category | operation | reason_details |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 91 | 2025-07-07 18:54:21.002000+00:00 | Requerente não responsivo | 68688a92c75c2baa6ffc8bfc | 68499de774ee334b8f741f98 | Ajustar para abandonado em 16/Maio | 6849e5765e45df3740aa5150 | 14_to_ABANDONED | 2025-07-03 9:19:10 | CLAIM_STAGE_CHANGED | delete | NULL |
| 22 | 2025-07-07 18:54:21.001000+00:00 | NULL | 685c1c8e0fabc7dde77e15b0 | 68499de774ee334b8f741f98 | excluir evento | 6849d7fda532450c5ee8047d | 12_to_IN_JUDICIAL_EXECUTION | 2025-06-25 12:58:06 | CLAIM_STAGE_CHANGED | delete | NULL |
| 140 | 2025-07-07 18:54:21.002000+00:00 | NULL | 68596e53422be647a763814d | 68499de774ee334b8f741f98 | Corrigir data de protocolação para 28/Maio | 6849f57a5e45df3740aba91f | 05_to_IN_ADMINISTRATIVE_PROCESS | 2025-06-07 12:09:45 | CLAIM_STAGE_CHANGED | delete | NULL |
| 59 | 2025-07-07 18:54:21.001000+00:00 | Chat abandonado | 68596d23422be647a7636645 | 68499de774ee334b8f741f98 | Corrigir data de abandono para 19/Maio | 6849dee4a532450c5ee89051 | 14_to_ABANDONED | 2025-05-20 9:58:04 | CLAIM_STAGE_CHANGED | delete | NULL |
| 177 | 2025-07-07 18:54:21.003000+00:00 | NULL | 68654d0260dd0df22dcddddb | 68499de774ee334b8f741f98 | Lia considerou contato assinado errado | 685f219acf1aebc859063590 | 02_to_COMMERCIAL_CLOSURE | 2025-07-02 12:15:15 | CLAIM_STAGE_CHANGED | delete | NULL |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.mongo_legal_core_production_events_override;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.mongo_legal_core_production_events_override
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:11:32 UTC*
*Source: ftran_google_sheets.mongo_legal_core_production_events_override*
