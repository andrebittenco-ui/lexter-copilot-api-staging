# Events Table

**Full Table Name**: `silver_mongo_legal_core_production.events`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 21,701

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `event` | varchar | ✓ | - | - |
| `event_group` | varchar | ✓ | - | - |
| `version` | varchar | ✓ | - | - |
| `target_id` | varchar | ✓ | - | - |
| `target_name` | varchar | ✓ | - | - |
| `aggregate_id` | varchar | ✓ | - | - |
| `aggregate_name` | varchar | ✓ | - | - |
| `previous_values` | varchar | ✓ | - | - |
| `new_values` | varchar | ✓ | - | - |
| `meta` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `payload` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.events LIMIT 5;
```

| _id | event | event_group | version | target_id | target_name | aggregate_id | aggregate_name | previous_values | new_values | meta | created_at | payload |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 6849902774ee334b8f741f5a | USER_CREATED | USER_CREATED | 1 | 6849902674ee334b8f741f59 | user | 6849902674ee334b8f741f59 | users | {} | {} | {"origin": "legal-core", "authorId": "68498a964... | 2025-06-11 14:18:15.468000 | NULL |
| 6849911c74ee334b8f741f5f | USER_CREATED | USER_CREATED | 1 | 6849911b74ee334b8f741f5e | user | 6849911b74ee334b8f741f5e | users | {} | {} | {"origin": "legal-core", "authorId": "68498a964... | 2025-06-11 14:22:20.160000 | NULL |
| 6849917974ee334b8f741f63 | USER_CREATED | USER_CREATED | 1 | 6849917974ee334b8f741f62 | user | 6849917974ee334b8f741f62 | users | {} | {} | {"origin": "legal-core", "authorId": "68498a964... | 2025-06-11 14:23:53.984000 | NULL |
| 684991ee74ee334b8f741f66 | USER_CREATED | USER_CREATED | 1 | 684991ed74ee334b8f741f65 | user | 684991ed74ee334b8f741f65 | users | {} | {} | {"origin": "legal-core", "authorId": "68498a964... | 2025-06-11 14:25:50.428000 | NULL |
| 6849926874ee334b8f741f69 | USER_CREATED | USER_CREATED | 1 | 6849926774ee334b8f741f68 | user | 6849926774ee334b8f741f68 | users | {} | {} | {"origin": "legal-core", "authorId": "68498a964... | 2025-06-11 14:27:52.682000 | NULL |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.events;
```

### Recent Data
```sql
SELECT *
FROM silver_mongo_legal_core_production.events
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:23:24 UTC*
*Source: silver_mongo_legal_core_production.events*
