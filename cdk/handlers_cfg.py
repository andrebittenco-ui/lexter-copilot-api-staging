from typing import List, Optional

from pydantic import BaseModel

from lexter_copilot.core.config import cfg


class HandlerCfg(BaseModel):
    name: str
    output: str
    memory_size: int = 1024  # in MiB
    eph_storage: Optional[int] = None  # in GiB
    timeout: int = 9 * 60  # in seconds
    step_function_timeout: int = 60  # in seconds
    cronjob_expressions: List[str] = []  # list of cron expressions for scheduled execution


CHAT_API_HANDLER_CFG = HandlerCfg(
    name=cfg.handlers.CHAT_API,
    output="ChatApiLambda",
    memory_size=1024,
    timeout=60,
)
CHECK_FILES_HANDLER_CFG = HandlerCfg(
    name=cfg.handlers.CHECK_FILES,
    output="CheckFilesLambda",
    memory_size=1024,
    step_function_timeout=30,
)
CHAT_WORKER_HANDLER_CFG = HandlerCfg(
    name=cfg.handlers.CHAT_WORKER,
    output="ChatWorkerLambda",
    memory_size=cfg.handlers.CHAT_WORKER_MEMORY,
    timeout=14 * 60,
    step_function_timeout=15 * 60,
)
ERROR_CALLBACK_HANDLER_CFG = HandlerCfg(
    name=cfg.handlers.ERROR_CALLBACK,
    output="ErrorCallbackLambda",
    memory_size=1024,
    step_function_timeout=30,
)
