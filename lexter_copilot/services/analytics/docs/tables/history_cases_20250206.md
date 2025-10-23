# History Cases 20250206 Table

**Full Table Name**: `ftran_google_sheets.history_cases_20250206`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 4,866

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `chatid` | varchar | ✓ | - | - |
| `origin` | varchar | ✓ | - | - |
| `userid` | varchar | ✓ | - | - |
| `lastmodifiedat` | timestamp(6) | ✓ | - | - |
| `threadid` | varchar | ✓ | - | - |
| `createdat` | timestamp(6) | ✓ | - | - |
| `companyid` | varchar | ✓ | - | - |
| `name` | varchar | ✓ | - | - |
| `step` | varchar | ✓ | - | - |
| `id` | varchar | ✓ | - | - |
| `legalarea` | varchar | ✓ | - | - |
| `applicantid` | varchar | ✓ | - | - |
| `ticketid` | varchar | ✓ | - | - |
| `status` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.history_cases_20250206 LIMIT 5;
```

| _row | _fivetran_synced | chatid | origin | userid | lastmodifiedat | threadid | createdat | companyid | name | step | id | legalarea | applicantid | ticketid | status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 4643 | 2025-03-11 03:17:54.219000+00:00 | NULL | MANUALLY_CREATED | 6686f86084c308273f5f3d0b | NULL | a514014a-9c4c-4da8-8ca6-a09b55169c95 | 2025-01-30 20:18:54.429000 | 6686f86084c308273f5f3d08 | contestação | MANUALLY_CREATED | 2f291e68-c849-4f49-b46d-f18e20fcfd1d | NULL | NULL | NULL | ACTIVE |
| 3589 | 2025-03-11 03:17:54.214000+00:00 | NULL | MANUALLY_CREATED | 677d7e74bc44bdbc6a203fec | NULL | 01d88860-c65f-420e-87a8-1e8c9dbc942f | 2025-01-28 11:56:52.046000 | 677d7e74bc44bdbc6a203fe9 | ROME | MANUALLY_CREATED | 5fff7078-fdab-422e-82b8-6c262fee9a33 | NULL | NULL | NULL | ACTIVE |
| 2791 | 2025-03-11 03:17:54.210000+00:00 | NULL | MANUALLY_CREATED | 66e9d4e6924f44b627a3312d | NULL | af7d64fc-ea83-4625-ae94-a26b9d66e655 | 2025-01-24 18:51:51.675000 | 66e9d4e5924f44b627a3312a | Apelação | MANUALLY_CREATED | 04a6ee27-3aad-473b-9cf5-b1d9e4fcd3a0 | NULL | NULL | NULL | ACTIVE |
| 1737 | 2025-03-11 03:17:54.207000+00:00 | NULL | MANUALLY_CREATED | 6787f0b4b7fc520a4d51b614 | NULL | befbb092-04b5-4dd7-846c-9dee0cea55a5 | 2025-01-21 23:29:22.943000 | 6787f0b4b7fc520a4d51b611 | Petição Inicial Adriana x Itau | MANUALLY_CREATED | 4d3f2a6f-b201-4b41-b1c2-9a145013f67c | NULL | NULL | NULL | ACTIVE |
| 683 | 2025-03-11 03:17:54.204000+00:00 | 5521935003716_5521986236739 | ASSISTANT_CREATED_FROM_CHAT | NULL | 2024-12-20 16:54:21.773000 | 0097a27e-c616-4dc6-91a0-b53f69ce4487 | 2024-12-20 15:49:33.727000 | 66f326f577add422030cdcc7 | Novo Caso - Lucia Helena ✍️ | SUMMARY_GENERATED | d3a89808-2f70-45c9-b6ac-61f4f34720bb | - Direito do Consumidor | 6079fd9f-0718-4f61-8534-fb512f7edf36 | NULL | ACTIVE |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.history_cases_20250206;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.history_cases_20250206
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:10:52 UTC*
*Source: ftran_google_sheets.history_cases_20250206*
