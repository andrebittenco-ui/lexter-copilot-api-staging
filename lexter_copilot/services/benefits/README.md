# Benefits Service

## Scope
- Benefits represent different types of legal cases/claims (BPC, Aposentadoria, etc.)
- BenefitStages define the workflow stages and knowledge for each benefit type
- Benefits are globally accessible across all partners
- BenefitStages are linked to specific benefits and define the flow progression

## ID Strategy
- All internal entity IDs use standard UUIDs
- Benefits use descriptive IDs for easier reference (e.g., "bpc", "aposentadoria")
- BenefitStages use UUIDs but are linked to benefits via benefit_id

## Schema

| Entity | PK | SK | GSI1 PK | GSI1 SK |
|--------|----|----|---------|---------|
| Benefit | "BENEFIT" | "#{benefit_id}" | "BENEFIT" | "#{timestamp}#{benefit_id}" |
| BenefitStage | "BENEFIT_STAGE" | "#{benefit_stage_id}" | "BENEFIT#{benefit_id}" | "#{stage}#{benefit_stage_id}" |

## Entities

### Benefit
Base configuration for a benefit type:
- `id`: Unique benefit identifier (descriptive string like "bpc", "aposentadoria")
- `name`: Human-readable benefit name
- `description`: Detailed description of the benefit
- `category`: Benefit category (BenefitCategory enum)
- `first_benefit_stage_id`: ID of the first stage in this benefit's workflow
- `created_at`: Creation timestamp
- `updated_at`: Last modification timestamp

### BenefitStage
Stage-specific configuration for a benefit workflow:
- `id`: Unique stage identifier (UUID)
- `benefit_id`: Parent benefit ID (links to Benefit.id)
- `stage`: Stage name (e.g., "SCREENING", "QUALIFICATION", "PROCESSING")
- `next_benefit_stage_id`: ID of the next stage in the workflow (optional)
- `guideline`: Main guidelines and tasks for this stage
- `initial_required_tasks`: List of initial tasks required for this stage
- `created_at`: Creation timestamp
- `updated_at`: Last modification timestamp

### BenefitStageInitialRequiredTask
Task configuration for benefit stage initialization:
- `title`: Task title
- `description`: Task description
- `priority`: Task priority ("LOW", "MEDIUM", "HIGH", "URGENT")
- `due_date_config`: Optional due date configuration

### DueDateConfig
Due date configuration for tasks:
- `business_days_from_now`: Business days from now for due date (default: 5)
- `time_of_day`: Time of day as tuple (hour, minute) (default: (10, 0))
- `time_zone`: Time zone for due date (default: "America/Sao_Paulo")

## Access Patterns

### Benefit Access
- Get all benefits:
  ```
  PK="BENEFIT"
  ```
- Get specific benefit:
  ```
  PK="BENEFIT" AND SK="#{benefit_id}"
  ```
- Get benefits chronologically:
  ```
  GSI1_PK="BENEFIT" ORDER BY GSI1_SK
  ```

### BenefitStage Access
- Get all benefit stages:
  ```
  PK="BENEFIT_STAGE"
  ```
- Get specific benefit stage:
  ```
  PK="BENEFIT_STAGE" AND SK="#{benefit_stage_id}"
  ```
- Get all stages for a benefit:
  ```
  GSI1_PK="BENEFIT#{benefit_id}"
  ```
- Get stages for a benefit by stage order:
  ```
  GSI1_PK="BENEFIT#{benefit_id}" ORDER BY GSI1_SK
  ```

## Business Rules
- Each benefit must have at least one stage (the first_benefit_stage_id)
- BenefitStages form a linked list via next_benefit_stage_id
- A benefit's workflow can be linear or branching (multiple stages can point to the same next stage)
- Stage names should follow a consistent naming convention (SCREENING, QUALIFICATION, etc.)
- Benefits are global and shared across all partners
- Initial required tasks are automatically created when a claim enters a benefit stage
- Due date configurations are optional for tasks

## Pagination Strategy
- Benefit listing: maximum 100 per page
- BenefitStage listing: maximum 100 per page
- Default order: most recent first for global listings, workflow order for benefit-specific stages
- Support for cursor-based pagination via timestamp

## Future Considerations
- Partner-specific benefit customizations can be added via additional entities
- Stage templates can be created for common workflow patterns
- Benefit versioning for tracking changes over time
- Document requirements will be added after Claim Submission and Required Documents services are implemented
