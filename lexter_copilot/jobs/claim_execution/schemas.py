import json
from enum import Enum
from typing import Dict, List, Optional

from pydantic import BaseModel


class SingleStatus(Enum):
    PROCESSED = "processed"
    SKIPPED = "skipped"
    FAILED = "error"


class JobStatus(Enum):
    SUCCESS = "success"
    ERROR = "error"


class SingleExecutionResult(BaseModel):
    claim_id: str
    status: SingleStatus
    error_msg: Optional[str] = None


class JobResponseBase(BaseModel):
    message: str
    results: List[SingleExecutionResult] = []

    def total_for_status(self, status: SingleStatus) -> int:
        return len([result for result in self.results if result.status == status])

    def model_dump(self, **kwargs) -> Dict:
        total_processed = self.total_for_status(SingleStatus.PROCESSED)
        total_skipped = self.total_for_status(SingleStatus.SKIPPED)
        total_failed = self.total_for_status(SingleStatus.FAILED)
        dump_str = super().model_dump_json(**kwargs)
        dump = json.loads(dump_str)
        dump["total_processed"] = total_processed
        dump["total_skipped"] = total_skipped
        dump["total_failed"] = total_failed
        return dump


class SuccessJobResponse(JobResponseBase):
    status: JobStatus = JobStatus.SUCCESS


class FailedJobResponse(JobResponseBase):
    status: JobStatus = JobStatus.ERROR
    error_msg: str
