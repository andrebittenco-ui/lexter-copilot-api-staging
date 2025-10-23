# Database Schemas

This document provides detailed information about the database schemas available for analytics queries.

## Main Database

**Database Name**: `gold_data_eng_production`

## Tables Overview

### 1. Claims Table
**Table Name**: `silver_mongo_legal_core_production.claims`

The main table containing claim/case information.

#### Key Columns

| Column | Type | Description | Example Values |
|--------|------|-------------|----------------|
| `_id` | string | Unique claim identifier | "507f1f77bcf86cd799439011" |
| `partner_id` | string | Partner organization identifier | "partner_123" |
| `status` | string | Current claim status | "active", "closed", "pending" |
| `stage` | string | Current processing stage | "triage", "docs_collection", "analysis" |
| `ai_enabled` | boolean | Whether AI assistance is enabled | true, false |
| `created_at` | timestamp | Claim creation timestamp | "2024-01-15T10:30:00Z" |
| `updated_at` | timestamp | Last update timestamp | "2024-01-16T14:20:00Z" |
| `last_contact` | timestamp | Last contact with applicant | "2024-01-16T09:15:00Z" |
| `claim_type` | string | Type of claim | "bpc_loas", "consumer_airline" |
| `applicant_info` | object | Applicant personal information | JSON object |
| `case_summary` | string | Summary of the case | "Applicant requesting BPC..." |

#### Common Query Patterns

```sql
-- Count claims by status
SELECT status, COUNT(*) as count
FROM {{CLAIMS_TABLE}}
WHERE created_at >= date_trunc('month', current_date)
GROUP BY status;

-- Claims by partner
SELECT partner_id, COUNT(*) as total_claims
FROM {{CLAIMS_TABLE}}
WHERE created_at >= current_date - interval '30 days'
GROUP BY partner_id
ORDER BY total_claims DESC;

-- AI-enabled claims analysis
SELECT ai_enabled, AVG(date_diff('day', created_at, updated_at)) as avg_processing_days
FROM {{CLAIMS_TABLE}}
WHERE status = 'closed'
GROUP BY ai_enabled;
```

### 2. Events Table
**Table Name**: `silver_mongo_legal_core_production.events`

Records important events and stage changes in claims.

#### Key Columns

| Column | Type | Description | Example Values |
|--------|------|-------------|----------------|
| `_id` | string | Unique event identifier | "507f1f77bcf86cd799439012" |
| `claim_id` | string | Associated claim identifier | "507f1f77bcf86cd799439011" |
| `event_type` | string | Type of event | "stage_change", "abandonment", "completion" |
| `from_stage` | string | Previous stage (for stage changes) | "triage" |
| `to_stage` | string | New stage (for stage changes) | "docs_collection" |
| `timestamp` | timestamp | When the event occurred | "2024-01-15T11:00:00Z" |
| `metadata` | object | Additional event information | JSON object |
| `user_id` | string | User who triggered the event | "user_123" |

#### Common Query Patterns

```sql
-- Stage transition analysis
SELECT from_stage, to_stage, COUNT(*) as transitions
FROM {{EVENTS_TABLE}}
WHERE event_type = 'stage_change'
  AND timestamp >= current_date - interval '7 days'
GROUP BY from_stage, to_stage;

-- Abandonment analysis
SELECT date_trunc('day', timestamp) as date, COUNT(*) as abandonments
FROM {{EVENTS_TABLE}}
WHERE event_type = 'abandonment'
  AND timestamp >= current_date - interval '30 days'
GROUP BY date_trunc('day', timestamp)
ORDER BY date;
```

### 3. Messages Table
**Table Name**: `silver_mongo_legal_core_production.messages`

Contains communication history between system and applicants.

#### Key Columns

| Column | Type | Description | Example Values |
|--------|------|-------------|----------------|
| `_id` | string | Unique message identifier | "507f1f77bcf86cd799439013" |
| `claim_id` | string | Associated claim identifier | "507f1f77bcf86cd799439011" |
| `sender` | string | Who sent the message | "applicant", "system", "lawyer" |
| `message_type` | string | Type of message | "text", "document", "audio" |
| `content` | string | Message content | "I need help with my claim" |
| `timestamp` | timestamp | When message was sent | "2024-01-15T12:30:00Z" |
| `is_read` | boolean | Whether message was read | true, false |
| `metadata` | object | Additional message info | JSON object |

#### Common Query Patterns

```sql
-- Message volume analysis
SELECT date_trunc('hour', timestamp) as hour,
       sender,
       COUNT(*) as message_count
FROM {{MESSAGES_TABLE}}
WHERE timestamp >= current_date - interval '7 days'
GROUP BY date_trunc('hour', timestamp), sender
ORDER BY hour;

-- Response time analysis
WITH response_times AS (
  SELECT claim_id,
         timestamp - LAG(timestamp) OVER (PARTITION BY claim_id ORDER BY timestamp) as response_time
  FROM {{MESSAGES_TABLE}}
  WHERE sender = 'system'
)
SELECT AVG(response_time) as avg_response_time,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY response_time) as median_response_time
FROM response_times
WHERE response_time IS NOT NULL;
```

### 4. Partner Table
**Table Name**: `ftran_google_sheets.partner`

Partner configuration and information.

#### Key Columns

| Column | Type | Description | Example Values |
|--------|------|-------------|----------------|
| `partner_id` | string | Unique partner identifier | "partner_123" |
| `name` | string | Partner organization name | "Law Firm ABC" |
| `type` | string | Type of partner | "law_firm", "clinic", "nonprofit" |
| `region` | string | Geographic region | "SP", "RJ", "MG" |
| `status` | string | Partner status | "active", "inactive", "pending" |
| `configuration` | object | Partner-specific settings | JSON object |
| `created_at` | timestamp | When partnership started | "2023-01-01T00:00:00Z" |

#### Common Query Patterns

```sql
-- Partner distribution by region
SELECT region, COUNT(*) as partner_count
FROM {{PARTNER_TABLE}}
WHERE status = 'active'
GROUP BY region;

-- Partner performance (requires join with claims)
SELECT p.name,
       COUNT(c._id) as total_claims,
       SUM(CASE WHEN c.status = 'closed' THEN 1 ELSE 0 END) as closed_claims
FROM {{PARTNER_TABLE}} p
LEFT JOIN {{CLAIMS_TABLE}} c ON p.partner_id = c.partner_id
WHERE p.status = 'active'
GROUP BY p.name
ORDER BY total_claims DESC;
```

### 5. Test Applicants Table
**Table Name**: `ftran_google_sheets.test_applicant_phone_numbers`

Test phone numbers to exclude from production analysis.

#### Key Columns

| Column | Type | Description | Example Values |
|--------|------|-------------|----------------|
| `phone_number` | string | Test phone number | "+5511999999999" |
| `description` | string | Purpose of test number | "Integration testing" |
| `created_at` | timestamp | When added to test list | "2024-01-01T00:00:00Z" |

#### Usage Notes

- Always exclude test applicants from production analytics
- Use this table to filter out test data in your queries

```sql
-- Example: Exclude test applicants from claim analysis
SELECT COUNT(*) as production_claims
FROM {{CLAIMS_TABLE}} c
WHERE NOT EXISTS (
  SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t
  WHERE t.phone_number = c.applicant_info.phone_number
);
```

## Query Best Practices

### 1. Always Use Table Placeholders
Use placeholder syntax in your queries for portability:
```sql
SELECT * FROM {{CLAIMS_TABLE}} -- Good
SELECT * FROM silver_mongo_legal_core_production.claims -- Avoid
```

### 2. Filter by Date Ranges
Most analytics should include time filters for performance:
```sql
WHERE created_at >= current_date - interval '30 days'
```

### 3. Exclude Test Data
Always filter out test applicants in production analytics:
```sql
WHERE NOT EXISTS (
  SELECT 1 FROM {{TEST_APPLICANTS_TABLE}} t
  WHERE t.phone_number = applicant_info.phone_number
)
```

### 4. Use Appropriate Aggregations
Group by meaningful time periods:
```sql
date_trunc('day', timestamp)    -- Daily aggregation
date_trunc('week', timestamp)   -- Weekly aggregation
date_trunc('month', timestamp)  -- Monthly aggregation
```

## Data Quality Considerations

### Claims Table
- Some older claims may have incomplete `applicant_info`
- `ai_enabled` field was introduced later, older claims may be NULL
- `last_contact` may be NULL for claims without contact

### Events Table
- Not all stage changes may be recorded for older claims
- `metadata` structure varies by event type
- Some events may be missing `user_id` for automated events

### Messages Table
- Message content may be truncated for very long messages
- `metadata` structure varies by message type
- Audio messages store content as transcription

### Partner Table
- Configuration JSON structure varies by partner type
- Some partners may have outdated configuration

## Performance Tips

1. **Use Date Filters**: Always include date filters to limit data scope
2. **Limit Results**: Use LIMIT for exploratory queries
3. **Index-Friendly Queries**: Filter on indexed columns like `_id`, `claim_id`, `partner_id`
4. **Avoid SELECT ***: Select only needed columns for better performance
5. **Use Appropriate JOINs**: LEFT JOIN when you want to keep all records from the left table
