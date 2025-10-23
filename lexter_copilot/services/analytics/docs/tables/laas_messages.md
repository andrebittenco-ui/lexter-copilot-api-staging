# Laas Messages Table

**Full Table Name**: `gold_data_eng_production.laas_messages`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 130,963

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `partner_id` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `timestamp` | timestamp(3) | ✓ | - | - |
| `body` | varchar | ✓ | - | - |
| `type` | varchar | ✓ | - | - |
| `media` | varchar | ✓ | - | - |
| `location` | varchar | ✓ | - | - |
| `contacts` | varchar | ✓ | - | - |
| `is_forwarded` | varchar | ✓ | - | - |
| `reply_to_message_id` | varchar | ✓ | - | - |
| `agent_name` | varchar | ✓ | - | - |
| `sender` | varchar | ✓ | - | - |
| `user_id` | varchar | ✓ | - | - |
| `lead_stage` | varchar | ✓ | - | - |
| `prev_timestamp` | timestamp(3) | ✓ | - | - |
| `time_since_last` | bigint | ✓ | - | - |
| `time_group` | varchar | ✓ | - | - |
| `sender_type` | varchar | ✓ | - | - |
| `is_repeat_sender` | boolean | ✓ | - | - |
| `message_order` | bigint | ✓ | - | - |
| `sender_message_order` | bigint | ✓ | - | - |
| `prev_timestamp_1` | varchar | ✓ | - | - |
| `cumulative_retry_contacts` | bigint | ✓ | - | - |
| `createdatdate` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM gold_data_eng_production.laas_messages LIMIT 5;
```

| partner_id | claim_id | timestamp | body | type | media | location | contacts | is_forwarded | reply_to_message_id | agent_name | sender | user_id | lead_stage | prev_timestamp | time_since_last | time_group | sender_type | is_repeat_sender | message_order | sender_message_order | prev_timestamp_1 | cumulative_retry_contacts | createdatdate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 68499de774ee334b8f741f98 | 6849a58d74ee334b8f74200f | 2025-04-26 09:00:37.533000 | *Lia*

Olá! Espero que esteja tudo bem. Estou a... | TEXT | null | null | [] | False | None | Retry Contact | AI | None | 01_SCREENING | 2025-04-25 15:50:36.632000 | 61800 | 8. > 12 horas | 🤖 ai | True | 3 | 2 | 2025-04-25 15:50:36.632 | 1 | 2025-04-26 |
| 68499de774ee334b8f741f98 | 6849d609a532450c5ee7d905 | 2025-04-26 09:00:57.868000 | *Lia*

Olá! Espero que esteja tudo bem com você... | TEXT | null | null | [] | False | None | Retry Contact | AI | None | 01_SCREENING | 2025-04-25 15:20:51.676000 | 63606 | 8. > 12 horas | 🤖 ai | True | 6 | 4 | 2025-04-25 15:20:51.676 | 2 | 2025-04-26 |
| 68499de774ee334b8f741f98 | 6849d609a532450c5ee7d905 | 6m56lBCH | 2025-04-26 14:20:13.398000 | *Lia*

Como não tivemos resposta, vamos encerra... | TEXT | null | null | [] | False | None | None | AI | None | 01_SCREENING | 2025-04-26 09:00:57.868000 | 19155 | 7. 1-12 horas | 🤖 ai | True | 7 | 5 | 2025-04-26 09:00:57.868 | 2 | 2025-04-26 |
| 68499de774ee334b8f741f98 | 6849d6bda532450c5ee7e732 | 6m56lBCH | 2025-04-26 09:00:24.596000 | *Lia*

Olá! Meu nome é Lia, sou recepcionista d... | TEXT | null | null | [] | False | None | Retry Contact | AI | None | 01_SCREENING | 2025-04-25 19:30:35.219000 | 48589 | 8. > 12 horas | 🤖 ai | True | 3 | 2 | 2025-04-25 19:30:35.219 | 1 | 2025-04-26 |
| 68499de774ee334b8f741f98 | 6849d794a532450c5ee7fba1 | 6m56lBCH | 2025-04-26 08:56:12.925000 | *Lia*

Como não tivemos resposta, vamos encerra... | TEXT | null | null | [] | False | None | None | AI | None | 01_SCREENING | 2025-04-25 16:03:10.368000 | 60782 | 8. > 12 horas | 🤖 ai | True | 7 | 5 | 2025-04-25 16:03:10.368 | 2 | 2025-04-26 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM gold_data_eng_production.laas_messages;
```

### Recent Data
```sql
SELECT *
FROM gold_data_eng_production.laas_messages
WHERE timestamp >= current_date - interval '7 days'
ORDER BY timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:15:16 UTC*
*Source: gold_data_eng_production.laas_messages*
