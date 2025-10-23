# Support Docs Service

## Overview

The Support Docs service manages document support functionality for the Lexter Copilot system. This service provides a centralized way to load, manage, and select support documents that are sent to clients during conversations.

## What are Support Docs?

Support docs are supplementary documents (PDFs, images, videos) that agents can send to clients to provide additional information, guidance, or clarification. Examples include:

- How-to guides (e.g., "How to photograph documents")
- Process explanations (e.g., "How to sign documents in Autentique")
- Welcome videos and contract information
- FAQ documents and visual aids

## Service Components

### Core Modules

- **`schemas.py`** - Pydantic models for SupportDoc and related data structures
- **`crud.py`** - CRUD operations for loading and retrieving support docs
- **`logic.py`** - Business logic for document selection and formatting
- **`enums.py`** - Enums for support docs configuration (if needed)
- **`assets/`** - YAML files containing support doc definitions

### Key Features

1. **Stage-aware document management** - Different document IDs for staging/production
2. **Intelligent document selection** - LLM-based selection of relevant documents
3. **Wait time support** - Configurable delays between document sends
4. **Usage alerting** - Optional alerts when documents are used
5. **Multi-document support** - Single support doc can reference multiple document IDs

## Dependencies

### External Dependencies
- `pydantic` - For data models and validation
- `yaml` - For loading YAML configuration files
- `pathlib` - For file path manipulation

### Internal Dependencies
- `lexter_copilot.core.config` - For stage configuration (`cfg.STAGE`)
- `lexter_copilot.core.settings` - For assets directory path

### Avoiding Circular Imports

**IMPORTANT**: This service is designed to be a low-level utility service. Follow these guidelines:

1. **Services Layer** - This service should NOT import from other services
2. **Agents Layer** - Agents import FROM this service, never the reverse
3. **Core Only** - Only import from `core.config` and `core.settings`
4. **No Business Logic Imports** - Avoid importing from agent-specific modules

### Safe Import Pattern
```python
# ✅ GOOD - Safe imports
from lexter_copilot.core.config import cfg
from lexter_copilot.core.settings import ASSETS_DIR
from lexter_copilot.services.support_docs import SupportDoc, get_one

# ❌ BAD - Circular import risk
from lexter_copilot.agents.communication.laas_whatsapp_internal.base import LaasWhatsappInternalBaseAgent
```

## Usage Examples

### Basic Usage
```python
from lexter_copilot.services.support_docs import load_support_docs, get_one

# Load docs from YAML file
docs = load_support_docs(fpath=Path("shared_support_docs.yml"))

# Get specific document
doc = get_one("how_to_photograph_documents")
print(f"Document: {doc.name} - {doc.description}")
```

### Agent Integration
```python
from lexter_copilot.services.support_docs import get_many, format_support_docs_message

# Get documents for agent codes
docs = get_many(agent.support_docs_codes)

# Format for LLM context
message = format_support_docs_message(docs)
```

## Data Structure

### YAML File Format
```yaml
how_to_photograph_documents:
  name: Como Fotografar Documentos
  description: Guia para fotografar documentos corretamente
  stage_document_ids_map:
    staging:
      - 5106bc695aeb482c9e96fcb0e95e9b75
    production:
      - 751a72e12e23418bb3b6fa1c11295e91
  wait_time_seconds: 5  # Optional
  alert_on_usage: true  # Optional, defaults to true
```

### SupportDoc Model
```python
class SupportDoc(BaseModel):
    code: str                                    # Unique identifier
    name: str                                    # Display name
    description: str                             # Description
    stage_document_ids_map: Dict[str, List[str]] # Stage -> document IDs mapping
    wait_time_seconds: Optional[int] = None      # Delay before next doc
    alert_on_usage: bool = True                  # Whether to alert on usage
```

## Migration Notes

This service replaces the previous implementation at:
- `lexter_copilot/agents/communication/laas_whatsapp_internal/support_docs.py`

The migration maintains full API compatibility while providing better separation of concerns and avoiding circular import issues.
