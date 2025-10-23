# Task Creation Process Improvements

## Overview
This document describes the enhancements made to the task creation process to improve organization, tracking, and usability.

## Implemented Improvements

### 1. Automatic "AI Created" Tag
- **Feature**: Every task created through the system now automatically receives an "AI Created" tag
- **Purpose**: Enables tracking and auditing of AI-generated tasks vs manually created ones
- **Implementation**: Added to `determine_task_tags()` function in `lexter_copilot/core/task_utils.py`
- **Color**: Indigo (#6366f1) for easy visual identification

### 2. Due Date Minute Rounding
- **Feature**: Due dates are automatically rounded to 0, 15, 30, or 45 minutes (preferring 0)
- **Purpose**: Better grouping and organization of tasks for scheduling purposes
- **Implementation**: `round_due_date_minutes()` function in `lexter_copilot/core/task_utils.py`
- **Logic**:
  - Minutes 0-7 → Round to 0
  - Minutes 8-22 → Round to 15
  - Minutes 23-37 → Round to 30
  - Minutes 38-52 → Round to 45
  - Minutes 53-59 → Round to next hour at 0

### 3. Intelligent Tag Assignment
- **Feature**: Automatic tag assignment based on task content analysis
- **Purpose**: Streamline workflow and ensure proper task categorization
- **Implementation**: Keyword-based analysis in `determine_task_tags()` function in `lexter_copilot/core/task_utils.py`

#### Available Tags:
| Tag | Description | Trigger Keywords | Color |
|-----|-------------|------------------|-------|
| **AI Created** | Always applied to AI-generated tasks | (automatic) | #6366f1 (Indigo) |
| **GERID** | Requires INSS system access | protocolo, gerid, inss, perícia, agendamento, biometria, exigência | #dc2626 (Red) |
| **Advogado** | Requires lawyer attention | advogado, jurídico, análise, judicialização, recurso, avaliar | #059669 (Green) |
| **Comunicação-Cliente** | Client communication tasks | avisar cliente, comunicar cliente, orientar cliente, informar cliente | #2563eb (Blue) |
| **Comunicação-Parceiro** | Partner communication tasks | avisar parceiro, comunicar parceiro, contatar escritório | #7c3aed (Purple) |
| **Agente** | Future automation tasks | automático, agente, bot, follow-up, lembrete | #f59e0b (Amber) |

### 4. Enhanced API Integration
- **Location**: Modified `create_task()` method in `lexter_copilot/external_services/laas_core/api_client.py`
- **Backward Compatibility**: Maintains existing API interface while adding enhancements
- **Logging**: Added detailed logging for applied enhancements

## File Structure

```
lexter_copilot/core/
└── task_utils.py                   # Core task utility functions

lexter_copilot/services/task_management/
├── docs/
│   └── task_tags.md                 # Complete BPC-LOAS workflow documentation
├── __init__.py                      # Re-exports core utilities
└── README_IMPROVEMENTS.md           # This file

tests/services/task_management/
└── test_task_utils.py              # Comprehensive test suite

lexter_copilot/external_services/laas_core/
└── api_client.py                   # Enhanced create_task method
```

## Usage Examples

### Basic Task Creation (unchanged interface)
```python
from lexter_copilot.external_services.clients import laas_client

task = laas_client.create_task(
    claim_id="12345",
    partner_id="67890",
    title="Protocolar processo no GERID",
    description="Realizar protocolo do processo BPC-LOAS",
    due_date=datetime(2025, 1, 15, 14, 23)  # Will be rounded to 14:15
)
# Result: Task with tags ["AI Created", "GERID"] and due_date 14:15
```

### Direct Utility Usage
```python
from lexter_copilot.core.task_utils import (
    round_due_date_minutes,
    determine_task_tags,
    enhance_task_creation_data
)

# Round due date
rounded_date = round_due_date_minutes(datetime(2025, 1, 15, 10, 37))
# Result: 10:30

# Determine tags
tags = determine_task_tags("Avisar cliente sobre perícia")
# Result: [{"name": "AI Created", "color": "#6366f1"},
#          {"name": "GERID", "color": "#dc2626"},
#          {"name": "Comunicação-Cliente", "color": "#2563eb"}]

# Full enhancement
enhanced = enhance_task_creation_data(
    title="Protocolar caso",
    due_date=datetime(2025, 1, 15, 14, 23),
    tags=["Custom Tag"]
)
# Result: Enhanced data with rounded due_date and automatic tags
```

## Testing

Comprehensive test suite created in `tests/services/task_management/test_task_utils.py` (tests the core utilities):

- ✅ Due date minute rounding logic
- ✅ Tag determination for all categories
- ✅ Edge cases and error handling
- ✅ Integration with enhancement function

## Future Enhancements

1. **ML-based Tag Assignment**: Replace keyword-based tagging with machine learning models
2. **Custom Tag Rules**: Allow partners to define custom tagging rules
3. **Priority Auto-assignment**: Automatic priority setting based on content analysis
4. **Due Date Intelligence**: Smart due date suggestions based on task type and context

## Migration Notes

- **Backward Compatible**: Existing code continues to work without changes
- **Automatic Enhancement**: All tasks created through `create_task()` automatically receive improvements
- **Custom Tags**: Existing custom tags are preserved and combined with AI-determined tags
- **Logging**: Enhanced logging provides visibility into applied improvements

## Configuration

No additional configuration required. The improvements are automatically applied to all task creation operations.

## Architectural Notes

The task utilities were moved from `lexter_copilot/services/task_management/` to `lexter_copilot/core/` to resolve an architectural dependency issue where external services were importing from higher-level service layers. See `REFACTOR_NOTES.md` for detailed information about this change.

**Proper import locations:**
- **Direct imports**: `from lexter_copilot.core.task_utils import ...`
- **Service re-exports**: `from lexter_copilot.services.task_management import ...` (backward compatible)
