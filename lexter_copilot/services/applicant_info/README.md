# Applicant Info Service

## Overview

The Applicant Info Service is responsible for updating applicant information in LAAS claims. It identifies claims where the requester's CPF is missing and uses an AI agent to collect and update this information.

## Architecture

The service consists of three main components:

### 1. Data Lake Query (`select_and_run.py`)
- **Purpose**: Identifies claims that need applicant info updates
- **Process**:
  1. Queries the data lake for claims in specific stages with missing CPF
  2. Validates candidates via LAAS API
  3. Processes eligible claims through the AI agent

### 2. AI Agent (`agents.py`)
- **Purpose**: Specialized agent for collecting applicant information
- **Capabilities**:
  - Analyzes conversation history
  - Identifies missing personal information
  - Uses tools to update applicant data in LAAS

### 3. Tools (`tools.py`)
- **Purpose**: Interface with LAAS API for data updates
- **Main Tool**: `update_applicant_info` - Updates requester information

## Usage

### Batch Processing
Use the `select_and_run.py` module to process multiple claims:

```python
from lexter_copilot.services.applicant_info.select_and_run import process_applicant_info_candidates

# Process claims with default settings
stats = process_applicant_info_candidates(query_limit=100)
print(f"Processing completed: {stats}")
```

### Individual Claim Processing
Use the `logic.py` module for single claim processing:

```python
from lexter_copilot.services.applicant_info.logic import execute_applicant_info_update

# Process a specific claim
result = execute_applicant_info_update(
    claim_id="claim_id_here",
    partner_id="partner_id_here"  # optional
)
```

## Query Logic

The service identifies claims for processing using the following criteria:

1. **Stage Requirements**: Claims must be in one of these stages:
   - `IN_JUDICIAL_PROCESS`
   - `ADMINISTRATIVE_CASE_INSTRUCTION`
   - `IN_ADMINISTRATIVE_PROCESS`
   - `ADMINISTRATIVE_FILING`

2. **Missing CPF**: The requester's CPF field must be null in the data lake

3. **Additional Validation**: Claims are validated via API to ensure:
   - Claim is still active
   - AI is enabled
   - Requester exists but CPF is still missing

## Data Flow

1. **Data Lake Query** → Identifies potential candidates
2. **API Validation** → Confirms eligibility
3. **Agent Processing** → AI agent analyzes and updates
4. **Result Tracking** → Statistics and logging

## Configuration

The service uses configuration from `config.py`:
- `cfg.data_lake.CLAIMS_TABLE` - Data lake table for claims
- Various partner and API configurations

## Monitoring

The service provides detailed logging and statistics:
- Total candidates found
- Successfully validated claims
- Successful/failed updates
- Processing time and errors

## Error Handling

- Graceful handling of API failures
- Individual claim processing errors don't stop batch processing
- Comprehensive logging for debugging
- Statistical tracking of success/failure rates
