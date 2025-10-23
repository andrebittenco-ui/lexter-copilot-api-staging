# Goals Table

**Full Table Name**: `ftran_google_sheets.goals`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 13

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `week` | date | ✓ | - | - |
| `goal` | integer | ✓ | - | - |
| `lead_stage` | varchar | ✓ | - | - |
| `week_or_month` | date | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.goals LIMIT 5;
```

| _row | _fivetran_synced | week | goal | lead_stage | week_or_month |
| --- | --- | --- | --- | --- | --- |
| 5 | 2025-06-19 03:17:55.131000+00:00 | NULL | 18 | 2_Em fechamento comercial | 2025-04-21 |
| 10 | 2025-06-19 03:17:55.131000+00:00 | NULL | 27 | 2_Em fechamento comercial | 2025-05-26 |
| 3 | 2025-06-19 03:17:55.131000+00:00 | NULL | 20 | 2_Em fechamento comercial | 2025-04-07 |
| 8 | 2025-06-19 03:17:55.131000+00:00 | NULL | 25 | 2_Em fechamento comercial | 2025-05-12 |
| 13 | 2025-06-19 03:17:55.131000+00:00 | NULL | 15 | 2_Em fechamento comercial | 2025-06-16 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.goals;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.goals
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:10:29 UTC*
*Source: ftran_google_sheets.goals*
