# Failed Events Table

**Full Table Name**: `silver_mongo_legal_core_production.failed_events`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 22

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_id` | varchar | ✓ | - | - |
| `created_at` | timestamp(3) | ✓ | - | - |
| `data` | varchar | ✓ | - | - |
| `type` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM silver_mongo_legal_core_production.failed_events LIMIT 5;
```

| _id | created_at | data | type |
| --- | --- | --- | --- |
| 687004419e222d6f9c205980 | 2025-07-10 18:19:45.824000 | {"type": "integration", "event": "WHATSAPP_EVEN... | pubsub |
| 687006129e222d6f9c205a29 | 2025-07-10 18:27:30.024000 | {"type": "integration", "event": "WHATSAPP_EVEN... | pubsub |
| 687006e79e222d6f9c205aab | 2025-07-10 18:31:03.824000 | {"type": "integration", "event": "WHATSAPP_EVEN... | pubsub |
| 6870088d9e222d6f9c205b83 | 2025-07-10 18:38:05.218000 | {"type": "integration", "event": "WHATSAPP_EVEN... | pubsub |
| 687008ae9e222d6f9c205b8b | 2025-07-10 18:38:38.917000 | {"type": "integration", "event": "WHATSAPP_EVEN... | pubsub |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM silver_mongo_legal_core_production.failed_events;
```

### Recent Data
```sql
SELECT *
FROM silver_mongo_legal_core_production.failed_events
WHERE created_at >= current_date - interval '7 days'
ORDER BY created_at DESC;
```


---

*Documentation generated on 2025-07-15 21:23:41 UTC*
*Source: silver_mongo_legal_core_production.failed_events*
