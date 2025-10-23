# Lexter Copilot Assistant Claim Table

**Full Table Name**: `silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 63

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `current_agent_name` | varchar | ✓ | - | - |
| `timestamp` | timestamp(3) | ✓ | - | - |
| `sk` | varchar | ✓ | - | - |
| `gsi1_pk` | varchar | ✓ | - | - |
| `pk` | varchar | ✓ | - | - |
| `gsi1_sk` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `audio_config` | row(audio_encoding varchar, effects_profile_id array(varchar)) | ✓ | - | - |
| `created_at` | varchar | ✓ | - | - |
| `voice_config` | row(language_code varchar, name varchar) | ✓ | - | - |
| `dynamic_status_by_stage` | row(administrative_case_instruction row(content varchar, order decimal(10,0), stage varchar), commercial_closure row(content varchar, order decimal(10,0), stage varchar), screening row(content varchar, order decimal(10,0), stage varchar)) | ✓ | - | - |
| `prefers_audio` | boolean | ✓ | - | - |
| `execution_id` | varchar | ✓ | - | - |
| `status` | varchar | ✓ | - | - |
| `input` | row(execution_id varchar, feature_flags array(varchar), header_args row(claim_id varchar, company_id varchar, company_name varchar, device varchar, lexter_origin varchar, partner_id varchar, platform varchar, product varchar, request_id varchar, session_id varchar, source varchar, traceparent varchar, user_id varchar), input_type varchar, payload row(chat_history varchar, test varchar, thread_id varchar, thread_message_id varchar, user_id varchar), skill_id varchar) | ✓ | - | - |
| `error` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim LIMIT 5;
```

| current_agent_name | timestamp | sk | gsi1_pk | pk | gsi1_sk | claim_id | partner_id | audio_config | created_at | voice_config | dynamic_status_by_stage | prefers_audio | execution_id | status | input | error |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NULL | 2025-07-14 21:23:22.482000 | EXECUTION#5e48a2e0-1e13-470b-8115-54836956934e | STATUS#FAILED | CLAIM#6827b3f7cd128cffe67b4f81 | 1752516585.130456 | 6827b3f7cd128cffe67b4f81 | NULL | NULL | NULL | NULL | NULL | NULL | 5e48a2e0-1e13-470b-8115-54836956934e | FAILED | {execution_id=5e48a2e0-1e13-470b-8115-548369569... | Execution marked as FAILED due to being stuck i... |
| NULL | 2025-07-14 21:06:50.764000 | EXECUTION#6eeb99b6-d0eb-46ba-9622-8e19ee5733a6 | STATUS#PROCESSING | CLAIM#686be4be8577a411bf9d7e79 | 1752167155.491446 | 686be4be8577a411bf9d7e79 | NULL | NULL | NULL | NULL | NULL | NULL | 6eeb99b6-d0eb-46ba-9622-8e19ee5733a6 | PROCESSING | {execution_id=6eeb99b6-d0eb-46ba-9622-8e19ee573... | NULL |
| NULL | 2025-07-14 21:23:22.615000 | EXECUTION#ac77353c-d75a-458c-9809-9c4a7bc9f7da | STATUS#FAILED | CLAIM#686be4be8577a411bf9d7e79 | 1752001888.281003 | 686be4be8577a411bf9d7e79 | NULL | NULL | NULL | NULL | NULL | NULL | ac77353c-d75a-458c-9809-9c4a7bc9f7da | FAILED | {execution_id=ac77353c-d75a-458c-9809-9c4a7bc9f... | Execution marked as FAILED due to being stuck i... |
| NULL | 2025-07-14 21:08:16.203000 | EXECUTION#aed35b63-3d31-4daf-ba77-04a9c554054d | STATUS#PROCESSING | CLAIM#686be4be8577a411bf9d7e79 | 1752165505.633576 | 686be4be8577a411bf9d7e79 | NULL | NULL | NULL | NULL | NULL | NULL | aed35b63-3d31-4daf-ba77-04a9c554054d | PROCESSING | {execution_id=aed35b63-3d31-4daf-ba77-04a9c5540... | NULL |
| NULL | 2025-07-04 18:25:52.646000 | EXECUTION#4ac8178d2cbc418cb12bb81ac7960e98 | STATUS#ACCEPTED | CLAIM#683ef4664f817201a4127bb0 | 1751653552.646515 | 683ef4664f817201a4127bb0 | NULL | NULL | NULL | NULL | NULL | NULL | 4ac8178d2cbc418cb12bb81ac7960e98 | ACCEPTED | {execution_id=4ac8178d2cbc418cb12bb81ac7960e98,... | NULL |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim;
```

### Recent Data
```sql
SELECT *
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim
WHERE timestamp >= current_date - interval '7 days'
ORDER BY timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:20:04 UTC*
*Source: silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim*
