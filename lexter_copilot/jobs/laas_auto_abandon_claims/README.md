# LAAS Auto Abandon Claims Job

Automated job that manages inactive claims by auto-abandoning SCREENING stage (high volume) after 5 days and alerting for all other stages after 15 days for manual review.

## Overview

This job implements a hybrid approach for efficient claim abandonment management:
1. **Data Lake Pre-filtering**: SQL query identifies abandonment candidates using silver tables
2. **Individual API Validation**: Real-time verification using `get_claim()`
3. **Flexible Processing**: Can either abandon claims or send alerts based on configuration

**Note**: Claims are automatically reactivated when applicants send new messages through the existing agent trigger system, so this job only handles abandonment.

## Key Features

- **Hybrid Architecture**: Data lake + individual API validation
- **Clean Separation**: Lambda handler (orchestration) + logic.py (business logic)
- **Simplified Configuration**: Only specify stages that differ from defaults
- **Feature Flag Control**: `FUP_AUTO_ABANDON_INACTIVE_CLAIMS`
- **Alert-Only Mode**: Can run in notification-only mode without abandoning claims
- **Stage-Specific Thresholds**: Different abandonment periods per claim stage
- **Environment Specific**: Staging and production configurations
- **Error Isolation**: Individual claim failures don't stop the job
- **Performance Optimized**: Individual API calls instead of bulk operations
- **Flexible Alerting**: Configurable Slack notifications with custom channels
- **Context Preservation**: Stores previous stage for automatic restoration by agent system
- **Enhanced Notifications**: Partner names, requester names with clickable links

## Abandonment Criteria

Claims must meet ALL conditions:
- Status: `ACTIVE`
- AI enabled: `true`
- Stage: Not already `ABANDONED`
- Last message sender: `USER` or `AI` (agent)
- Message age: > stage-specific threshold days
- No applicant response after last agent message
- Claim created at least 1 day ago (prevents abandoning fresh claims)

**Stage-Specific Thresholds**: Each claim stage can have its own abandonment threshold. If not specified for a stage, the default `days_threshold` is used. This allows for different business rules - for example, claims in judicial process might need longer response times than initial screening.

## Configuration

| Environment | Frequency | Database | SCREENING Threshold | Other Stages Threshold | Behavior | Timeout |
|-------------|-----------|----------|-------------------|----------------------|----------|---------|
| Staging | 2 hours | `gold_data_eng_staging` | 5 days (auto-abandon) | 15 days (alert-only) | SCREENING auto-abandon only | 900s |
| Production | 1 hour (business hours) | `gold_data_eng_production` | 5 days (auto-abandon) | 15 days (alert-only) | SCREENING auto-abandon only | 900s |

### Job Configuration Parameters

```python
class AutoAbandonClaimsJobConfig:
    days_threshold: int = 5                         # Default days for stages not explicitly configured
    query_limit: int = 1000                         # Maximum candidates per execution
    stage_configs: Dict[str, StageAbandonmentConfig] # Stage-specific configurations
    slack_channel_override: str = None              # Override default Slack channel for alerts
    alert_frequency_limit: int = None               # Max alerts per claim per day to avoid spam

class StageAbandonmentConfig:
    threshold: int                                  # Days without response before action
    auto_abandon_enabled: bool                      # Whether to actually abandon claims for this stage
    send_slack_alerts: bool                         # Whether to send Slack alerts for abandonment
    alert_threshold_reached: bool                   # Whether to send alerts when threshold reached but not abandoning
```

#### Stage-Specific Configuration

Each claim stage can have its own complete configuration, but only stages that differ from the defaults need to be specified. The schema provides smart defaults for non-configured stages:

**Smart Defaults** (applied to all stages not explicitly configured):
- `threshold: 15` - Standard 15-day threshold
- `auto_abandon_enabled: false` - Alert-only mode
- `send_slack_alerts: false` - No abandonment alerts (since not abandoning)
- `alert_threshold_reached: true` - Send threshold notifications for manual review

**Explicit Configuration Example** (only specify stages that are different):
```yaml
stage_configs:
  SCREENING:
    threshold: 5                           # Different: 5 days for initial screening
    auto_abandon_enabled: true             # Different: Auto abandon screening claims
    send_slack_alerts: false               # Different: No alerts for screening
    alert_threshold_reached: false         # Different: No threshold alerts
  # All other stages automatically get the smart defaults above
```

**If you need custom behavior for other stages:**
```yaml
stage_configs:
  SCREENING:
    threshold: 5
    auto_abandon_enabled: true
    send_slack_alerts: false
    alert_threshold_reached: false
  IN_JUDICIAL_PROCESS:
    threshold: 25                          # Custom: Longer threshold for judicial
    # auto_abandon_enabled: false (default)
    # send_slack_alerts: false (default)
    # alert_threshold_reached: true (default)
```

#### Behavior Modes by Stage

**Auto Abandon Stage** (`auto_abandon_enabled: true`):
- **SCREENING ONLY**: Due to high volume and lower complexity
- Claims are automatically abandoned after 5 days without response
- No alerts sent (to avoid notification noise)
- Represents the initial triage stage with highest volume

**Alert-Only Stages** (`auto_abandon_enabled: false`):
- **ALL OTHER STAGES**: Require manual review due to complexity/importance
- Claims are NOT abandoned automatically
- Threshold notifications sent after 15 days for manual review
- Includes: Commercial, Administrative, Judicial, Collection processes
- Team receives alerts to decide whether to manually abandon or continue

**Available Stages:**
- `SCREENING` - Triagem
- `COMMERCIAL_CLOSURE` - Em fechamento comercial
- `ADMINISTRATIVE_CASE_INSTRUCTION` - Em instrução do caso administrativo
- `ADMINISTRATIVE_FILING` - Protocolo administrativo
- `IN_ADMINISTRATIVE_PROCESS` - Em processo administrativo
- `ADMINISTRATIVE_REJECTION` - Indeferimento administrativo
- `COMMERCIAL_RENEGOTIATION` - Renegociação comercial
- `JUDICIAL_CASE_INSTRUCTION` - Em instrução do caso judicial
- `JUDICIAL_FILING` - Protocolo judicial
- `IN_JUDICIAL_PROCESS` - Em processo judicial
- `JUDICIAL_REJECTION` - Indeferimento judicial
- `IN_JUDICIAL_EXECUTION` - Em execução judicial
- `IN_COLLECTION` - Em cobrança

## File Structure

```
.
├── lambda_handler.py          # Lambda orchestration (simplified)
├── logic.py                   # Core business logic
├── schemas.py                 # Data structures
├── queries/
│   └── abandonment_candidates.sql
├── Dockerfile.laas-auto-abandon-claims
└── README.md                  # This file
```

## Usage

The job runs automatically via cron schedule. For manual execution:

```python
from lexter_copilot.jobs.laas_auto_abandon_claims.lambda_handler import handler

# Manual execution
result = handler({}, {})
```

### Configuration Examples

#### Staging Configuration (Simplified)
```yaml
laas_auto_abandon_claims:
  name: "laas-auto-abandon-claims"
  enabled: true
  days_threshold: 15  # Default for all stages
  query_limit: 100   # Smaller limit for staging
  slack_channel_override: "lia-stg-test-slack"
  # Only specify stages that differ from defaults
  stage_configs:
    SCREENING:
      threshold: 5                 # Custom: 5 days for screening
      auto_abandon_enabled: true   # Custom: Auto abandon only for screening
      send_slack_alerts: false     # Custom: No alerts for screening
      alert_threshold_reached: false
    # All other stages use schema defaults: 15 days, alert-only mode
```

#### Production Configuration (Simplified)
```yaml
laas_auto_abandon_claims:
  name: "laas-auto-abandon-claims"
  enabled: true
  days_threshold: 15  # Default for all stages
  query_limit: 1000  # Full production limit
  # Only specify stages that differ from defaults
  stage_configs:
    SCREENING:
      threshold: 5                 # Custom: 5 days for screening
      auto_abandon_enabled: true   # Custom: Auto abandon only for screening
      send_slack_alerts: false     # Custom: No alerts for screening
      alert_threshold_reached: false
    # All other stages use schema defaults: 15 days, alert-only mode
```

## Response Format

```json
{
  "statusCode": 200,
  "body": {
    "message": "Auto abandon claims job completed successfully",
    "stats": {
      "total_candidates": 50,
      "validated_candidates": 15,
      "successful_abandonments": 12,
      "failed_abandonments": 3,
      "threshold_reached_count": 0
    },
    "performance": {
      "abandonment_processing_time": "8.2s",
      "total_execution_time": "12.5s"
    }
  }
}
```

## Dependencies

- **AWS Services**: Lambda, EventBridge, Athena, CloudWatch
- **External APIs**: LAAS Core API
- **Data Sources**: Data Lake (Silver Tables), LaunchDarkly
- **Python Libraries**: `awswrangler`, `pandas`, `boto3`

## Development

### Local Testing
```bash
# Run job locally
python -m lexter_copilot.jobs.laas_auto_abandon_claims.lambda_handler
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
- **Slack Notifications**: Real-time alerts for abandonment and threshold reached
- **Dashboard**: Real-time monitoring (future)

### Slack Notifications

The job automatically sends Slack notifications based on configuration:

#### Abandonment Notifications (Full Mode)
- **Trigger**: When claims are actually abandoned
- **Color**: Yellow
- **Content**: Total claims, partners affected, partner names, requester names with clickable links
- **Channel**: Configurable via `slack_channel_override` or default tech action channel

#### Threshold Reached Notifications (Alert-Only Mode)
- **Trigger**: When claims reach threshold but aren't abandoned
- **Color**: Yellow
- **Content**: Total claims, partners affected, mode indication, partner names, requester names with clickable links
- **Channel**: Configurable via `slack_channel_override` or default tech action channel

**Example Abandonment Notification:**
```
⚠️ Abandono Automático de Claims - Processamento Iniciado
Total de Claims: 12
Parceiros Afetados: 3
Ação Tomada: Claims marcados como ABANDONED automaticamente
Motivo: Abandono automático - sem resposta por 5 dias

Claims por Parceiro:
**Carreira Advogados**: 5 claims
  • <https://app.laas.com.br/app/casos/claim1|João Silva>
  • <https://app.laas.com.br/app/casos/claim2|Maria Santos>
  • <https://app.laas.com.br/app/casos/claim3|Pedro Oliveira>
  • <https://app.laas.com.br/app/casos/claim4|Ana Costa>
  • <https://app.laas.com.br/app/casos/claim5|Carlos Lima>

**Lara Advogados**: 4 claims
  • <https://app.laas.com.br/app/casos/claim6|Roberto Ferreira>
  • <https://app.laas.com.br/app/casos/claim7|Lucia Pereira>
  • <https://app.laas.com.br/app/casos/claim8|Fernando Alves>
  • <https://app.laas.com.br/app/casos/claim9|Patricia Souza>

**Parceiro 683ee8354f817201a4114705**: 3 claims
  • <https://app.laas.com.br/app/casos/claim10|Nome não disponível>
  • <https://app.laas.com.br/app/casos/claim11|Nome não disponível>
  • <https://app.laas.com.br/app/casos/claim12|Nome não disponível>
```

**Example Threshold Reached Notification:**
```
🔔 Claims Atingiram Threshold de Abandono - Modo Alerta por Stage
Total de Claims: 8
Parceiros Afetados: 2
Modo de Operação: Somente Alerta - Auto Abandon Desabilitado por Stage
Stages Afetados: 3

Claims por Stage:
IN_JUDICIAL_PROCESS: 3 claims (20 dias)
IN_JUDICIAL_EXECUTION: 2 claims (25 dias)
IN_ADMINISTRATIVE_PROCESS: 3 claims (15 dias)

Claims por Parceiro:
**Carreira Advogados**: 5 claims
  • <https://app.laas.com.br/app/casos/claim1|João Silva>
  • <https://app.laas.com.br/app/casos/claim2|Maria Santos>
  • <https://app.laas.com.br/app/casos/claim3|Pedro Oliveira>
  • <https://app.laas.com.br/app/casos/claim4|Ana Costa>
  • <https://app.laas.com.br/app/casos/claim5|Carlos Lima>

**Lara Advogados**: 3 claims
  • <https://app.laas.com.br/app/casos/claim6|Roberto Ferreira>
  • <https://app.laas.com.br/app/casos/claim7|Lucia Pereira>
  • <https://app.laas.com.br/app/casos/claim8|Fernando Alves>
```

## Business Logic

### Processing Modes

#### Stage-Specific Processing
1. **Data Lake Query**: Identify claims with agent messages older than stage-specific thresholds
2. **API Validation**: Confirm claim status and last message details
3. **Stage Grouping**: Group claims by their stage configuration
4. **Differential Processing**: Process each group based on stage settings:

**SCREENING Stage** (Auto Abandon):
- Mark claim as ABANDONED after 5 days without response
- Store previous stage in abandonment metadata
- No notifications sent (to avoid noise from high volume)
- Automatic process due to high volume and lower complexity

**All Other Stages** (Alert-Only):
- Send threshold reached notifications after 15 days
- Claims remain in current state for manual review
- Team decides whether to manually abandon or continue
- Detailed stage-specific alert information for informed decision

### Automatic Reactivation
Claims are automatically reactivated when applicants send new messages through the existing agent trigger system. The agent system:
1. Detects new messages from applicants on abandoned claims
2. Automatically restores the claim to its previous stage
3. Continues normal conversation flow

### Error Handling
- Individual claim failures are isolated and logged
- Job continues processing remaining claims
- Feature flag controls allow quick disabling
- Comprehensive error logging for debugging
- Slack notifications include error summaries

## Performance

- **Data Lake Query**: ~3-5 seconds for 1000+ claims (Silver tables)
- **Individual API Calls**: ~200ms average per claim
- **Abandonment Process**: ~500ms per claim including API calls
- **Total Execution**: ~30-60 seconds for typical volumes
- **Memory Usage**: <512MB typical, 1024MB allocated

## Safety Features

### Data Integrity
- Claims created less than 1 day ago are excluded
- Double validation via API before abandonment
- Test phone numbers automatically excluded
- Previous stage always preserved for restoration by agent system

### Performance Safeguards
- Configurable query limits prevent runaway processing
- Individual error isolation prevents cascade failures
- Feature flag allows instant disabling
- Environment-specific configurations

### Business Rules
- Only agent-initiated conversations are considered
- Minimum aging period prevents premature abandonment
- Alert-only mode for safe testing and monitoring
- Automatic reactivation handled by existing agent system
- Detailed logging enables audit and debugging

## Roadmap

### Phase 1: Core Functionality ✅
- [x] Basic abandonment detection and processing
- [x] API validation and claim abandonment
- [x] Feature flag and configuration
- [x] Slack notifications
- [x] Integration with existing agent reactivation system

### Phase 2: Enhanced Control ✅
- [x] Alert-only mode for safe testing
- [x] Stage-specific abandonment thresholds
- [x] Configurable Slack channels
- [x] Environment-specific configurations
- [x] Flexible behavior control flags

### Phase 3: Advanced Features (Future)
- [ ] Partner-specific thresholds
- [ ] Alert frequency limits to prevent spam
- [ ] Performance dashboard with business metrics
- [ ] Machine learning for abandonment prediction
- [ ] Custom notification templates per partner
- [ ] CRM integration for follow-up workflows
- [ ] A/B testing for abandonment thresholds
