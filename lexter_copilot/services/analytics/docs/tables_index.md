# Database Tables Documentation

**Generated**: 2025-07-15 21:19:00 UTC
**Total Tables**: 27
**Schemas Covered**: 6 schemas across production and staging environments

## Table Index

| Table Name | Schema | Type | Description | Documentation |
|------------|--------|------|-------------|---------------|
| `abandonados` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/abandonados.md) |
| `applicant_lead_stage` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/applicant_lead_stage.md) |
| `campaign_type` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/campaign_type.md) |
| `companies` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/companies.md) |
| `goals` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/goals.md) |
| `history_cases_20250206` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/history_cases_20250206.md) |
| `laas_abandonments` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/laas_abandonments.md) |
| `laas_claim_stage` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/laas_claim_stage.md) |
| `laas_messages` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/laas_messages.md) |
| `laas_social_security_classification` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/laas_social_security_classification.md) |
| `laas_stage_events` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/laas_stage_events.md) |
| `lead_stage_events` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/lead_stage_events.md) |
| `lexter_copilot_assistant_abandonment` | silver_lexter_copilot_assistant_production | BASE TABLE | No description available | [📖 View Details](tables/lexter_copilot_assistant_abandonment.md) |
| `lexter_copilot_assistant_claim` | silver_lexter_copilot_assistant_production | BASE TABLE | No description available | [📖 View Details](tables/lexter_copilot_assistant_claim.md) |
| `lexter_copilot_assistant_claim_config` | silver_lexter_copilot_assistant_production | BASE TABLE | No description available | [📖 View Details](tables/lexter_copilot_assistant_claim_config.md) |
| `lexter_copilot_assistant_message` | silver_lexter_copilot_assistant_production | BASE TABLE | No description available | [📖 View Details](tables/lexter_copilot_assistant_message.md) |
| `lexter_copilot_assistant_social_security_classification` | silver_lexter_copilot_assistant_production | BASE TABLE | No description available | [📖 View Details](tables/lexter_copilot_assistant_social_security_classification.md) |
| `lexter_copilot_assistant_thread` | silver_lexter_copilot_assistant_production | BASE TABLE | No description available | [📖 View Details](tables/lexter_copilot_assistant_thread.md) |
| `llm_costs` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/llm_costs.md) |
| `messages` | gold_data_eng_production | BASE TABLE | No description available | [📖 View Details](tables/messages.md) |
| `mongo_legal_core_production_events_override` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/mongo_legal_core_production_events_override.md) |
| `mql_source` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/mql_source.md) |
| `mrr_changes` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/mrr_changes.md) |
| `partner` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/partner.md) |
| `suppliers_costs` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/suppliers_costs.md) |
| `test_applicant_phone_numbers` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/test_applicant_phone_numbers.md) |
| `test_users` | ftran_google_sheets | BASE TABLE | No description available | [📖 View Details](tables/test_users.md) |

## Schema Summary

### 📊 gold_data_eng_production (9 tables)
Main analytics database containing processed claim data, events, and aggregated metrics.

- **Claims Data**: `laas_claim_stage`, `laas_abandonments`, `laas_social_security_classification`
- **Events**: `laas_stage_events`, `lead_stage_events`
- **Messages**: `laas_messages`, `messages`
- **Analytics**: `abandonados`, `applicant_lead_stage`

### 🔧 silver_lexter_copilot_assistant_production (6 tables)
Copilot assistant service data including claims, configurations, and processing results.

- **Claims**: `lexter_copilot_assistant_claim`, `lexter_copilot_assistant_claim_config`
- **Messages**: `lexter_copilot_assistant_message`, `lexter_copilot_assistant_thread`
- **Classifications**: `lexter_copilot_assistant_abandonment`, `lexter_copilot_assistant_social_security_classification`

### 📋 ftran_google_sheets (12 tables)
Configuration and reference data synced from Google Sheets via Fivetran.

- **Core Config**: `partner`, `companies`, `goals`
- **Testing**: `test_applicant_phone_numbers`, `test_users`
- **Analytics**: `campaign_type`, `mql_source`, `mrr_changes`
- **Costs**: `llm_costs`, `suppliers_costs`
- **Historical**: `history_cases_20250206`
- **Events**: `mongo_legal_core_production_events_override`

## Key Data Relationships

### Claims Processing Flow
```
partner (configuration)
    ↓
laas_claim_stage (main claims data)
    ↓
laas_stage_events (claim progression)
    ↓
laas_messages (communications)
    ↓
laas_abandonments (failed claims)
```

### Assistant Integration
```
lexter_copilot_assistant_claim (assistant claims)
    ↓
lexter_copilot_assistant_message (conversations)
    ↓
lexter_copilot_assistant_abandonment (classifications)
```

## Usage Guidelines

### For Analytics Queries
- Start with `gold_data_eng_production` tables for main analytics
- Use `partner` table for partner-specific filtering
- Join `laas_claim_stage` with `laas_messages` for complete claim pictures

### For Assistant Development
- Use `silver_lexter_copilot_assistant_production` tables
- Reference `lexter_copilot_assistant_claim_config` for settings
- Track conversations via `lexter_copilot_assistant_thread` and `lexter_copilot_assistant_message`

### For Testing
- Exclude test data using `test_applicant_phone_numbers`
- Use `test_users` for development environments

## Documentation Features

Each table documentation includes:
- **Schema Details**: Complete column information with types and constraints
- **Sample Data**: Example records from the table (when available)
- **Statistics**: Row counts and data freshness information
- **Query Examples**: Common SQL patterns for the table
- **Generation Metadata**: Documentation creation timestamp and source

## Maintenance

This documentation is generated automatically by the table documentation script:
```bash
python lexter_copilot/services/analytics/scripts/generate_table_docs.py
```

The script queries the following schemas:
- `gold_data_eng_production`
- `silver_mongo_legal_core_production`
- `silver_mongo_legal_core_staging`
- `ftran_google_sheets`
- `silver_lexter_copilot_assistant_production`
- `silver_lexter_copilot_assistant_staging`

To regenerate documentation with updated schemas and data, simply re-run the script.

---

*This documentation index was generated to organize table documentation created on 2025-07-15 21:19:00 UTC*
*Last updated: 2025-07-15 21:19:00 UTC*
