import time
from typing import Callable

from fastapi import Request, Response
from fastapi.routing import APIRoute

from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg
from lexter_copilot.schemas.base import HeaderArgs


class LoggerRouteHandler(APIRoute):
    def get_route_handler(self) -> Callable:
        original_route_handler = super().get_route_handler()

        async def custom_route_handler(request: Request) -> Response:
            logger.debug("Received request")
            start = time.time()
            if logger.registered_formatter:
                ctx = {
                    "path": request.url.path,
                    "route": self.path,
                    "method": request.method,
                    "query": request.url.query,
                }
                if cfg.DEBUG_MODE:
                    ctx["headers"] = str(dict(request.headers))
                    logger.debug(f"Request headers: {ctx['headers']}")
                logger.append_keys(fastapi=ctx)

            response = await original_route_handler(request)
            logger.info("Finished request", extra={"duration": time.time() - start})
            return response

        return custom_route_handler


async def extract_headers(request: Request):
    return HeaderArgs(**request.headers)
