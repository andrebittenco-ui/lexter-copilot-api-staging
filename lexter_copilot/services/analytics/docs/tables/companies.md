# Companies Table

**Full Table Name**: `ftran_google_sheets.companies`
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
| `company_id` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.companies LIMIT 5;
```

| _row | _fivetran_synced | company_id |
| --- | --- | --- |
| 1 | 2025-04-12 15:48:27.283000+00:00 | 67bc9f8b38430bcc74d5b31d |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.companies;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.companies
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:10:08 UTC*
*Source: ftran_google_sheets.companies*
