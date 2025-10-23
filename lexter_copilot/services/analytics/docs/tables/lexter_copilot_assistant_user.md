# Lexter Copilot Assistant User Table

**Full Table Name**: `silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_user`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 37
- **Earliest Record**: 2025-06-20T18:25:18.562940
- **Latest Record**: 2025-07-14T16:40:49.542512
- **Last Updated**: 2025-07-14T16:41:09.032011

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `sk` | varchar | ✓ | - | - |
| `gsi1_pk` | varchar | ✓ | - | - |
| `pk` | varchar | ✓ | - | - |
| `gsi1_sk` | varchar | ✓ | - | - |
| `thread_id` | varchar | ✓ | - | - |
| `user_id` | varchar | ✓ | - | - |
| `created_at` | varchar | ✓ | - | - |
| `status` | varchar | ✓ | - | - |
| `updated_at` | varchar | ✓ | - | - |
| `current_agent` | varchar | ✓ | - | - |
| `title` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_user LIMIT 5;
```

| sk | gsi1_pk | pk | gsi1_sk | thread_id | user_id | created_at | status | updated_at | current_agent | title |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| THREAD#787d5b0614d341efa4a4c6a4ec077c62 | USER#6834a94e0ece53ee446409e0 | USER#6834a94e0ece53ee446409e0 | #1752246573.624198 | 787d5b0614d341efa4a4c6a4ec077c62 | 6834a94e0ece53ee446409e0 | 2025-07-11T15:09:33.624198 | active | 2025-07-11T15:10:48.540161 | Claim Execution Agent | Conversa 11/07/25, 12:09 |
| THREAD#1a70e5a534124b598c47697ef3a229b8 | USER#683dcc6cafdbbf804cf5aa70 | USER#683dcc6cafdbbf804cf5aa70 | #1751982553.453088 | 1a70e5a534124b598c47697ef3a229b8 | 683dcc6cafdbbf804cf5aa70 | 2025-07-08T13:49:13.453088 | active | 2025-07-08T17:30:41.782508 | Dossier Generation Agent | Conversa 08/07/25, 10:49 |
| THREAD#1bdda6c11f514f448abefd8bfc11c4c5 | USER#683dcc6cafdbbf804cf5aa70 | USER#683dcc6cafdbbf804cf5aa70 | #1751475608.078096 | 1bdda6c11f514f448abefd8bfc11c4c5 | 683dcc6cafdbbf804cf5aa70 | 2025-07-02T17:00:08.078096 | active | 2025-07-07T14:11:13.666366 | Dossier Generation Agent | Conversa 02/07/25, 14:00 |
| THREAD#f23e464ca9084299a78430e130faa178 | USER#6834a94e0ece53ee446409e0 | USER#6834a94e0ece53ee446409e0 | #1752167616.757727 | f23e464ca9084299a78430e130faa178 | 6834a94e0ece53ee446409e0 | 2025-07-10T17:13:36.757727 | active | 2025-07-11T15:09:42.164400 | Help Agent | Conversa 10/07/25, 14:13 |
| THREAD#6a887626-9074-41f5-9780-fa68e48a9c9c | USER#68278da3c4c640674ec2812d | USER#68278da3c4c640674ec2812d | #1751315176.285594 | 6a887626-9074-41f5-9780-fa68e48a9c9c | 68278da3c4c640674ec2812d | 2025-06-30T20:26:16.285594 | active | 2025-06-30T20:26:16.285602 | NULL | Conversa 30/06/25, 17:26 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_user;
```


---

*Documentation generated on 2025-07-15 21:21:41 UTC*
*Source: silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_user*
