# Lexter Copilot Assistant Message Table

**Full Table Name**: `silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_message`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 62

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `timestamp` | timestamp(3) | ✓ | - | - |
| `sk` | varchar | ✓ | - | - |
| `gsi1_pk` | varchar | ✓ | - | - |
| `pk` | varchar | ✓ | - | - |
| `gsi1_sk` | varchar | ✓ | - | - |
| `current_agent_name` | varchar | ✓ | - | - |
| `user_id` | varchar | ✓ | - | - |
| `thread_id` | varchar | ✓ | - | - |
| `content` | varchar | ✓ | - | - |
| `metadata` | row(createdat varchar, phonenumber varchar, sentat varchar) | ✓ | - | - |
| `execution_status` | varchar | ✓ | - | - |
| `message_id` | varchar | ✓ | - | - |
| `role` | varchar | ✓ | - | - |
| `company_id` | varchar | ✓ | - | - |
| `result` | row(actions array(row(context row(company_id varchar, user_id varchar), status varchar, type varchar)), files array(row(document_id varchar, label varchar, url varchar)), markdown_content varchar) | ✓ | - | - |
| `tool_result` | row(content row(agent_name varchar, message varchar), type varchar) | ✓ | - | - |
| `tool_args` | row(claim_id varchar) | ✓ | - | - |
| `tool_name` | varchar | ✓ | - | - |
| `type` | varchar | ✓ | - | - |
| `step_operation_id` | varchar | ✓ | - | - |
| `generation_name` | varchar | ✓ | - | - |
| `langfuse_url` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_message LIMIT 5;
```

| timestamp | sk | gsi1_pk | pk | gsi1_sk | current_agent_name | user_id | thread_id | content | metadata | execution_status | message_id | role | company_id | result | tool_result | tool_args | tool_name | type | step_operation_id | generation_name | langfuse_url |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NULL | THREAD#0fab6e29-a868-4778-9548-3924b7734334#MES... | NULL | MESSAGE#6716d7fd0af2dae4d1e60511 | NULL | NULL | NULL | NULL | NULL | NULL | IN_PROGRESS | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL |
| 2025-05-18 17:34:38.256000 | THREAD#1e8aa329-e909-4f1d-ac4e-8f12debbe921#MES... | MESSAGE | MESSAGE#6716d7fd0af2dae4d1e60511 | 6716d7fd0af2dae4d1e60511#1747589678.256817 | NULL | 679135c79675f3e1af5bb046 | 1e8aa329-e909-4f1d-ac4e-8f12debbe921 | teste | {createdat=2025-05-18T17:34:07.482Z, phonenumbe... | QUEUED | ce7d14bf-e430-476b-bc9e-877906dc1da8 | user | 6716d7fd0af2dae4d1e60511 | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL |
| 2025-05-18 17:34:19.500000 | THREAD#31dda33b-e8cf-4dc1-944a-213ac88ed116#MES... | MESSAGE | MESSAGE#6716d7fd0af2dae4d1e60511 | 6716d7fd0af2dae4d1e60511#1747589659.500474 | NULL | 679135c79675f3e1af5bb046 | 31dda33b-e8cf-4dc1-944a-213ac88ed116 | teste | {createdat=2025-05-18T17:34:07.482Z, phonenumbe... | QUEUED | 92abb2a8-ca6f-4701-88a0-abe7f03ccf95 | user | 6716d7fd0af2dae4d1e60511 | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL |
| 2025-05-18 17:59:06.829000 | THREAD#3ca45ea9-8ef1-401e-8430-c8a516c8ef7f#MES... | MESSAGE | MESSAGE#6716d7fd0af2dae4d1e60511 | 6716d7fd0af2dae4d1e60511#1747591146.8291 | NULL | 679135c79675f3e1af5bb046 | 3ca45ea9-8ef1-401e-8430-c8a516c8ef7f | Segundo teste | {createdat=null, phonenumber=null, sentat=2025-... | QUEUED | 02c0bc1e-2ea8-47d7-bd3b-e9da933f058a | user | 6716d7fd0af2dae4d1e60511 | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL |
| 2025-05-18 17:59:10.454000 | THREAD#3ca45ea9-8ef1-401e-8430-c8a516c8ef7f#MES... | MESSAGE | MESSAGE#6716d7fd0af2dae4d1e60511 | 6716d7fd0af2dae4d1e60511#1747591150.45457 | NULL | 679135c79675f3e1af5bb046 | 3ca45ea9-8ef1-401e-8430-c8a516c8ef7f | Terceiro teste | {createdat=null, phonenumber=null, sentat=2025-... | QUEUED | 7e193c71-9771-44f4-89b0-11817ac7711b | user | 6716d7fd0af2dae4d1e60511 | NULL | NULL | NULL | NULL | NULL | NULL | NULL | NULL |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_message;
```

### Recent Data
```sql
SELECT *
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_message
WHERE timestamp >= current_date - interval '7 days'
ORDER BY timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:20:41 UTC*
*Source: silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_message*
