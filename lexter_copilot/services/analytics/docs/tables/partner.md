# Partner Table

**Full Table Name**: `ftran_google_sheets.partner`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 1

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `partner_id` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.partner LIMIT 5;
```

| _row | _fivetran_synced | partner_id |
| --- | --- | --- |
| 1 | 2025-06-12 15:17:53.108000+00:00 | 68499de774ee334b8f741f98 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.partner;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.partner
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:12:35 UTC*
*Source: ftran_google_sheets.partner*
