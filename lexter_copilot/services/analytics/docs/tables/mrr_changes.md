# Mrr Changes Table

**Full Table Name**: `ftran_google_sheets.mrr_changes`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 2,738

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `event_type` | varchar | ✓ | - | - |
| `mrr_change` | double | ✓ | - | - |
| `currency` | varchar | ✓ | - | - |
| `event_timestamp` | timestamp(6) | ✓ | - | - |
| `customer_id` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.mrr_changes LIMIT 5;
```

| _row | _fivetran_synced | event_type | mrr_change | currency | event_timestamp | customer_id |
| --- | --- | --- | --- | --- | --- | --- |
| 1737 | 2025-05-09 21:17:53.539000+00:00 | Churn | -59.0 | brl | 2024-11-13 12:15:01 | cus_Qty9oI9xmC00Nc |
| 855 | 2025-05-09 21:17:53.532000+00:00 | Churn | -199.0 | brl | 2024-09-03 17:05:41 | cus_QPLJncJ85Ehdsl |
| 2722 | 2025-05-09 21:17:53.558000+00:00 | Churn | -199.0 | brl | 2025-05-05 14:43:54 | cus_PrfQEqimC9qbmp |
| 683 | 2025-05-09 21:17:53.531000+00:00 | New | 59.0 | brl | 2024-08-18 21:28:32 | cus_QgdwIFNZyNYysP |
| 1909 | 2025-05-09 21:17:53.552000+00:00 | Reactivation | 199.0 | brl | 2024-12-02 15:16:28 | cus_QzPJb6PwexaFFM |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.mrr_changes;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.mrr_changes
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:12:14 UTC*
*Source: ftran_google_sheets.mrr_changes*
