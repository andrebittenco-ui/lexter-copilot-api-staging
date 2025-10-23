# LAAS Unanswered Claims Monitoring Job

Automated job that identifies and processes claims requiring attention due to pending applicant messages without agent responses.

## Overview

This job implements a hybrid approach for efficient claim monitoring:
1. **Data Lake Pre-filtering**: SQL query identifies candidate claims
2. **Individual API Validation**: Real-time verification using `get_claim()`
3. **WhatsApp Worker Processing**: Triggers automated responses

## Key Features

- **Hybrid Architecture**: Data lake + individual API validation
- **Feature Flag Control**: `FUP_UNANSWERED_CLAIMS_MONITORING`
- **Environment Specific**: Staging and production configurations
- **Error Isolation**: Individual claim failures don't stop the job
- **Performance Optimized**: Individual API calls instead of bulk operations
- **Slack Notifications**: Automated alerts when claims are processed

## Eligibility Criteria

Claims must meet ALL conditions:
- Status: `ACTIVE`
- AI enabled: `true`
- Last message sender: `APPLICANT`
- Message age: > 2 hours
- No agent response after last applicant message

## Configuration

| Environment | Frequency | Database | Timeout |
|-------------|-----------|----------|---------|
| Staging | 30 min | `gold_data_eng_staging` | 900s |
| Production | 15 min | `gold_data_eng_production` | 900s |

## File Structure

```
.
├── lambda_handler.py          # Main job logic
├── schemas.py                 # Data structures
├── queries/                   # SQL queries
│   ├── unanswered_claims_staging.sql
│   └── unanswered_claims_production.sql
├── Dockerfile.laas-unanswered-claims-monitoring
└── README.md                  # This file
```

## Usage

The job runs automatically via cron schedule. For manual execution:

```python
from lexter_copilot.jobs.laas_unanswered_claims_monitoring.lambda_handler import handler

# Manual execution
result = handler({}, {})
```

## Response Format

```json
{
  "statusCode": 200,
  "body": {
    "message": "Job completed successfully",
    "stats": {
      "total_candidate_claims": 500,
      "validated_claims": 150,
      "eligible_claims": 12,
      "successful_executions": 11,
      "failed_executions": 1
    },
    "performance": {
      "data_lake_query_time": "2.5s",
      "api_validation_time": "8.2s",
      "total_execution_time": "15.8s"
    }
  }
}
```

## Dependencies

- **AWS Services**: Lambda, EventBridge, Athena, CloudWatch
- **External APIs**: LAAS Core API, Step Functions
- **Data Sources**: Data Lake (Athena), LaunchDarkly
- **Python Libraries**: `awswrangler`, `pandas`, `boto3`

## Development

### Local Testing
```bash
# Run job locally
python -m lexter_copilot.jobs.laas_unanswered_claims_monitoring.lambda_handler
```

### SQL Query Development
```bash
# Test queries in Athena console
# Use environment-specific query files in queries/
```

## Monitoring

- **CloudWatch Logs**: Detailed execution logs
- **Metrics**: Performance and business metrics
- **Alerting**: SNS notifications for failures
- **Slack Notifications**: Real-time alerts when claims are processed
- **Dashboard**: Real-time monitoring (future)

### Slack Notifications

The job automatically sends Slack notifications to the `#alertas` channel when claims are processed:

- **Trigger**: When eligible claims are found and WhatsApp workers are started
- **Content**: Total claims found, partners affected, claim IDs by partner
- **Format**: Yellow warning alert with structured fields
- **Channel**: `#alertas` (configurable)

**Example Notification:**
```
⚠️ Unanswered Claims Detection - Processing Started
Total Claims Found: 12
Partners Affected: 3
Action Taken: WhatsApp workers started for automatic response
Environment: PRODUCTION

Claims by Partner:
Partner ABC123: 5 claims
  • claim_456, claim_789, claim_101, claim_202, claim_303
Partner DEF456: 4 claims
  • claim_404, claim_505, claim_606, claim_707
Partner GHI789: 3 claims
  • claim_808, claim_909, claim_111
```

## Performance

- **Data Lake Query**: ~3-5 seconds for 1000+ claims
- **Individual API Calls**: ~200ms average per claim
- **Total Execution**: ~30-60 seconds for typical volumes
- **Memory Usage**: <512MB typical, 1024MB allocated

## Error Handling

- Individual claim failures are isolated and logged
- Job continues processing remaining claims
- Feature flag controls allow quick disabling
- Comprehensive error logging for debugging
