from pathlib import Path
from typing import Dict, List, Optional

import boto3
import yaml

from lexter_copilot.agents import schemas as agent_schemas
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.settings import AGENTS_BASE_DIR
from lexter_copilot.core.step_functions import BaseLambdaPayload
from lexter_copilot.external_services.clients import load_balancer_stf_cliente
from lexter_copilot.external_services.lexter_nlp_light.utils import load_json
from lexter_copilot.external_services.llm_load_balancer import enums as llm_enums
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm
from lexter_copilot.logic.check_files import check_files_from_user_inputs, check_laas_files
from lexter_copilot.schemas import CheckFilesOutputBody, FileUserInput
from lexter_copilot.schemas.skills import ProcessSkillInput

DEFAULT_FAIL_MSG = (
    "Infelizmente não conseguimos concluir o processamento. Por favor reformule ou, caso o problema persista, entre em contato com o suporte."
)


class BaseAgent:
    """Base class for all agents."""

    def __init__(
        self,
        agent_location: str,
        fail_msg: Optional[str] = DEFAULT_FAIL_MSG,
        prompts_fpath: Optional[Path] = None,
        load_prompts: bool = True,
        config_fpath: Optional[Path] = None,
        skip_agent_config_load: bool = False,
        is_laas: bool = False,
    ):
        self.__path__ = AGENTS_BASE_DIR / agent_location
        self.__subject_folder__ = self.__path__.parent.parent.stem
        self.__name__ = self.__path__.parent.stem
        self.__version__ = self.__path__.stem
        self.__full_name__ = f"{self.__name__}_{self.__version__}"

        logger.debug(f"Initializing Agent {self.__full_name__}")

        self.s3_client = boto3.client("s3")
        self.sfn_client = load_balancer_stf_cliente

        if load_prompts == True:
            self.agent_prompts = self.load_prompts(prompts_fpath)
        else:
            self.agent_prompts = {}

        self.agent_config = self.load_config(config_fpath) if not skip_agent_config_load else {}

        self.FAIL_MSG = fail_msg

        self.is_laas: bool = is_laas

    def load_prompts(self, prompts_fpath: Optional[Path] = None) -> dict:
        """
        Load the prompts for the agent.
        If no path is provided, it will try to load the prompts from the default location.
        """
        prompts_fpath = prompts_fpath or self.__path__ / "prompts.json"
        agent_prompts = load_json(prompts_fpath)
        logger.info(f"Loaded prompts from {prompts_fpath}")
        return agent_prompts

    def load_config(self, config_fpath: Optional[Path] = None) -> Dict[str, agent_schemas.AgentConfig]:
        """
        Load the config for the agent.
        If no path is provided, it will try to load the config from the default location.
        """
        config_fpath = config_fpath or self.__path__ / "config.yaml"
        try:
            with open(config_fpath, "r") as f:
                config_data = yaml.safe_load(f)

            # Parse the loaded YAML into AgentConfig objects
            agent_config = {}
            for key, value in config_data.items():
                try:
                    agent_config[key] = agent_schemas.AgentConfig.model_validate(value)
                except Exception as e:
                    logger.error(f"Failed to parse config section '{key}': {e}")
                    raise ValueError(f"Invalid configuration format in section '{key}'") from e

            logger.info(f"Loaded and parsed config from {config_fpath}")
            return agent_config
        except FileNotFoundError:
            logger.warning(f"Config file not found at {config_fpath}. Returning empty config.")
            return {}
        except Exception as e:
            logger.error(f"Failed to load config from {config_fpath}: {e}")
            return {}

    def predict(self, input_, action, **kwargs):
        """
        Predict the output of the agent for the CHAT input.
        - Input:
            - input_: schemas.PostChatMessageBody
            - action: schemas.ACTIONS
        - Output: schemas.OutputBody
        """
        raise NotImplementedError

    def skill_predict(self, input_, **kwargs):
        """
        Predict the output of the agent for the SKILL input.
        - Input:
            - input_: ProcessSkillInput
        - Output: ProcessSkillOutput
        """

    def error_callback(
        self,
        base_payload: BaseLambdaPayload,
        input_: ProcessSkillInput,
        **kwargs,
    ):
        """
        Handle error callback for the agent.
        - Input:
            - base_payload: BaseLambdaPayload
            - input_: ProcessSkillInput
        - Output: dict
        """
        raise NotImplementedError

    def check_files_process_skill(
        self,
        input_: ProcessSkillInput,
    ) -> CheckFilesOutputBody:
        """Check status of files in process skill input.

        For LAAS agents, checks files associated with claim_id if provided.
        For other agents, finds and checks all file user inputs in payload.

        Args:
            input_: Process skill input containing payload and optional claim_id

        Returns:
            CheckFilesOutputBody with global file status
        """
        if self.is_laas:
            return check_laas_files(input_)

        file_user_inputs = find_file_user_inputs_in_payload(input_.payload)
        return check_files_from_user_inputs(file_user_inputs)


def find_file_user_inputs_in_payload(payload: dict) -> List[FileUserInput]:
    """Find all the file user inputs in the payload."""
    file_user_inputs = []
    for value in payload.values():
        if isinstance(value, dict):
            file_user_input = check_is_file_input(value)
            if file_user_input:
                file_user_inputs.append(file_user_input)
            else:
                file_user_inputs += find_file_user_inputs_in_payload(value)
        elif isinstance(value, list):
            for item in value:
                file_user_input = check_is_file_input(item)
                if file_user_input:
                    file_user_inputs.append(file_user_input)
                elif isinstance(item, dict):
                    file_user_inputs += find_file_user_inputs_in_payload(item)
    return file_user_inputs


def check_is_file_input(my_object: dict) -> Optional[FileUserInput]:
    """Check if the object is a file input."""
    try:
        return FileUserInput.model_validate(my_object)
    except Exception:
        return None


BASE_CHAT_PARAMETERS = llm.schemas.ChatParameters.model_validate(
    {
        "deploymentName": llm_enums.InputModel.GPT_4o,
        "maxResponseLength": 4096,
        "topProbablities": 1,
        "stopSequences": None,
        "frequencyPenalty": 0,
        "presencePenalty": 0,
        "pastMessagesToInclude": -1,
        "temperature": 0,
        "timeout": 300,
    }
)

if __name__ == "__main__":
    from tests import samples as smp

    payload = {"any_key": smp.FILE_USER_INPUT.model_dump()}
