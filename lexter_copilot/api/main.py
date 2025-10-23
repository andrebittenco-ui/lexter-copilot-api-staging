from fastapi import APIRouter

from lexter_copilot.core.router import LoggerRouteHandler

router = APIRouter(route_class=LoggerRouteHandler)


@router.get("/healthcheck", tags=["Main"])
async def healthcheck():
    return "ok"


@router.get("/fail", tags=["Main"])
def fail():
    some_dict = {}
    return some_dict["missing_key"]
