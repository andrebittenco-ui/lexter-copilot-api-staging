from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from lexter_copilot.auth.middleware import AdminAuthMiddleware
from lexter_copilot.core.router import LoggerRouteHandler

router = APIRouter(route_class=LoggerRouteHandler)

# Apply middleware to all routes in this router
auth_middleware = AdminAuthMiddleware()


class AgentResponse(BaseModel):
    message: str
    agent_id: str


@router.get("/hello", response_model=AgentResponse, tags=["Internal Agents"])
async def hello_world(request: Request, _=Depends(auth_middleware)):
    # Access auth context
    auth_context = request.state.auth_context

    return AgentResponse(message="Hello World!", agent_id=auth_context.user_id)
