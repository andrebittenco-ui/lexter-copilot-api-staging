# Lexter Copilot Assistant Abandonment Table

**Full Table Name**: `silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_abandonment`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 4

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `timestamp` | timestamp(3) | ✓ | - | - |
| `sk` | varchar | ✓ | - | - |
| `gsi1_pk` | varchar | ✓ | - | - |
| `pk` | varchar | ✓ | - | - |
| `gsi1_sk` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `is_abandoned` | boolean | ✓ | - | - |
| `abandonment_timestamp` | timestamp(3) | ✓ | - | - |
| `reason_details` | varchar | ✓ | - | - |
| `reason` | varchar | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `last_applicant_event_timestamp` | timestamp(3) | ✓ | - | - |
| `previous_lead_stage` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_abandonment LIMIT 5;
```

| timestamp | sk | gsi1_pk | pk | gsi1_sk | claim_id | is_abandoned | abandonment_timestamp | reason_details | reason | partner_id | last_applicant_event_timestamp | previous_lead_stage |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-06-25 18:36:12.321000 | ABANDON#683e1ad19ad72237f469d093 | ABANDON_CLASS | ABANDON#6834a6b90ece53ee446409de | ABANDONED_AFTER_1_APPLICANT_MESSAGE#1750876572.... | 683e1ad19ad72237f469d093 | True | 2025-06-25 18:36:06.010000 | Cliente enviou apenas uma mensagem | ABANDONED_AFTER_1_APPLICANT_MESSAGE | 6834a6b90ece53ee446409de | 2025-06-25 18:36:06.010000 | SCREENING |
| 2025-06-10 12:49:31.914000 | ABANDON#683e1ad19ad72237f469d093 | ABANDON_CLASS | ABANDON#6821f90f219d6482dbad22f7 | ABANDONED_AFTER_1_APPLICANT_MESSAGE#1749559771.... | 683e1ad19ad72237f469d093 | True | NULL | Cliente enviou apenas uma mensagem | ABANDONED_AFTER_1_APPLICANT_MESSAGE | 6821f90f219d6482dbad22f7 | 2025-06-10 10:00:00 | NULL |
| 2025-06-25 18:45:50.268000 | ABANDON#683e1ad59ad72237f469d10c | ABANDON_CLASS | ABANDON#6834a6b90ece53ee446409de | NOT_QUALIFIED_LEAD#1750877150.268786 | 683e1ad59ad72237f469d10c | True | NULL | O usuário mencionou que atropelou uma pessoa, q... | NOT_QUALIFIED_LEAD | 6834a6b90ece53ee446409de | 2025-06-25 18:45:41.764000 | SCREENING |
| 2025-06-25 18:49:25.586000 | ABANDON#6826006b62d05f1d8b0a9fc7 | ABANDON_CLASS | ABANDON#6821f90f219d6482dbad22f7 | CLIENT_OPT_OUT#1750877365.586149 | 6826006b62d05f1d8b0a9fc7 | True | 2025-06-25 18:49:14.984000 | Cliente optou por não receber mais mensagens | CLIENT_OPT_OUT | 6821f90f219d6482dbad22f7 | 2025-06-25 18:49:14.984000 | SCREENING |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_abandonment;
```

### Recent Data
```sql
SELECT *
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_abandonment
WHERE timestamp >= current_date - interval '7 days'
ORDER BY timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:19:46 UTC*
*Source: silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_abandonment*
