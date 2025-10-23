import copy
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Optional, Tuple

from lexter_copilot import schemas
from lexter_copilot.agents import utils
from lexter_copilot.agents.base import BaseAgent
from lexter_copilot.core.app_logger import logger
from lexter_copilot.core.config import cfg as config
from lexter_copilot.external_services.llm_load_balancer import step_func_client as llm
from lexter_copilot.external_services.llm_load_balancer.schemas import Msg
from lexter_copilot.schemas import LiteLLMMetadata
from lexter_copilot.schemas.base import HeaderArgs


def prepare_and_execute_single_prompt(
    sfn_client,
    cfg: dict,
    input_: schemas.PostChatMessageBody,
    replace_map: Dict[str, str],
    base_agent: BaseAgent,
    use_proxy=True,
) -> Dict[str, str]:
    return prepare_and_execute_single_prompt_base(
        sfn_client=sfn_client,
        original_cfg=cfg,
        replace_map=replace_map,
        header_args=input_.header_args,
        use_proxy=use_proxy,
        base_agent=base_agent,
    )


def prepare_and_execute_single_prompt_base(  # TODO move this to base agent to be able to use inner properties without passing them as arguments
    sfn_client,
    original_cfg: dict,
    replace_map: Dict[str, str],
    header_args: HeaderArgs,
    base_agent: BaseAgent,
    use_proxy=True,
    suffix: str = "",
) -> Dict[str, str]:
    cfg = copy.deepcopy(original_cfg)
    llm_msgs = prepare_llm_messages(cfg, replace_map)
    name = cfg["name"] + suffix
    action = prepare_action(name, replace_map)
    external_id_name = "agnos" if "area" in replace_map else "skills"

    llm_input = prepare_llm_input(
        external_id=utils.prepare_external_id(external_id_name, llm_msgs, cfg["chat_parameters"]),
        header_args=header_args,
        action=action,
        messages_list=[llm_msgs],
        chat_parameters=cfg["chat_parameters"],
        max_time=cfg["chat_parameters"]["timeout"] * 2 + 10,
        use_proxy=use_proxy,
        base_agent=base_agent,
    )

    exec_arn = start_llm_execution(sfn_client, llm_input)
    return {name: exec_arn}


def prepare_llm_messages(cfg: dict, replace_map: Dict[str, str]) -> List[Dict[str, str]]:
    llm_msgs = []
    for prompt in cfg["complete_prompt"]:
        content = prompt["content"]
        for rep in cfg["placeholders_input"]:
            content = content.replace(rep, replace_map[rep])
        llm_msgs.append({"role": prompt["role"], "content": content})

    if "{{" in str(llm_msgs):
        logger.error("Did u forget any replace?")  # Alert in tests if any replace wasn't done
    return llm_msgs


def prepare_action(name: str, replace_map: Dict[str, str]) -> str:
    action = name
    if area := replace_map.get("{{area}}"):
        action = f"{action}-{area}"
    if micro_area := replace_map.get("{{legal_piece_micro_type}}"):
        action = f"{action}-{micro_area}"
    return action


def wait_multiple_execution(
    sfn_client,
    executions: List[Dict[str, str]],
    max_time: int = 300,
    use_multithread: bool = False,
) -> Dict[str, str]:
    """Waits for multiple Step Function executions and collects their outputs."""
    check_valid_executions(executions)

    def process_execution(key: str, value: str) -> Tuple[str, str]:
        output = llm.wait_execution(sfn_client, value, max_time=max_time)
        return key, llm.utils.get_output_message(output)

    # Flatten execution pairs
    pairs = [(k, v) for execution in executions for k, v in execution.items()]

    if use_multithread and len(pairs) > 1:
        with ThreadPoolExecutor() as executor:
            futures = [executor.submit(process_execution, k, v) for k, v in pairs]
            return dict(future.result() for future in as_completed(futures))

    return dict(process_execution(k, v) for k, v in pairs)


def check_valid_executions(executions: List[Dict[str, str]]):
    """Check if there are duplicated keys in the executions"""
    keys = set()
    for execution in executions:
        for key in execution.keys():
            if key in keys:
                raise ValueError(f"Key {key} is duplicated in executions")
            keys.add(key)


def prepare_and_run_chain_prompts(
    sfn_client,
    cfgs: dict,
    input_: schemas.PostChatMessageBody,
    replace_map: Dict[str, str],
    base_agent: BaseAgent,
    use_proxy=True,
):
    results_dict = {}

    for cfg in cfgs:
        llm_msgs = []
        for prompt in cfg["complete_prompt"]:
            for rep in cfg["placeholders_input"]:
                if rep in replace_map:
                    prompt["content"] = prompt["content"].replace(rep, replace_map[rep])

                if len(results_dict) > 0:
                    rep_aux = rep.replace("{", "").replace("}", "")
                    if rep_aux in results_dict:
                        prompt["content"] = prompt["content"].replace(rep, results_dict[rep_aux])

            llm_msgs.append({"role": prompt["role"], "content": prompt["content"]})

        if "{{" in str(llm_msgs):
            logger.error("Did u forget any replace?")  # Alertar nos testes caso algum replace não tenha sido feito

        name = cfg["name"]
        area = replace_map["{{area}}"]
        micro_area = replace_map["{{legal_piece_micro_type}}"]
        action = f"{name}-{area}-{micro_area}"

        llm_input = prepare_llm_input(
            external_id=utils.prepare_external_id(f"agnos_{name}", llm_msgs, cfg["chat_parameters"]),
            header_args=input_.header_args,
            action=action,
            messages_list=[llm_msgs],
            chat_parameters=cfg["chat_parameters"],
            max_time=cfg["chat_parameters"]["timeout"] * 2 + 10,
            use_proxy=use_proxy,
            base_agent=base_agent,
        )

        exec_arn = start_llm_execution(sfn_client, llm_input)
        llm_output = llm.wait_execution(sfn_client, exec_arn)

        resp = llm.utils.get_output_message(llm_output)

        results_dict.update({name: resp})

    return results_dict


def start_llm_execution(
    sfn_client,
    llm_input: llm.schemas.Input,
    apply_filter_messages_list: bool = False,
    fail_if_exists: bool = False,
    use_messages_list_location: bool = True,
    bucket: str = config.BUCKET_ML_WORKER,
) -> str:
    """Wrapper to start a llm execution for a given agent with default parameters."""
    exec_arn = llm.start_execution(
        sfn_client,
        llm_input,
        apply_filter_messages_list=apply_filter_messages_list,
        fail_if_exists=fail_if_exists,
        use_messages_list_location=use_messages_list_location,
        bucket=bucket,
        state_machine_arn=config.external_services.LLM_LOAD_BALANCER_STT_MCH_ARN,
    )
    logger.info("Execution ARN: {}".format(exec_arn))
    return exec_arn


def prepare_llm_input(
    external_id: str,
    header_args: HeaderArgs,
    action: str,
    messages_list: List[List[Msg]],
    chat_parameters: llm.schemas.ChatParameters,
    max_time: int,
    use_proxy: bool = True,
    base_agent: Optional[BaseAgent] = None,
) -> llm.schemas.Input:
    llm_input = llm.schemas.Input(
        external_id=external_id,
        **header_args.model_dump(exclude_none=True),
        action=action,
        messages_list=messages_list,
        chat_parameters=chat_parameters,
        max_time=max_time,
        use_proxy=use_proxy,
    )

    llm_input.metadata = prepare_metadata(action, base_agent, header_args, external_id)
    return llm_input


def prepare_metadata(
    action: str,
    base_agent: Optional[BaseAgent],
    header_args: Optional[HeaderArgs],
    external_id: str,
    base_metadata_dict: dict = {},
) -> LiteLLMMetadata:
    agent_name_version = base_agent.__name__ + "-" + base_agent.__version__ if base_agent else action

    metadata_dict = base_metadata_dict.copy()
    metadata_dict["tags"] = [*config.langfuse.tags, *metadata_dict.get("tags", [])]
    if base_agent:
        metadata_dict["tags"] += [agent_name_version, f"agent:{base_agent.__name__}", f"version:{base_agent.__version__}"]
    metadata_dict["generation_name"] = agent_name_version
    metadata_dict["trace_name"] = agent_name_version

    if header_args:
        if header_args.request_id:
            trace_id = header_args.request_id or external_id
            for tag in ["qa", "summarize_doc", "ocr_doc"]:
                if tag in metadata_dict["tags"]:
                    trace_id = f"{trace_id}_{tag}"
            metadata_dict["trace_id"] = trace_id
        if header_args.session_id:
            metadata_dict["session_id"] = header_args.session_id
        if header_args.user_id:
            metadata_dict["trace_user_id"] = header_args.user_id
    else:
        metadata_dict["trace_id"] = external_id

    return LiteLLMMetadata(**metadata_dict)
