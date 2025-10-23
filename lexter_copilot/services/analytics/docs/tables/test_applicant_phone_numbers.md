# Test Applicant Phone Numbers Table

**Full Table Name**: `ftran_google_sheets.test_applicant_phone_numbers`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 16

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `applicant_phone_number` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.test_applicant_phone_numbers LIMIT 5;
```

| _row | _fivetran_synced | applicant_phone_number |
| --- | --- | --- |
| 5 | 2025-07-05 14:58:22.616000+00:00 | 5511965899893 |
| 10 | 2025-07-05 14:58:22.616000+00:00 | 5511999616875 |
| 15 | 2025-07-05 14:58:22.616000+00:00 | 557998996675 |
| 3 | 2025-07-05 14:58:22.615000+00:00 | 5511950206297 |
| 8 | 2025-07-05 14:58:22.616000+00:00 | 5511995364733 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.test_applicant_phone_numbers;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.test_applicant_phone_numbers
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:13:17 UTC*
*Source: ftran_google_sheets.test_applicant_phone_numbers*
