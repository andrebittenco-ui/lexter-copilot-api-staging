"""app_logger.py"""

from aws_lambda_powertools import Logger, Metrics, Tracer

from lexter_copilot.core.config import cfg

metrics: Metrics = Metrics()
metrics.set_default_dimensions(environment=cfg.STAGE)
tracer: Tracer = Tracer(disabled=True)
logger: Logger = Logger(service=cfg.SERVICE_NAME, utc=True)

# Override default logger if LOG_FORMAT is different than "lambda"
if cfg.LOG_FORMAT != "lambda":
    from rich.console import Console
    from rich.logging import RichHandler

    console = Console(force_terminal=True, width=cfg.RICH_LOG_WIDTH)
    if cfg.LOG_FORMAT == "notebook":
        console.is_jupyter = False
        show_path = False
    else:
        show_path = True
    handler = RichHandler(markup=True, rich_tracebacks=True, console=console, show_path=show_path)
    logger.handlers.clear()
    logger.addHandler(handler)
