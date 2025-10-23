# Applicant Lead Stage Table

**Full Table Name**: `gold_data_eng_production.applicant_lead_stage`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 10,425

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `companyid` | varchar | ✓ | - | - |
| `applicantphonenumber` | varchar | ✓ | - | - |
| `applicantname` | varchar | ✓ | - | - |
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
| `createdatdate` | varchar | ✓ | - | - |
| `conversionid` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM gold_data_eng_production.applicant_lead_stage LIMIT 5;
```

| companyid | applicantphonenumber | applicantname | lead_stage | started_at | ended_at | hours_in_stage | status | abandon_reason | abandon_details | has_office_message | time_to_first_office_message | total_applicant_messages | total_messages | has_applicant_audio | unique_lawyers | last_message_timestamp | hours_since_last_message | first_applicant_message_timestamp | last_applicant_message_timestamp | hours_since_first_and_last_applicant_message | started_at_week | ended_at_week | started_at_month | ended_at_month | applicant_started_at_week | weeks_since_applicant_creation | time_in_stage_category | weeks_in_stage | createdatdate | conversionid |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 65b7a9f9f08c283196a9231c | 14079460055 | Erica | 1_Triagem | 2025-01-28 20:16:04.849000 | NULL | NULL | 1. Em andamento (IA desligada) | NULL | NULL | True | 71604 | 14 | 32 | False | 65b7a9f9f08c283196a9231f | 2025-01-30 19:37:31.303000 | 3530 | 2025-01-28 20:16:04.849000 | 2025-01-29 20:35:59.422000 | 24 | 2025-01-27 00:00:00.000 | NULL | 2025-01 | NULL | 2025-01-27 00:00:00.000 | 0 | NULL | NULL | 2025-01-28 | NULL |
| 65b7a9f9f08c283196a9231c | 5511911063682 | Anderson | 1_Triagem | 2025-03-12 22:08:23.523000 | NULL | NULL | 1. Em andamento (IA desligada) | NULL | NULL | False | NULL | 3 | 7 | False | NULL | 2025-03-13 12:00:59.240000 | 2530 | 2025-03-12 22:08:23.523000 | 2025-03-12 22:09:52.767000 | 0 | 2025-03-10 00:00:00.000 | NULL | 2025-03 | NULL | 2025-03-10 00:00:00.000 | 0 | NULL | NULL | 2025-03-12 | NULL |
| 65b7a9f9f08c283196a9231c | 5511911268943 | Yarley Sousa | 1_Triagem | 2025-02-02 23:47:27.204000 | NULL | NULL | 1. Em andamento (IA desligada) | NULL | NULL | True | 53268 | 2 | 8 | False | 65b7a9f9f08c283196a9231f | 2025-02-04 13:37:05.124000 | 3416 | 2025-02-02 23:47:27.204000 | 2025-02-02 23:48:24.433000 | 0 | 2025-01-27 00:00:00.000 | NULL | 2025-02 | NULL | 2025-01-27 00:00:00.000 | 0 | NULL | NULL | 2025-02-02 | NULL |
| 65b7a9f9f08c283196a9231c | 5511910214600 | Helena | 1_Triagem | 2025-02-12 17:28:38.442000 | NULL | NULL | 1. Em andamento (IA ligada) | NULL | NULL | True | 220287 | 10 | 17 | True | 65b7a9f9f08c283196a9231f | 2025-02-17 12:12:29.029000 | 3105 | 2025-02-12 17:28:38.442000 | 2025-02-14 23:00:31.034000 | 53 | 2025-02-10 00:00:00.000 | NULL | 2025-02 | NULL | 2025-02-10 00:00:00.000 | 0 | NULL | NULL | 2025-02-12 | NULL |
| 65b7a9f9f08c283196a9231c | 5511910850015 | Laryssa | 1_Triagem | 2025-01-24 16:12:16.775000 | NULL | NULL | 1. Em andamento (IA desligada) | NULL | NULL | True | 6125 | 28 | 50 | False | 65b7a9f9f08c283196a9231f | 2025-01-24 18:57:44.856000 | 3675 | 2025-01-24 16:12:16.775000 | 2025-01-24 18:44:28.459000 | 2 | 2025-01-20 00:00:00.000 | NULL | 2025-01 | NULL | 2025-01-20 00:00:00.000 | 0 | NULL | NULL | 2025-01-24 | NULL |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM gold_data_eng_production.applicant_lead_stage;
```

### Recent Data
```sql
SELECT *
FROM gold_data_eng_production.applicant_lead_stage
WHERE started_at >= current_date - interval '7 days'
ORDER BY started_at DESC;
```


---

*Documentation generated on 2025-07-15 21:14:15 UTC*
*Source: gold_data_eng_production.applicant_lead_stage*
