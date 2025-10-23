# Llm Costs Table

**Full Table Name**: `ftran_google_sheets.llm_costs`
**Table Type**: BASE TABLE
**Description**: No description available

## Overview

No description available

## Table Statistics

- **Total Rows**: 53

## Column Schema

| Column | Type | Nullable | Default | Description |
|--------|------|----------|---------|-------------|
| `_row` | bigint | ✗ | - | - |
| `_fivetran_synced` | timestamp(6) with time zone | ✓ | - | - |
| `prompt_tokens_cost` | double | ✓ | - | - |
| `provider` | varchar | ✓ | - | - |
| `completion_tokens_cost` | double | ✓ | - | - |
| `input_model` | varchar | ✓ | - | - |

## Sample Data

```sql
SELECT * FROM ftran_google_sheets.llm_costs LIMIT 5;
```

| _row | _fivetran_synced | prompt_tokens_cost | provider | completion_tokens_cost | input_model |
| --- | --- | --- | --- | --- | --- |
| 22 | 2025-06-17 19:39:37.032000+00:00 | 0.15 | gemini | 0.6 | gemini-2.0-flash |
| 27 | 2025-06-17 19:39:37.032000+00:00 | 3.0 | openai | 4.0 | gpt-35-turbo-16k |
| 32 | 2025-06-17 19:39:37.032000+00:00 | NULL | openai | NULL | gpt-4-turbo |
| 37 | 2025-06-17 19:39:37.032000+00:00 | 75.0 | openai | 150.0 | gpt-4.5-preview |
| 5 | 2025-06-17 19:39:37.032000+00:00 | 3.0 | aws | 15.0 | anthropic.claude-3-sonnet-20240229-v1:0 |

## Common Query Patterns

### Basic Count
```sql
SELECT COUNT(*) as total_records
FROM ftran_google_sheets.llm_costs;
```

### Recent Data
```sql
SELECT *
FROM ftran_google_sheets.llm_costs
WHERE _fivetran_synced >= current_date - interval '7 days'
ORDER BY _fivetran_synced DESC;
```


---

*Documentation generated on 2025-07-15 21:11:12 UTC*
*Source: ftran_google_sheets.llm_costs*
