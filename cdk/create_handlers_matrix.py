import json

from lexter_copilot.core.config import cfg


def create_matrix():
    """Create matrix of handler names for CI/CD pipeline."""
    # Standard handlers
    standard_handlers = [
        "chat_api",
        "check_files",
        "chat_worker",
        "error_callback",
        "front",
    ]

    # Job handlers from config
    job_handlers = []
    if cfg.jobs:
        job_handlers = [job_name for job_name, _ in cfg.jobs.enabled_jobs.items()]

    # Combine all handlers and format them (replace underscores with hyphens)
    names = [name.replace("_", "-") for name in (standard_handlers + job_handlers)]

    return '::set-output name=matrix::{"names":%s}' % json.dumps(names)


print(create_matrix())
