# Lead Stage Events Table

**Full Table Name**: `gold_data_eng_production.lead_stage_events`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 16,664

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `companyid` | varchar | ✓ | - | - |
| `applicantphonenumber` | varchar | ✓ | - | - |
| `category` | varchar | ✓ | - | - |
| `eventname` | varchar | ✓ | - | - |
| `createdat` | timestamp(3) | ✓ | - | - |
| `reasontype` | varchar | ✓ | - | - |
| `reasondetails` | varchar | ✓ | - | - |
| `source` | varchar | ✓ | - | - |
| `createdatdate` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM gold_data_eng_production.lead_stage_events LIMIT 5;
```

| companyid | applicantphonenumber | category | eventname | createdat | reasontype | reasondetails | source | createdatdate |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 67bc9f8b38430bcc74d5b31d | 5511912251176 | stage_change | 9_to_Abandonado | 2025-06-26 22:10:30.165000 | CLIENT_ABANDONED | Chat abandonado: Etapa do funil marcada como ab... | lexter_bsp_companies_chat | 2025-06-26 |
| 67bc9f8b38430bcc74d5b31d | 5511975393114 | stage_change | 9_to_Abandonado | 2025-06-26 22:10:30.165000 | CLIENT_ABANDONED | Chat abandonado: Etapa do funil marcada como ab... | lexter_bsp_companies_chat | 2025-06-26 |
| 67bc9f8b38430bcc74d5b31d | 553171105799 | stage_change | 9_to_Abandonado | 2025-06-26 22:10:30.165000 | CLIENT_ABANDONED | Chat abandonado: Etapa do funil marcada como ab... | lexter_bsp_companies_chat | 2025-06-26 |
| 67bc9f8b38430bcc74d5b31d | 5512992286641 | stage_change | 9_to_Abandonado | 2025-06-26 22:10:30.165000 | CLIENT_ABANDONED | Chat abandonado: Etapa do funil marcada como ab... | lexter_bsp_companies_chat | 2025-06-26 |
| 67338a654b870b1bad808b29 | 558499184662 | stage_change | 9_to_Abandonado | 2025-06-26 22:10:30.165000 | CLIENT_ABANDONED | Chat abandonado: Etapa do funil marcada como ab... | lexter_bsp_companies_chat | 2025-06-26 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM gold_data_eng_production.lead_stage_events;
```

### Recent Data
```sql
SELECT *
FROM gold_data_eng_production.lead_stage_events
WHERE createdat >= current_date - interval '7 days'
ORDER BY createdat DESC;
```


---

*Documentation generated on 2025-07-15 21:16:12 UTC*
*Source: gold_data_eng_production.lead_stage_events*
