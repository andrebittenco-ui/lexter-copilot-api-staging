# LAAS Agent Task Execution Job

## Overview

The **LAAS Agent Task Execution Job** is an automated system that proactively identifies claims with overdue tasks and triggers AI agent responses to maintain communication with users. This job ensures timely follow-up on pending legal proceedings without overwhelming users with messages.

## 🏗️ Architecture

```mermaid
graph TD
    A[Scheduled Execution] --> B[Data Lake Query]
    B --> C[Find Claims with Overdue Tasks]
    C --> D[Validate Candidates]
    D --> E{Message Analysis}
    E -->|Pass| F[Start Agent Execution]
    E -->|Fail| G[Filter Out]
    F --> H[WhatsApp Agent via Step Function]
    H --> I[Slack Notification]

    D --> D1[Partner Grouping]
    D --> D2[Claim Eligibility Check]
    D --> D3[Real-time Task Validation]

    E --> E1[Message Threshold Check]
    E --> E2[Severity Score Analysis]
    E --> E3[Reinforcement Detection]
```

## 📁 Structure

```
laas_agent_task_execution/
├── README.md                           # This file
├── __init__.py                         # Package init
├── lambda_handler.py                   # AWS Lambda entry point
├── logic.py                           # Core business logic
├── schemas.py                         # Pydantic data models
├── Dockerfile.laas-agent-task-execution # Container definition
└── queries/
    └── task_execution_candidates.sql   # Data lake query
```

## ⚙️ Configuration

### Runtime Config Structure

| Parameter | Type | Description |
|-----------|------|-------------|
| `query_limit` | int | Maximum claims to process per execution |
| `slack_channel_override` | str | Custom Slack channel for notifications |
| `default_config` | StageConfig | Default settings for all stages |
| `stage_configs` | Dict | Stage-specific overrides |

### Stage Configuration

| Setting | Default | SCREENING | Description |
|---------|---------|-----------|-------------|
| `message_threshold_hours` | 12 | 12 | Hours since last message before triggering |
| `message_analysis_enabled` | true | true | Enable behavior analysis |
| `group_threshold_minutes` | 5 | 5 | Time threshold for grouping messages |
| `max_severity_score` | 60.0 | 35.0 | Maximum severity before filtering |

### Environment Differences

| Setting | Staging | Production |
|---------|---------|------------|
| **Schedule** | Every hour 12h-22h UTC | Every hour 12h-22h UTC |
| **Query Limit** | 500 | 1000 |
| **Slack Channel** | `lia-stg-test-slack` | Default tech channel |
| **Memory** | 1024 MiB | 1024 MiB |
| **Timeout** | 900s | 900s |

## 🔄 Process Flow

### 1. **Data Lake Query**
- Finds claims with overdue tasks (due_date ≤ now)
- Filters active claims with AI enabled
- Excludes test phone numbers
- Applies minimum message threshold in SQL

### 2. **Candidate Validation**
```python
# Grouped by partner for efficient API calls
for partner_id, candidates in grouped_candidates:
    validated_claims = []
    for candidate in candidates:
        # ✅ Basic eligibility check
        # ✅ Real-time task validation
        # ✅ Message analysis
        if all_checks_pass:
            validated_claims.append(claim)
```

### 3. **Message Analysis**
- **Threshold Check**: Ensures minimum time since last message
- **Severity Analysis**: Prevents spam with scoring algorithm
- **Reinforcement Detection**: Identifies if office sent last messages

### 4. **Agent Execution**
- Creates `LaasWhatsappInternalAgentInput` with overdue task context
- Starts Step Function execution via `CHAT_WORKER_STT_MCH_ARN`
- Tracks success/failure rates

### 5. **Slack Notifications**
```
🤖 Execução Automática de Agente - Tarefas Vencidas
📊 X execuções (Y sucessos, Z falhas) • N parceiros afetados

Claims Processados:
Partner Name: X claims
  • Requester Name (link to claim)
  • ...
```

## 🎯 Key Features

### Smart Filtering
- **Message Threshold**: Avoids interrupting active conversations
- **Severity Scoring**: Prevents overwhelming users with consecutive messages
- **Real-time Validation**: Ensures tasks are still overdue before executing

### Stage-Specific Behavior
- **SCREENING**: Lower severity threshold (35.0) for high-volume initial stage
- **Other Stages**: Higher threshold (60.0) for established cases

### Monitoring & Alerts
- Detailed Slack notifications with execution statistics
- Partner-wise breakdown with claim links
- Success/failure tracking with error logging

## 🛠️ Development

### Local Testing
```bash
# Run logic directly
python -m lexter_copilot.jobs.laas_agent_task_execution.logic

# Run lambda handler
python -m lexter_copilot.jobs.laas_agent_task_execution.lambda_handler
```

### Feature Flag
Controlled by `FUP_AGENT_TASK_EXECUTION` LaunchDarkly flag.

### Dependencies
- `awswrangler` and `pandas` for data lake queries
- `LaasMessagesMemoryPiece` for message analysis
- `TasksMemoryPiece` for real-time task validation
- Step Functions client for agent execution

## 📊 Monitoring

Track these metrics for job health:
- **Total Candidates**: Claims found with overdue tasks
- **Validation Rate**: % passing message analysis
- **Execution Success Rate**: % of successful agent starts
- **Behavior Filtered**: Claims filtered by severity analysis

## 🚀 Deployment

The job runs as:
- **AWS Lambda** with Step Functions trigger
- **Schedule**: Monday-Saturday, 9h-19h Brasília time (12h-22h UTC)
- **Container**: Built from `Dockerfile.laas-agent-task-execution`
- **Memory**: 1024 MiB, 15min timeout
