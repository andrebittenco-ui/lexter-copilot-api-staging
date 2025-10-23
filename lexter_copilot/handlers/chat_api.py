import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from mangum import Mangum
from starlette.middleware.exceptions import ExceptionMiddleware

from lexter_copilot.api.chat import router as chat_router
from lexter_copilot.api.internal_agents import router as internal_agents_router
from lexter_copilot.api.main import router as main_router
from lexter_copilot.api.qa import router as qa_router
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.services.claim_configs.api import router as claim_config_router
from lexter_copilot.services.claim_execution.api import router as claim_execution_router
from lexter_copilot.services.laas_assistant.api import router as laas_assistant_router

app = FastAPI(title=f"[{cfg.STAGE.upper()}] Lexter Copilot API", version="1.0.0")


@app.middleware("http")
async def add_correlation_id(request: Request, call_next):
    # Get correlation id from X-Correlation-Id header
    corr_id = request.headers.get("x-correlation-id")

    # If empty, use request id from aws context
    if not corr_id:
        if "aws.context" in request.scope:
            corr_id = request.scope["aws.context"].aws_request_id
        else:
            corr_id = str(uuid.uuid4())

    # Add correlation id to request.state
    setattr(request.state, "x-correlation-id", corr_id)

    # Add correlation id to logs
    if logger.registered_formatter:
        logger.set_correlation_id(corr_id)

    response = await call_next(request)

    # Return correlation header in response
    response.headers["X-Correlation-Id"] = corr_id
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(ExceptionMiddleware, handlers=app.exception_handlers)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, err):
    logger.exception("Unhandled exception")
    return JSONResponse(status_code=500, content={"detail": "Internal Server Error"})


# app.include_router(approvals_router)
app.include_router(chat_router)
app.include_router(internal_agents_router)
app.include_router(main_router)
app.include_router(qa_router)
app.include_router(claim_config_router)
app.include_router(claim_execution_router)
app.include_router(laas_assistant_router)
handler = Mangum(app)
