# Claim Notes Table

**Full Table Name**: `silver_mongo_legal_core_production.claim_notes`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 1,627
- **Earliest Record**: 2025-02-28 19:19:25.514000
- **Latest Record**: 2025-06-26 13:28:03.583000
- **Last Updated**: 2025-06-26 13:28:03.583000

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `author` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `content` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `in_summary` | varchar | ✓ | - | - |
| `status` | varchar | ✓ | - | - |
| `updated_at` | timestamp(3) | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.claim_notes LIMIT 5;
```

| _id | author | claim_id | content | created_at | in_summary | status | updated_at |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 685968f6422be647a7631fce | {"id": "68498a964ddea3e7007d3c32", "name": "Rod... | 6849a58e74ee334b8f74206a | Não consegui contato no horário que ela pediu. ... | 2025-04-04 08:01:47.268000 | False | ACTIVE | 2025-06-23 14:47:18.263000 |
| 685968f6422be647a7631fd0 | {"id": "68498a964ddea3e7007d3c32", "name": "Rod... | 6849a58e74ee334b8f74206a | 08.04: Comunicação final encaminhada. Aguardar ... | 2025-04-04 08:01:47.268000 | False | ACTIVE | 2025-06-23 14:47:18.271000 |
| 68596c8a422be647a7635b17 | {"id": "68498a964ddea3e7007d3c32", "name": "Rod... | 6849a59074ee334b8f7420cc | - recusou ligação

[06/05/2025 15:24] [CASO ABA... | 2025-04-24 13:29:58.371000 | False | ACTIVE | 2025-06-23 15:02:34.587000 |
| 68596c8a422be647a7635b18 | {"id": "68498a964ddea3e7007d3c32", "name": "Rod... | 6849a59074ee334b8f7420cc | 02.05: Nova comunicação encaminhada. Aguardar r... | 2025-04-24 13:29:58.371000 | False | ACTIVE | 2025-06-23 15:02:34.594000 |
| 68596c8b422be647a7635b25 | {"id": "68498a964ddea3e7007d3c32", "name": "Rod... | 6855a34cb8087b625843e59a | Lead transitado da etapa Triagem do funil para ... | 2025-06-17 22:21:38.385000 | False | ACTIVE | 2025-06-23 15:02:35.119000 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.claim_notes;
```

### Recent Data
```sql
SELECT *
FROM silver_mongo_legal_core_production.claim_notes
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:22:24 UTC*
*Source: silver_mongo_legal_core_production.claim_notes*
