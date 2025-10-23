# Suppliers Costs Table

**Full Table Name**: `ftran_google_sheets.suppliers_costs`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 42

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `criterion` | varchar | ✓ | - | - |
| `supplier` | varchar | ✓ | - | - |
| `fixed_costs` | double | ✓ | - | - |
| `variables_costs` | double | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.suppliers_costs LIMIT 5;
```

| _row | _fivetran_synced | criterion | supplier | fixed_costs | variables_costs |
| --- | --- | --- | --- | --- | --- |
| 22 | 2025-02-21 19:43:23.596000+00:00 | SEARCH_BY_DOCUMENT_SYNC | judit_3k | NULL | 0.8245614035087719 |
| 27 | 2025-02-21 19:43:23.596000+00:00 | SEARCH_BY_DOCUMENT_ASYNC | judit_4k | NULL | 0.0929824561403508 |
| 32 | 2025-02-21 19:43:23.597000+00:00 | SEARCH_BY_CNJ_SYNC | judit_5k | NULL | 0.0614035087719298 |
| 37 | 2025-02-21 19:43:23.597000+00:00 | SEARCH_BY_CNJ_ASYNC | judit_10k | NULL | 0.0245614035087719 |
| 5 | 2025-02-21 19:43:23.596000+00:00 | NULL | juit_20k | NULL | 0.51 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.suppliers_costs;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.suppliers_costs
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:12:57 UTC*
*Source: ftran_google_sheets.suppliers_costs*
