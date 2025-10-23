# Lexter Copilot Assistant Claim Config Table

**Full Table Name**: `silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim_config`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 28

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `current_agent_name` | varchar | ✓ | - | - |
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

## Sample Data

```sql
SELECT * FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim_config LIMIT 5;
```

| current_agent_name | sk | gsi1_pk | pk | gsi1_sk | claim_id | partner_id | audio_config | created_at | voice_config | dynamic_status_by_stage | prefers_audio |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NULL | CONFIG#6826006b62d05f1d8b0a9fc7 | CLAIM_CONFIG | CLAIM_CONFIG | 1750164218.322435#6826006b62d05f1d8b0a9fc7 | 6826006b62d05f1d8b0a9fc7 | 6821f90f219d6482dbad22f7 | {audio_encoding=OGG_OPUS, effects_profile_id=[t... | 2025-06-17T12:43:38.322435 | {language_code=pt-BR, name=pt-BR-Standard-C} | {administrative_case_instruction={content=## Do... | False |
| Signature Guide Agent | CONFIG#6827b3f7cd128cffe67b4f81 | CLAIM_CONFIG | CLAIM_CONFIG | 1752502886.131715#6827b3f7cd128cffe67b4f81 | 6827b3f7cd128cffe67b4f81 | 6821f90f219d6482dbad22f7 | {audio_encoding=OGG_OPUS, effects_profile_id=[t... | 2025-07-14T14:21:26.131715 | {language_code=pt-BR, name=pt-BR-Standard-C} | {administrative_case_instruction=null, commerci... | False |
| Front Desk | CONFIG#682dd05d9ae145dd8a5a4f58 | CLAIM_CONFIG | CLAIM_CONFIG | 1752167173.98077#682dd05d9ae145dd8a5a4f58 | 682dd05d9ae145dd8a5a4f58 | 6821f90f219d6482dbad22f7 | {audio_encoding=OGG_OPUS, effects_profile_id=[t... | 2025-07-10T17:06:13.980770 | {language_code=pt-BR, name=pt-BR-Standard-C} | {administrative_case_instruction=null, commerci... | False |
| NULL | CONFIG#683702297ba30efd6c450039 | CLAIM_CONFIG | CLAIM_CONFIG | 1748658639.222314#683702297ba30efd6c450039 | 683702297ba30efd6c450039 | 6821f90f219d6482dbad22f7 | {audio_encoding=OGG_OPUS, effects_profile_id=[t... | 2025-05-31T02:30:39.222314 | {language_code=pt-BR, name=pt-BR-Standard-C} | {administrative_case_instruction=null, commerci... | False |
| NULL | CONFIG#683e1acf9ad72237f469d04a | CLAIM_CONFIG | CLAIM_CONFIG | 1752004853.015704#683e1acf9ad72237f469d04a | 683e1acf9ad72237f469d04a | 6834a6b90ece53ee446409de | {audio_encoding=OGG_OPUS, effects_profile_id=[t... | 2025-07-08T20:00:53.015704 | {language_code=pt-BR, name=pt-BR-Standard-C} | {administrative_case_instruction=null, commerci... | False |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim_config;
```


---

*Documentation generated on 2025-07-15 21:20:22 UTC*
*Source: silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_claim_config*
