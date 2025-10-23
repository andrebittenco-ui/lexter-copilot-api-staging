# Partner Channels Table

**Full Table Name**: `silver_mongo_legal_core_production.partner_channels`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 4
- **Earliest Record**: 2025-06-12 13:45:44.587000
- **Latest Record**: 2025-07-08 20:56:09.901000
- **Last Updated**: 2025-07-15 21:00:48.162000

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `configuration` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |
| `updated_at` | timestamp(3) | ✓ | - | - |
| `benefit` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.partner_channels LIMIT 5;
```

| _id | configuration | created_at | partner_id | updated_at | benefit |
| --- | --- | --- | --- | --- | --- |
| h4d35mCH | {"apiKey": "abcdaea33846939a3f0c388ca442ca51:a6... | 2025-06-12 13:45:44.587000 | 684ad9c979804ce9e1e7ad71 | 2025-07-15 21:00:48.162000 | BPC_LOAS |
| 6m56lBCH | {"apiKey": "ad1e6e8491b181d994273e860284167a:c3... | 2025-06-23 14:41:39.380000 | 68499de774ee334b8f741f98 | 2025-07-15 20:58:25.885000 | BPC_LOAS |
| ofMlUkCH | {"apiKey": "e1409feb0c96ad8dcdcc0c714212dc01:8f... | 2025-07-03 16:57:34.361000 | 6866b285fd0185fb5bd22194 | 2025-07-15 20:58:25.889000 | nan |
| FIqKFTCH | {"apiKey": "198de57e0ee9ffda86e5c4d0d8b163be:b3... | 2025-07-08 20:56:09.901000 | 686d85acd315263efd54bc8e | 2025-07-15 20:58:22.323000 | AIRLINE_DISPUTE |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.partner_channels;
```

### Recent Data
```sql
SELECT *
FROM silver_mongo_legal_core_production.partner_channels
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:24:54 UTC*
*Source: silver_mongo_legal_core_production.partner_channels*
