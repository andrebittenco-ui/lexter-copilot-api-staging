# Laas Stage Events Table

**Full Table Name**: `gold_data_eng_production.laas_stage_events`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 15,195

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `partner_id` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `category` | varchar | ✓ | - | - |
| `event_name` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `reason` | varchar | ✓ | - | - |
| `reason_details` | varchar | ✓ | - | - |
| `source` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM gold_data_eng_production.laas_stage_events LIMIT 5;
```

| partner_id | claim_id | category | event_name | created_at | reason | reason_details | source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9c | CLAIM_CREATED | 01_to_SCREENING | 2025-05-05 22:46:21.311000 | Cliente optou por não receber mais mensagens | NULL | silver_mongo_legal_core_production |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9c | CLAIM_STAGE_CHANGED | 14_to_ABANDONED | 2025-06-23 11:46:44.015000 | Cliente optou por não receber mais mensagens | NULL | silver_mongo_legal_core_production |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9d | CLAIM_CREATED | 01_to_SCREENING | 2025-05-01 09:19:04.387000 | Abandonado pelo cliente | NULL | silver_mongo_legal_core_production |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9d | CLAIM_STAGE_CHANGED | 14_to_ABANDONED | 2025-06-23 11:46:44.015000 | Abandonado pelo cliente | NULL | silver_mongo_legal_core_production |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9e | CLAIM_CREATED | 01_to_SCREENING | 2025-06-02 17:30:23.250000 | Abandonado pelo cliente | NULL | silver_mongo_legal_core_production |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM gold_data_eng_production.laas_stage_events;
```

### Recent Data
```sql
SELECT *
FROM gold_data_eng_production.laas_stage_events
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:15:53 UTC*
*Source: gold_data_eng_production.laas_stage_events*
