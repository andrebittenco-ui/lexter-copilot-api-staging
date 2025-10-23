# Laas Abandonments Table

**Full Table Name**: `gold_data_eng_production.laas_abandonments`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 5,916

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `partner_id` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `reason` | varchar | ✓ | - | - |
| `reason_details` | varchar | ✓ | - | - |
| `previous_lead_stage` | varchar | ✓ | - | - |
| `last_applicant_event_timestamp` | timestamp(3) | ✓ | - | - |
| `timestamp` | timestamp(3) | ✓ | - | - |
| `is_abandoned` | boolean | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM gold_data_eng_production.laas_abandonments LIMIT 5;
```

| partner_id | claim_id | reason | reason_details | previous_lead_stage | last_applicant_event_timestamp | timestamp | is_abandoned |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9c | DOES_NOT_MEET_MINIMUM_REQUIREMENTS | O usuário não atende aos requisitos mínimos par... | SCREENING | 2025-05-06 14:36:01.736000 | 2025-05-07 14:27:26.265000 | True |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9d | OTHER | A conversa contém apenas uma mensagem do assist... | SCREENING | 2025-05-04 12:19:33.159000 | 2025-05-07 14:27:55.697000 | True |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9e | PASSIVE_ABANDONMENT | O usuário Aparecido demonstrou engajamento ao l... | SCREENING | 2025-06-08 00:46:33.481000 | 2025-06-08 21:00:48.820000 | True |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741fa0 | PASSIVE_ABANDONMENT | O usuário encerrou a conversa de forma amigável... | SCREENING | 2025-06-01 14:26:22.613000 | 2025-06-01 21:00:51.422000 | True |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741fa1 | PASSIVE_ABANDONMENT | O usuário parou de responder após a última inte... | COMMERCIAL_CLOSURE | 2025-05-26 20:09:26.825000 | 2025-05-27 21:01:10.195000 | True |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM gold_data_eng_production.laas_abandonments;
```

### Recent Data
```sql
SELECT *
FROM gold_data_eng_production.laas_abandonments
WHERE last_applicant_event_timestamp >= current_date - interval '7 days'
ORDER BY last_applicant_event_timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:14:34 UTC*
*Source: gold_data_eng_production.laas_abandonments*
