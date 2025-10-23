import os

from lexter_copilot.core.config import AppConfigManager, get_config_by_stage
from lexter_copilot.core.settings import SRC_DIR


def test_get_config_by_stage():
    os.environ["SKIP_GET_CFG_SECRETS"] = "1"
    config_files_dir = SRC_DIR / "config_files"
    for config_file in config_files_dir.iterdir():
        if config_file.stem == "base":
            continue
        else:
            cfg = get_config_by_stage(config_file.stem)
            assert isinstance(cfg, AppConfigManager)
