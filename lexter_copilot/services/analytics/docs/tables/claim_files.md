# Claim Files Table

**Full Table Name**: `silver_mongo_legal_core_production.claim_files`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 25,012
- **Earliest Record**: 2025-06-11 19:07:28.305000
- **Latest Record**: 2025-07-15 20:51:32.339000
- **Last Updated**: 2025-07-15 20:51:32.339000

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `claim_id` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `document_id` | varchar | ✓ | - | - |
| `message_id` | varchar | ✓ | - | - |
| `name` | varchar | ✓ | - | - |
| `origin` | varchar | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `updated_at` | timestamp(3) | ✓ | - | - |
| `classification` | varchar | ✓ | - | - |
| `size` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.claim_files LIMIT 5;
```

| _id | claim_id | created_at | document_id | message_id | name | origin | partner_id | updated_at | classification | size |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6849d3f0a532450c5ee7beaa | 6849a58b74ee334b8f741fa3 | 2025-06-11 19:07:28.305000 | 9f573da82bbc45649b93cc40d24e8e4a | 6849d3f0a532450c5ee7be9d | 2025-05-05T17%3A18%3A21.177824.ogg | WHATSAPP | 68499de774ee334b8f741f98 | 2025-06-11 19:07:28.305000 | AUDIO | nan |
| 6849d3f0a532450c5ee7beac | 6849a58b74ee334b8f741fa3 | 2025-06-11 19:07:28.322000 | f2e0d445f61d49b986179a5a9dfa4cde | 6849d3efa532450c5ee7be83 | 1746465428684.ogg | WHATSAPP | 68499de774ee334b8f741f98 | 2025-06-11 19:07:28.322000 | AUDIO | 24972.0 |
| 6849d3f0a532450c5ee7beb4 | 6849a58c74ee334b8f741fd3 | 2025-06-11 19:07:28.413000 | b62cf5141c414f908cd8014a207253b5 | 6849d3efa532450c5ee7be82 | 1744891357402.ogg | WHATSAPP | 68499de774ee334b8f741f98 | 2025-06-11 19:07:28.413000 | AUDIO | 86529.0 |
| 6849d3f0a532450c5ee7beb5 | 6849a58e74ee334b8f74206a | 2025-06-11 19:07:28.422000 | 81a10051eba4419a8d87f46d545b8147 | 6849d3efa532450c5ee7be94 | 1743768327440.ogg | WHATSAPP | 68499de774ee334b8f741f98 | 2025-06-11 19:07:28.422000 | AUDIO | 45787.0 |
| 6849d3f0a532450c5ee7beb6 | 6849a58c74ee334b8f741fd3 | 2025-06-11 19:07:28.426000 | 31c68d0ae543483aa5a27fb1dd1c88ab | 6849d3f0a532450c5ee7be9a | 1744891370199.ogg | WHATSAPP | 68499de774ee334b8f741f98 | 2025-06-11 19:07:28.426000 | AUDIO | 19867.0 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.claim_files;
```

### Recent Data
```sql
SELECT *
FROM silver_mongo_legal_core_production.claim_files
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:22:03 UTC*
*Source: silver_mongo_legal_core_production.claim_files*
