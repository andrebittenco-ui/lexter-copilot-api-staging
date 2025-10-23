from enum import Enum


class ClaimExecutionStatus(str, Enum):
    """Status enum for claim execution"""

    ACCEPTED = "ACCEPTED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
