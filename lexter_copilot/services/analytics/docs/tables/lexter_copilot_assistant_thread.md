# Lexter Copilot Assistant Thread Table

**Full Table Name**: `silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_thread`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 491
- **Earliest Record**: 2025-05-18T17:34:05.945001
- **Latest Record**: 2025-06-19T19:42:09.668812
- **Last Updated**: 2025-06-19T19:42:09.668821

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `timestamp` | timestamp(3) | ✓ | - | - |
| `message_id` | varchar | ✓ | - | - |
| `sk` | varchar | ✓ | - | - |
| `gsi1_pk` | varchar | ✓ | - | - |
| `pk` | varchar | ✓ | - | - |
| `gsi1_sk` | varchar | ✓ | - | - |
| `content` | varchar | ✓ | - | - |
| `metadata` | row(claim_id varchar, sentat varchar) | ✓ | - | - |
| `execution_status` | varchar | ✓ | - | - |
| `thread_id` | varchar | ✓ | - | - |
| `result` | row(actions array(row(context row(partner_id varchar, user_id varchar), status varchar, type varchar)), files array(row(document_id varchar, label varchar)), markdown_content varchar) | ✓ | - | - |
| `user_id` | varchar | ✓ | - | - |
| `role` | varchar | ✓ | - | - |
| `created_at` | varchar | ✓ | - | - |
| `status` | varchar | ✓ | - | - |
| `updated_at` | varchar | ✓ | - | - |
| `title` | varchar | ✓ | - | - |
| `company_id` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_thread LIMIT 5;
```

| timestamp | message_id | sk | gsi1_pk | pk | gsi1_sk | content | metadata | execution_status | thread_id | result | user_id | role | created_at | status | updated_at | title | company_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-07-14 16:40:01.314000 | 2703829e526e43018a49199cacf7ef5f | MESSAGE#2703829e526e43018a49199cacf7ef5f | USER#683dcc6cafdbbf804cf5aa70#9fa63e6589d94abb9... | THREAD#9fa63e6589d94abb9915d2bb6b1d4aa7 | #1752511201.314571 | Gere um dossiê completo para este caso com toda... | {claim_id=683ef2274f817201a4122f2b, sentat=null} | COMPLETED | 9fa63e6589d94abb9915d2bb6b1d4aa7 | {actions=[{context={partner_id=683ee8354f817201... | 683dcc6cafdbbf804cf5aa70 | user | NULL | NULL | NULL | NULL | NULL |
| 2025-07-07 15:17:53.703000 | 686be4d13e9aec90bb4ef791 | MESSAGE#686be4d13e9aec90bb4ef791 | USER#system#686be4be8577a411bf9d7e79 | THREAD#686be4be8577a411bf9d7e79 | #1751901473.703604 | Execução da skill 'laas_whatsapp_chat' para a m... | {claim_id=686be4be8577a411bf9d7e79, sentat=null} | QUEUED | 686be4be8577a411bf9d7e79 | NULL | system | user | NULL | NULL | NULL | NULL | NULL |
| 2025-07-07 15:33:22.148000 | 686be8723e9aec90bb4ef793 | MESSAGE#686be8723e9aec90bb4ef793 | USER#system#686be4be8577a411bf9d7e79 | THREAD#686be4be8577a411bf9d7e79 | #1751902402.148344 | Execução da skill 'laas_whatsapp_chat' para a m... | {claim_id=686be4be8577a411bf9d7e79, sentat=null} | QUEUED | 686be4be8577a411bf9d7e79 | NULL | system | user | NULL | NULL | NULL | NULL | NULL |
| 2025-07-07 15:37:22.475000 | 686be9743e9aec90bb4ef795 | MESSAGE#686be9743e9aec90bb4ef795 | USER#system#686be4be8577a411bf9d7e79 | THREAD#686be4be8577a411bf9d7e79 | #1751902642.475932 | Execução da skill 'laas_whatsapp_chat' para a m... | {claim_id=686be4be8577a411bf9d7e79, sentat=null} | QUEUED | 686be4be8577a411bf9d7e79 | NULL | system | user | NULL | NULL | NULL | NULL | NULL |
| 2025-07-07 15:43:43.304000 | 686beab73e9aec90bb4ef798 | MESSAGE#686beab73e9aec90bb4ef798 | USER#system#686be4be8577a411bf9d7e79 | THREAD#686be4be8577a411bf9d7e79 | #1751903023.304617 | Execução da skill 'laas_whatsapp_chat' para a m... | {claim_id=686be4be8577a411bf9d7e79, sentat=null} | QUEUED | 686be4be8577a411bf9d7e79 | NULL | system | user | NULL | NULL | NULL | NULL | NULL |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_thread;
```

### Recent Data
```sql
SELECT *
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_thread
WHERE timestamp >= current_date - interval '7 days'
ORDER BY timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:21:20 UTC*
*Source: silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_thread*
