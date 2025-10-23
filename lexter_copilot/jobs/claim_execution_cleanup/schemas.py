from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class CleanupStatus(str, Enum):
    """Status do resultado do cleanup"""

    NO_ACTION_NEEDED = "no_action_needed"
    ALERTED = "alerted"
    CLEANED = "cleaned"


class CleanupResult(BaseModel):
    """Resultado do processamento do cleanup"""

    total_processing: int = Field(description="Total de execuções em PROCESSING encontradas")
    total_stuck: int = Field(description="Total de execuções presas detectadas")
    total_marked_failed: int = Field(description="Total de execuções marcadas como FAILED")
    status: CleanupStatus = Field(description="Status do resultado do cleanup")


class JobStatus(str, Enum):
    """Status geral do job"""

    SUCCESS = "success"
    ERROR = "error"


class CleanupJobResponse(BaseModel):
    """Resposta base do job de cleanup"""

    message: str
    result: Optional[CleanupResult] = None


class SuccessJobResponse(CleanupJobResponse):
    """Resposta de sucesso do job"""

    status: JobStatus = JobStatus.SUCCESS


class FailedJobResponse(CleanupJobResponse):
    """Resposta de falha do job"""

    status: JobStatus = JobStatus.ERROR
    error_msg: str
