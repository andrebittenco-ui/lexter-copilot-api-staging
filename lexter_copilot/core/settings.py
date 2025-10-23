import os
from pathlib import Path
from typing import Optional

import yaml


def prep_proj_dir(proj_dir_name: str = "lexter-copilot-api") -> Path:
    """
    Get project directory by looking at the current working directory and going up the tree until it finds the
    directory with the name proj_dir_name.
    If the current working directory is already the project directory, it will return the current working directory.
    Else, it will return the parent directory of the project directory.
    """

    if proj_dir_name in str(Path().absolute()):
        PROJ_DIR = Path().absolute()
        while PROJ_DIR.name != proj_dir_name:
            PROJ_DIR = Path(PROJ_DIR).parent
            if PROJ_DIR == Path("/"):
                raise Exception("Could not find project directory")
    else:
        PROJ_DIR = Path(__file__).parent.parent.parent
    return PROJ_DIR


TMP_DIR = Path("/tmp")
PROJ_DIR = prep_proj_dir()
SRC_DIR = PROJ_DIR / "lexter_copilot"
ASSETS_DIR = PROJ_DIR / "lexter_copilot/assets"
FRONT_DIR = PROJ_DIR / "lexter_copilot/front"
DATA_DIR = PROJ_DIR / "lexter_copilot/data"
REPORTS_DIR = DATA_DIR / "reports"
AGENTS_BASE_DIR = PROJ_DIR / "lexter_copilot/agents"
AGENTS_V2_BASE_DIR = PROJ_DIR / "lexter_copilot/agents_v2"
PIECES_DIR = PROJ_DIR / "lexter_copilot/agents/pieces"
CHAT_DIR = PROJ_DIR / "lexter_copilot/agents/chat"
ADVISORY_DIR = PROJ_DIR / "lexter_copilot/agents/advisory"
LITIGATION_DIR = PROJ_DIR / "lexter_copilot/agents/litigation"
CREATE_AGENT_SCRIPT_DIR = PROJ_DIR / "lexter_copilot/scripts/create_new_agent_version"
WA_ASSETS_DIR = PROJ_DIR / "lexter_copilot/agents/communication/whatsapp_internal/assets"
LAAS_ASSETS_DIR = PROJ_DIR / "lexter_copilot/agents/communication/laas_whatsapp_internal/assets"


def get_config_file_by_stage(stage: Optional[str] = None) -> dict:
    if not stage:
        stage = os.environ.get("STAGE", "staging")
    if stage is None or stage == "None" or stage == "":
        print("Stage not provided, defaulting to 'staging'")
        stage = "staging"
    if stage not in ["staging", "production", "sandbox", "base"]:
        raise ValueError(f"Invalid stage: {stage}")

    with open(f"{PROJ_DIR}/lexter_copilot/config_files/{stage}.yml", "r") as stream:
        config = yaml.load(stream, Loader=yaml.loader.SafeLoader)
        config["main"]["STAGE"] = stage
    return config
