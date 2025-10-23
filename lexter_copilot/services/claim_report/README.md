# Claim Report Service

Gera relatórios interativos de claims com dados organizados em tabs.

## 🏗️ Arquitetura

```
ClaimReportGenerator
├── Loads: claim data, config, messages, notes
├── Generates: HTML (interactive) | JSON | CSV
└── Saves: data/reports/YYYY-MM/claim_report_ID_timestamp.ext
```

## 📊 Interface Visual

```
┌─ Claim Report ────────────────────────────────────┐
│ 🔧 Config  📋 Data  💬 Messages  📝 Notes       │
├───────────────────────────────────────────────────│
│ ┌─ Tab Content ─────────────────────────────────┐ │
│ │ • Claim configuration & audio settings      │ │
│ │ • Basic claim data & requester info         │ │
│ │ • Conversation messages with tool details   │ │
│ │ • Case notes from team                      │ │
│ └─────────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────┘
```

## 🚀 Usage

### Basic Report
```python
from lexter_copilot.services.claim_report.service import ClaimReportGenerator, save_report_to_file

# Generate & save report
generator = ClaimReportGenerator("claim_id_here")
result = generator.generate_report()
save_report_to_file(result)  # Auto-opens in browser
```

### Custom Config
```python
from lexter_copilot.services.claim_report.schemas import ReportConfig
from lexter_copilot.services.claim_report.enums import ReportFormat, ReportDataType

config = ReportConfig(
    claim_id="claim_id_here",
    format=ReportFormat.JSON,
    include_data_types=[ReportDataType.CLAIM_CONFIG, ReportDataType.CLAIM_MESSAGES]
)
generator = ClaimReportGenerator("claim_id_here", config)
result = generator.generate_report()
```

### Via Python Module
```bash
# Run directly
python -m lexter_copilot.services.claim_report.service
```

## 📁 Output Structure

```
lexter_copilot/data/reports/
├── 2025-07/
│   ├── claim_report_68815eecccad8334e9757a70_20250730_175020.html
│   └── claim_report_another_id_20250730_180530.json
└── 2025-08/
    └── ...
```

## 🎛️ Configuration

```python
ReportConfig(
    claim_id: str,                    # Required
    format: ReportFormat,             # HTML, JSON, CSV
    include_data_types: List[...],    # CLAIM_CONFIG, CLAIM_DATA, CLAIM_MESSAGES, CLAIM_NOTES
    max_messages_per_tab: int = 100   # Limit for performance
)
```

## 📈 Data Types

- **CLAIM_CONFIG**: Claim configuration, audio settings, benefit classifications
- **CLAIM_DATA**: Basic claim info, requester details, timestamps
- **CLAIM_MESSAGES**: Conversation history with tool execution details
- **CLAIM_NOTES**: Team notes and status updates

## 🔧 Integration

Works with existing services:
- `laas_client` - Fetches claim data
- `memory pieces` - Loads conversation history
- `partner_configs` - Gets partner settings
