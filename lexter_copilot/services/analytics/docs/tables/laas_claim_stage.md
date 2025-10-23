# Laas Claim Stage Table

**Full Table Name**: `gold_data_eng_production.laas_claim_stage`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 9,122

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `partner_id` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `requester_name` | varchar | ✓ | - | - |
| `lead_stage` | varchar | ✓ | - | - |
| `started_at` | timestamp(3) | ✓ | - | - |
| `ended_at` | timestamp(3) | ✓ | - | - |
| `hours_in_stage` | bigint | ✓ | - | - |
| `status` | varchar | ✓ | - | - |
| `abandon_reason` | varchar | ✓ | - | - |
| `abandon_details` | varchar | ✓ | - | - |
| `has_office_message` | boolean | ✓ | - | - |
| `time_to_first_office_message` | bigint | ✓ | - | - |
| `total_applicant_messages` | bigint | ✓ | - | - |
| `total_messages` | bigint | ✓ | - | - |
| `has_applicant_audio` | boolean | ✓ | - | - |
| `unique_lawyers` | varchar | ✓ | - | - |
| `last_message_timestamp` | timestamp(3) | ✓ | - | - |
| `hours_since_last_message` | bigint | ✓ | - | - |
| `first_applicant_message_timestamp` | timestamp(3) | ✓ | - | - |
| `last_applicant_message_timestamp` | timestamp(3) | ✓ | - | - |
| `hours_since_first_and_last_applicant_message` | bigint | ✓ | - | - |
| `started_at_week` | varchar | ✓ | - | - |
| `ended_at_week` | varchar | ✓ | - | - |
| `started_at_month` | varchar | ✓ | - | - |
| `ended_at_month` | varchar | ✓ | - | - |
| `applicant_started_at_week` | varchar | ✓ | - | - |
| `weeks_since_applicant_creation` | bigint | ✓ | - | - |
| `time_in_stage_category` | varchar | ✓ | - | - |
| `weeks_in_stage` | bigint | ✓ | - | - |
| `created_at_date` | varchar | ✓ | - | - |
| `conversion_id` | varchar | ✓ | - | - |
| `requester_phone_number` | varchar | ✓ | - | - |
| `is_test_claim` | boolean | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM gold_data_eng_production.laas_claim_stage LIMIT 5;
```

| partner_id | claim_id | requester_name | lead_stage | started_at | ended_at | hours_in_stage | status | abandon_reason | abandon_details | has_office_message | time_to_first_office_message | total_applicant_messages | total_messages | has_applicant_audio | unique_lawyers | last_message_timestamp | hours_since_last_message | first_applicant_message_timestamp | last_applicant_message_timestamp | hours_since_first_and_last_applicant_message | started_at_week | ended_at_week | started_at_month | ended_at_month | applicant_started_at_week | weeks_since_applicant_creation | time_in_stage_category | weeks_in_stage | created_at_date | conversion_id | requester_phone_number | is_test_claim |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9c | Alex | 01_SCREENING | 2025-05-05 22:46:21.311000 | 2025-06-23 11:46:44.015000 | 1165 | 3. Abandoned | Cliente optou por não receber mais mensagens | NULL | False | NULL | 12 | 23 | False | None | 2025-05-06 11:36:01.519000 | 1689 | 2025-05-05 22:46:21.311000 | 2025-05-06 11:34:50.177000 | 12 | 2025-05-05 00:00:00.000 | 2025-06-23 00:00:00.000 | 2025-05 | 2025-06 | 2025-05-05 00:00:00.000 | 0 | 6. More than 7 days | 7 | 2025-05-05 | AfcxocH20pW3NE5N2gAqDvIOeL1vjb024xKOtLp0Ecm8S_S... | 5511912074179 | False |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9d | 447710173736 | 01_SCREENING | 2025-05-01 09:19:04.387000 | 2025-06-23 11:46:44.015000 | 1274 | 3. Abandoned | Abandonado pelo cliente | NULL | False | NULL | 0 | 1 | False | None | 2025-05-01 09:19:04.387000 | 1811 | NULL | NULL | NULL | 2025-04-28 00:00:00.000 | 2025-06-23 00:00:00.000 | 2025-05 | 2025-06 | 2025-04-28 00:00:00.000 | 0 | 6. More than 7 days | 8 | 2025-05-01 | NULL | 447710173736 | False |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9e | Aparecido | 01_SCREENING | 2025-06-02 17:30:23.250000 | 2025-06-23 11:46:44.015000 | 498 | 3. Abandoned | Abandonado pelo cliente | NULL | False | NULL | 83 | 132 | False | None | 2025-06-04 21:45:39.421000 | 983 | 2025-06-02 17:30:23.250000 | 2025-06-04 21:44:26.900000 | 52 | 2025-06-02 00:00:00.000 | 2025-06-23 00:00:00.000 | 2025-06 | 2025-06 | 2025-06-02 00:00:00.000 | 0 | 6. More than 7 days | 3 | 2025-06-02 | AffSDoRDjasEZSNc2yKpbJyciMvZBALpQcRZ8v5Ugbto3ZH... | 5511911904670 | False |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741f9f | Simone | 01_SCREENING | 2025-03-14 13:07:50.215000 | NULL | NULL | 1. In progress (Inactive AI) | NULL | NULL | True | 858603 | 5 | 13 | False | 6849940b74ee334b8f741f77,None | 2025-03-27 14:39:27.928000 | 2646 | 2025-03-14 13:07:50.215000 | 2025-03-25 12:33:12.797000 | 263 | 2025-03-10 00:00:00.000 | NULL | 2025-03 | NULL | 2025-03-10 00:00:00.000 | 0 | NULL | NULL | 2025-03-14 | ARB-cZYOex5EK6pRM5wC1yNf_WGbwmv7f_HqAheGmp9vhyS... | 5511911963348 | False |
| 68499de774ee334b8f741f98 | 6849a58b74ee334b8f741fa0 | Luiza | 01_SCREENING | 2025-05-29 10:26:20.227000 | 2025-06-23 11:46:44.015000 | 601 | 3. Abandoned | Abandonado pelo cliente | NULL | False | NULL | 4 | 8 | False | None | 2025-05-29 11:26:01.183000 | 1137 | 2025-05-29 10:26:20.227000 | 2025-05-29 11:24:52.451000 | 0 | 2025-05-26 00:00:00.000 | 2025-06-23 00:00:00.000 | 2025-05 | 2025-06 | 2025-05-26 00:00:00.000 | 0 | 6. More than 7 days | 4 | 2025-05-29 | AffLUMz0rqJwEJ-4ndQYJkWpks3yz1PM4M4hv2kt-dkLPDJ... | 5511911827497 | False |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM gold_data_eng_production.laas_claim_stage;
```

### Recent Data
```sql
SELECT *
FROM gold_data_eng_production.laas_claim_stage
WHERE started_at >= current_date - interval '7 days'
ORDER BY started_at DESC;
```


---

*Documentation generated on 2025-07-15 21:14:56 UTC*
*Source: gold_data_eng_production.laas_claim_stage*
