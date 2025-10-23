# Test Users Table

**Full Table Name**: `ftran_google_sheets.test_users`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 137

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `email` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.test_users LIMIT 5;
```

| _row | _fivetran_synced | email |
| --- | --- | --- |
| 91 | 2025-01-16 03:18:31.499000+00:00 | rfl.amd+70@gmail.com |
| 22 | 2025-01-16 03:18:31.496000+00:00 | danielalabella+3@gmail.com |
| 59 | 2025-01-16 03:18:31.498000+00:00 | rfl.amd+*@gmail.com |
| 96 | 2025-01-16 03:18:31.499000+00:00 | rfl.amd+14@gmail.com |
| 27 | 2025-01-16 03:18:31.496000+00:00 | ghdelai@gmail.com |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.test_users;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.test_users
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:13:37 UTC*
*Source: ftran_google_sheets.test_users*
