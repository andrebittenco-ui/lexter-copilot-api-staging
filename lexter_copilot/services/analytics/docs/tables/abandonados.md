# Abandonados Table

**Full Table Name**: `gold_data_eng_production.abandonados`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 1,423

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `applicantphonenumber` | varchar | ✓ | - | - |
| `companyid` | varchar | ✓ | - | - |
| `eventid` | varchar | ✓ | - | - |
| `currentstage` | varchar | ✓ | - | - |
| `previousstage` | varchar | ✓ | - | - |
| `reason` | varchar | ✓ | - | - |
| `reasondetails` | varchar | ✓ | - | - |
| `abandon_timestamp` | timestamp(3) | ✓ | - | - |
| `total_messages` | bigint | ✓ | - | - |
| `total_applicant_messages` | bigint | ✓ | - | - |
| `first_applicant_message_timestamp` | timestamp(3) | ✓ | - | - |
| `last_applicant_message_timestamp` | timestamp(3) | ✓ | - | - |
| `minutes_between_first_last_applicant_message` | bigint | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM gold_data_eng_production.abandonados LIMIT 5;
```

| applicantphonenumber | companyid | eventid | currentstage | previousstage | reason | reasondetails | abandon_timestamp | total_messages | total_applicant_messages | first_applicant_message_timestamp | last_applicant_message_timestamp | minutes_between_first_last_applicant_message |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5511912524999 | 67bc9f8b38430bcc74d5b31d | e2960b9e-1a7c-41a7-b9f4-8788d5bfb6ee | Abandonado | Triagem | ALREADY_APPLIED_FOR_BENEFIT | O cliente informou que já deu entrada no INSS p... | 2025-04-12 14:42:41.922000 | 15 | 9 | 2025-04-12 14:19:34.942000 | 2025-04-12 14:46:55.907000 | 27 |
| 5511913294085 | 67bc9f8b38430bcc74d5b31d | b8ea67b1-6120-4bc2-8101-991b776e42cf | Abandonado | Triagem | ABANDONED_AFTER_MULTIPLE_INTERACTIONS | A cliente teve uma conversa extensa, enviando 1... | 2025-04-16 02:57:03.441000 | 24 | 13 | 2025-04-11 17:10:26.806000 | 2025-04-12 03:55:50.003000 | 645 |
| 5511913331402 | 67bc9f8b38430bcc74d5b31d | ada76763-c02c-4f71-81f4-ca70d9e4e452 | Abandonado | Triagem | DOES_NOT_MEET_INCOME_CRITERIA | A cliente não atende ao critério de renda para ... | 2025-04-13 12:13:51.301000 | 38 | 22 | 2025-04-09 16:08:28.187000 | 2025-04-09 21:01:57.987000 | 293 |
| 5511914553431 | 67bc9f8b38430bcc74d5b31d | 8a36c666-dc7f-43c7-bfe4-dbb95f09fb31 | Abandonado | Triagem | DOES_NOT_MEET_INCOME_CRITERIA | O cliente não atende ao critério de renda famil... | 2025-04-12 02:01:45.026000 | 20 | 10 | 2025-04-08 02:37:53.310000 | 2025-04-08 03:00:42.107000 | 22 |
| 5511914807858 | 67bc9f8b38430bcc74d5b31d | 3956b6c4-74a8-4d22-a9e3-5e371db3544b | Abandonado | Triagem | ABANDONED_AFTER_MULTIPLE_INTERACTIONS | O cliente teve uma conversa extensa, enviando 6... | 2025-04-21 21:15:56.725000 | 11 | 7 | 2025-04-21 21:09:07.403000 | 2025-04-21 21:16:22.482000 | 7 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM gold_data_eng_production.abandonados;
```

### Recent Data
```sql
SELECT *
FROM gold_data_eng_production.abandonados
WHERE abandon_timestamp >= current_date - interval '7 days'
ORDER BY abandon_timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:13:57 UTC*
*Source: gold_data_eng_production.abandonados*
