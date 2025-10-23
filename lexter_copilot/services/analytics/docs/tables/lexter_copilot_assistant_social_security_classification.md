# Lexter Copilot Assistant Social Security Classification Table

**Full Table Name**: `silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_social_security_classification`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 3

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `timestamp` | timestamp(3) | ✓ | - | - |
| `sk` | varchar | ✓ | - | - |
| `gsi1_pk` | varchar | ✓ | - | - |
| `pk` | varchar | ✓ | - | - |
| `gsi1_sk` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `legal_matter_category` | varchar | ✓ | - | - |
| `justification` | varchar | ✓ | - | - |
| `legal_matter_type` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_social_security_classification LIMIT 5;
```

| timestamp | sk | gsi1_pk | pk | gsi1_sk | claim_id | partner_id | legal_matter_category | justification | legal_matter_type |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2025-06-25 16:31:28.256000 | SOCIAL_SECURITY#683e1ad19ad72237f469d093 | SOCIAL_SECURITY_CLASS | SOCIAL_SECURITY#6834a6b90ece53ee446409de | BPC LOAS#1750869088.256808 | 683e1ad19ad72237f469d093 | 6834a6b90ece53ee446409de | Informações insuficientes | O usuário mencionou interesse em BPC LOAS: 'Ola... | BPC LOAS |
| 2025-06-25 18:13:05.462000 | SOCIAL_SECURITY#683e1ad59ad72237f469d10c | SOCIAL_SECURITY_CLASS | SOCIAL_SECURITY#6834a6b90ece53ee446409de | OUTROS BENEFÍCIOS#1750875185.462885 | 683e1ad59ad72237f469d10c | 6834a6b90ece53ee446409de | Outros | Em nenhuma das mensagens há menção a BPC LOAS o... | OUTROS BENEFÍCIOS |
| 2025-06-10 21:29:08.246000 | SOCIAL_SECURITY#683e1ad19ad72237f469d093 | SOCIAL_SECURITY_CLASS | SOCIAL_SECURITY#6821f90f219d6482dbad22f7 | BPC LOAS#1749590948.246832 | 683e1ad19ad72237f469d093 | 6821f90f219d6482dbad22f7 | Informações insuficientes | O usuário mencionou interesse em BPC Loas: 'Ola... | BPC LOAS |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_social_security_classification;
```

### Recent Data
```sql
SELECT *
FROM silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_social_security_classification
WHERE timestamp >= current_date - interval '7 days'
ORDER BY timestamp DESC;
```


---

*Documentation generated on 2025-07-15 21:20:59 UTC*
*Source: silver_lexter_copilot_assistant_staging.lexter_copilot_assistant_social_security_classification*
