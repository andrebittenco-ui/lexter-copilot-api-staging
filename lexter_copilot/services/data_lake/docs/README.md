# Data Lake Service

A generic service for executing queries against the data lake using AWS Athena. This service provides a centralized, reusable interface for data lake operations across all jobs and agents.

## Overview

The Data Lake Service provides:
- Generic SQL query execution against AWS Athena
- Environment-specific query management (staging/production)
- Automatic placeholder replacement for table references
- Query performance metrics and logging
- Connection testing and table information retrieval

## Core Components

### DataLakeClient

The main client for executing queries against the data lake.

```python
from lexter_copilot.services.data_lake import DataLakeClient

# Initialize client
client = DataLakeClient(database="gold_data_eng_production")

# Execute query from file
df = client.execute_query(Path("query.sql"))

# Execute query with metrics
result = client.execute_query_with_metrics(Path("query.sql"))

# Execute query from string
df = client.execute_query_from_string("SELECT * FROM table LIMIT 10")
```

### Key Features

1. **Environment-Specific Queries**: Automatically selects the appropriate query based on the `STAGE` environment variable
2. **Placeholder Replacement**: Automatically replaces table placeholders like `{{CLAIMS_TABLE}}` with actual table names
3. **Performance Monitoring**: Tracks execution time and row counts
4. **Error Handling**: Robust error handling with detailed logging

## Configuration

The service uses the `cfg.data_lake` configuration:

```python
# In config.py
class AppConfigDataLake:
    DATABASE: str = "gold_data_eng_production"
    CLAIMS_TABLE: str = "silver_mongo_legal_core_production.claims"
    EVENTS_TABLE: str = "silver_mongo_legal_core_production.events"
    PARTNER_TABLE: str = "ftran_google_sheets.partner"
    TEST_APPLICANTS_TABLE: str = "ftran_google_sheets.test_applicant_phone_numbers"
```

## Main Data Lake Tables

### Claims Table
- **Production**: `silver_mongo_legal_core_production.claims`
- **Staging**: `silver_mongo_legal_core_staging.claims`
- **Description**: Main table containing claim information including partner_id, status, stage, ai_enabled, last_contact, etc.

### Events Table
- **Production**: `silver_mongo_legal_core_production.events`
- **Staging**: `silver_mongo_legal_core_staging.events`
- **Description**: Event tracking table with claim stage changes, abandonments, and other events

### Partner Table
- **Production/Staging**: `ftran_google_sheets.partner`
- **Description**: Partner configuration and information

### Test Applicants Table
- **Production/Staging**: `ftran_google_sheets.test_applicant_phone_numbers`
- **Description**: Test phone numbers to exclude from production processing

## Usage Examples

### Basic Query Execution

```python
from pathlib import Path
from lexter_copilot.services.data_lake import DataLakeClient

client = DataLakeClient()
df = client.execute_query(Path("queries/my_query.sql"))
```

### Query with Parameters

```python
params = {"partner_id": "123", "days_back": 7}
df = client.execute_query(Path("queries/parameterized_query.sql"), params=params)
```

### Environment-Specific Queries

```python
# Uses unanswered_claims_production.sql or unanswered_claims_staging.sql
# based on STAGE environment variable
from lexter_copilot.services.data_lake.helpers import get_environment_specific_query

queries_dir = Path("queries")
query_path = get_environment_specific_query(queries_dir, "unanswered_claims")
if query_path:
    df = client.execute_query(query_path)
```

### Query Validation

```python
from lexter_copilot.services.data_lake.helpers import validate_query_file

required_placeholders = ["{{CLAIMS_TABLE}}", "{{EVENTS_TABLE}}"]
is_valid = validate_query_file(Path("query.sql"), required_placeholders)
```

## SQL Query Placeholders

The service automatically replaces the following placeholders:

- `{{CLAIMS_TABLE}}` → Actual claims table reference
- `{{EVENTS_TABLE}}` → Actual events table reference
- `{{PARTNER_TABLE}}` → Actual partner table reference
- `{{TEST_APPLICANTS_TABLE}}` → Actual test applicants table reference

### Example SQL Query

```sql
-- Query with placeholders
SELECT
    c.partner_id,
    c._id as claim_id,
    c.stage,
    c.ai_enabled,
    c.last_contact
FROM {{CLAIMS_TABLE}} c
INNER JOIN {{PARTNER_TABLE}} p ON p.partner_id = c.partner_id
WHERE c.status = 'ACTIVE'
    AND c.ai_enabled = true
    AND c.last_contact <= CURRENT_TIMESTAMP - INTERVAL '2' HOUR
```

## Performance Monitoring

The service provides performance categorization:

- **FAST**: < 5 seconds
- **MEDIUM**: 5-15 seconds
- **SLOW**: 15-30 seconds
- **VERY_SLOW**: > 30 seconds

## Error Handling

The service includes robust error handling:

- Returns empty DataFrame on query failure
- Logs detailed error messages
- Provides performance metrics even on failure
- Graceful fallback for missing files

## Best Practices

1. **Use Environment-Specific Queries**: Create separate SQL files for staging and production
2. **Validate Queries**: Use validation helpers to ensure required placeholders are present
3. **Monitor Performance**: Use `execute_query_with_metrics()` for performance tracking
4. **Handle Empty Results**: Always check if DataFrame is empty before processing
5. **Use Parameters**: Prefer parameterized queries over string concatenation

## Integration with Jobs

Jobs should use the data lake service instead of implementing their own query logic:

```python
from lexter_copilot.services.data_lake import DataLakeClient
from lexter_copilot.services.data_lake.helpers import get_environment_specific_query

# In your job's lambda_handler.py
def get_candidates():
    client = DataLakeClient()
    queries_dir = Path(__file__).parent / "queries"
    query_path = get_environment_specific_query(queries_dir, "candidates")

    if not query_path:
        logger.error("Query file not found")
        return []

    df = client.execute_query(query_path)
    return df.to_dict("records")
```

This approach ensures consistency, maintainability, and reusability across all data lake operations in the codebase.
