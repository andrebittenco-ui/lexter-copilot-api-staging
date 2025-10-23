# Mql Source Table

**Full Table Name**: `ftran_google_sheets.mql_source`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 15

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `mql_source` | varchar | ✓ | - | - |
| `mql_source_type` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.mql_source LIMIT 5;
```

| _row | _fivetran_synced | mql_source | mql_source_type |
| --- | --- | --- | --- |
| 5 | 2025-02-03 21:18:21.378000+00:00 | Formulário de [LP] 10 tarefas para otimizar seu... | site |
| 10 | 2025-02-03 21:18:21.379000+00:00 | .MuiBox-root, .css-178wixa | site |
| 15 | 2025-02-03 21:18:21.379000+00:00 | Formulário Site 2025 - Especialistas Virtuais | site |
| 3 | 2025-02-03 21:18:21.378000+00:00 | listas disparos comunicao.xlsx - Base launch pa... | site |
| 8 | 2025-02-03 21:18:21.379000+00:00 | Users_and_Companies__06.03.24.csv | site |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.mql_source;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.mql_source
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:11:54 UTC*
*Source: ftran_google_sheets.mql_source*
