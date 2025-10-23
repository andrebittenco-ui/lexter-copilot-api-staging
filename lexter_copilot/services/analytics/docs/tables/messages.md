# Messages Table

**Full Table Name**: `silver_mongo_legal_core_production.messages`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 149,926
- **Earliest Record**: 2025-02-28 18:59:20.375000
- **Latest Record**: 2025-07-15 20:59:05.594000
- **Last Updated**: 2025-07-15 20:59:07.187000

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `agent_name` | varchar | ✓ | - | - |
| `body` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `contacts` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `error_details` | varchar | ✓ | - | - |
| `is_forwarded` | varchar | ✓ | - | - |
| `location` | varchar | ✓ | - | - |
| `media` | varchar | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `reaction` | varchar | ✓ | - | - |
| `reply_to_message_id` | varchar | ✓ | - | - |
| `sender` | varchar | ✓ | - | - |
| `skip_ai_trigger` | varchar | ✓ | - | - |
| `status_dates` | varchar | ✓ | - | - |
| `type` | varchar | ✓ | - | - |
| `updated_at` | timestamp(3) | ✓ | - | - |
| `user_id` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.messages LIMIT 5;
```

| _id | agent_name | body | claim_id | contacts | created_at | error_details | is_forwarded | location | media | partner_id | reaction | reply_to_message_id | sender | skip_ai_trigger | status_dates | type | updated_at | user_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6849a58c74ee334b8f741fb9 | None | Olá, quero mais informações sobre o BPC | 6849a58b74ee334b8f741fa0 | [] | 2025-05-29 13:26:20.227000 | null | False | null | null | 6m56lBCH | 68499de774ee334b8f741f98 | null | None | APPLICANT | True | {} | TEXT | 2025-06-11 15:49:32.226000 | None |
| 6849a58c74ee334b8f741fbb | None | *Lia*

Esse formato de mensagem não é suportado. | 6849a58b74ee334b8f741f9d | [] | 2025-05-01 12:19:04.387000 | null | False | null | null | 6m56lBCH | 68499de774ee334b8f741f98 | null | wamid.HBgMNDQ3NzEwMTczNzM2FQIAEhgSRTFBRTk1QTMzR... | AI | True | {"failed": "2025-05-01 12:19:05"} | TEXT | 2025-06-11 15:49:32.251000 | None |
| 6849a58c74ee334b8f741fbd | None | Olá, quero mais informações sobre o BPC | 6849a58b74ee334b8f741f9c | [] | 2025-05-06 01:46:21.311000 | null | False | null | null | 6m56lBCH | 68499de774ee334b8f741f98 | null | None | APPLICANT | True | {} | TEXT | 2025-06-11 15:49:32.416000 | None |
| 6849a58c74ee334b8f741fbe | None | Olá, quero saber mais sobre o BPC | 6849a58b74ee334b8f741f9f | [] | 2025-03-14 16:07:50.215000 | null | False | null | null | 6m56lBCH | 68499de774ee334b8f741f98 | null | None | APPLICANT | True | {} | TEXT | 2025-06-11 15:49:32.417000 | None |
| 6849a58c74ee334b8f741fc1 | None | Olá! Tenho interesse e queria mais informações,... | 6849a58b74ee334b8f741fa3 | [] | 2025-05-05 17:16:09.749000 | null | False | null | null | 6m56lBCH | 68499de774ee334b8f741f98 | null | None | APPLICANT | True | {} | TEXT | 2025-06-11 15:49:32.433000 | None |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.messages;
```

### Recent Data
```sql
SELECT *
FROM silver_mongo_legal_core_production.messages
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:24:02 UTC*
*Source: silver_mongo_legal_core_production.messages*
