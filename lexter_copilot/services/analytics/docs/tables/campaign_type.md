# Campaign Type Table

**Full Table Name**: `ftran_google_sheets.campaign_type`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 46

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `campaign_name` | varchar | ✓ | - | - |
| `media_source` | varchar | ✓ | - | - |
| `campaign_type` | varchar | ✓ | - | - |
| `campaign_group_name` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.campaign_type LIMIT 5;
```

| _row | _fivetran_synced | campaign_name | media_source | campaign_type | campaign_group_name |
| --- | --- | --- | --- | --- | --- |
| 22 | 2025-02-03 21:37:40.011000+00:00 | [LF] Search Lexter.AI - LP #2 | google_ads | site | Lexter - Petição |
| 27 | 2025-02-03 21:37:40.012000+00:00 | [LF] Search - Cível | google_ads | site | Modelos |
| 32 | 2025-02-03 21:37:40.013000+00:00 | [LF] Display | google_ads | site | Remarketing |
| 37 | 2025-02-03 21:37:40.013000+00:00 | [LF] Search - Geral | google_ads | site | Lexter.AI - Institucional |
| 5 | 2025-02-03 21:37:40.010000+00:00 | [Lexter] Cases Assistente Lexter — Novo Fluxo | meta | site | NULL |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.campaign_type;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.campaign_type
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:09:48 UTC*
*Source: ftran_google_sheets.campaign_type*
