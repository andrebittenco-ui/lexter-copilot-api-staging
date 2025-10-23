import shutil
import subprocess
from pathlib import Path
from textwrap import dedent
from typing import List

import yaml

from lexter_copilot.core import settings
from lexter_copilot.external_services.launchdarkly import create_feature_flag
from lexter_copilot.external_services.lite_llm import try_call_load_balancer_proxy
from lexter_copilot.external_services.llm_load_balancer import schemas as llm_schemas


def run_first_pull_request(
    subject_folder: str,
    agent_name: str,
    current_version: str,
    new_version: str,
) -> None:
    copy_agent_v2_folder(subject_folder, agent_name, current_version, new_version)
    add_feature_flag(subject_folder, agent_name, current_version, new_version)


def copy_agent_v2_folder(
    subject_folder: str,
    agent_name: str,
    current_version: str,
    new_version: str,
) -> None:
    """
    Migrates an agent from agents/ to agents_v2/ following the migration guide.

    Args:
        subject_folder: Folder containing the agent (e.g. "pieces", "litigation")
        agent_name: Name of the agent to migrate (e.g. "final_agnostic_appeal")
        current_version: Current version in agents/ (e.g. "v3")
        new_version: New version in agents_v2/ (e.g. "v4")
    """
    _create_git_branch(subject_folder, agent_name, current_version, new_version)

    src_path = settings.AGENTS_BASE_DIR / subject_folder / agent_name / current_version
    if not src_path.exists():
        raise FileNotFoundError(f"Source path {src_path} does not exist")

    dst_path = settings.AGENTS_V2_BASE_DIR / subject_folder / agent_name / new_version
    _setup_destination_folders(dst_path)
    _copy_agent_files(src_path, dst_path)

    _stage_and_commit_changes([dst_path.parent.parent], f"feat: migrate {subject_folder}/{agent_name} from {current_version} to {new_version}")


def _create_git_branch(subject_folder: str, agent_name: str, current_version: str, new_version: str) -> str:
    branch_name = f"feat/migrate-{subject_folder}-{agent_name}-{current_version}-to-{new_version}"
    subprocess.run(["git", "checkout", "-b", branch_name], check=True)
    print(f"Created and switched to new branch: {branch_name}")
    return branch_name


def _stage_and_commit_changes(paths: List[Path], commit_message: str) -> None:
    """Generic function to stage and commit changes"""
    for path in paths:
        subprocess.run(["git", "add", str(path)], check=True)
    subprocess.run(["git", "commit", "-m", commit_message], check=True)


def _setup_destination_folders(dst_path: Path) -> Path:
    """Creates required folder structure and returns destination path"""
    dst_path.parent.parent.mkdir(parents=True, exist_ok=True)
    (dst_path.parent.parent / "__init__.py").touch()
    dst_path.parent.mkdir(exist_ok=True)
    (dst_path.parent / "__init__.py").touch()
    dst_path.mkdir(exist_ok=True, parents=True)
    return dst_path


def _copy_agent_files(src_path: Path, dst_path: Path) -> None:
    """Copies all files from source to destination"""
    for file in src_path.iterdir():
        if file.is_file():
            shutil.copy2(file, dst_path / file.name)


def add_feature_flag(
    subject_folder: str,
    agent_name: str,
    current_version: str,
    new_version: str,
) -> None:
    """
    Adds feature flag configuration and updates necessary files for the agent migration.

    Args:
        subject_folder: Folder containing the agent (e.g. "pieces", "litigation")
        agent_name: Name of the agent to migrate (e.g. "final_agnostic_appeal")
        current_version: Current version in agents/ (e.g. "v3")
        new_version: New version in agents_v2/ (e.g. "v4")
    """
    # 1. Create feature flag name (camelCase format)
    agent_name_camel_case = "".join(x.capitalize() for x in agent_name.split("_"))
    flag_name = f"{agent_name_camel_case}{new_version.upper()}Enabled"
    flag_name = flag_name[0].lower() + flag_name[1:]  # convert to camelCase

    # 2. Update base.yml
    base_yml_path = settings.SRC_DIR / "config_files" / "base.yml"
    _update_base_yml_with_llm(base_yml_path, flag_name, agent_name, new_version)
    _stage_and_commit_changes([base_yml_path], f"feat: add feature flag {flag_name} to base.yml")

    # 3. Update router tests
    test_path = settings.PROJ_DIR / "tests" / "unit" / "test_one_piece_router.py"
    _update_router_tests_with_llm(test_path, flag_name, agent_name, current_version, new_version)
    _stage_and_commit_changes([test_path], f"feat: update router tests for {flag_name}")

    # 5. Create feature flag in LaunchDarkly
    create_feature_flag(flag_name)


def _update_base_yml_with_llm(
    base_yml_path: Path,
    flag_name: str,
    agent_name: str,
    new_version: str,
) -> None:
    """Updates base.yml with new feature flag and agent version mapping"""
    messages = [
        llm_schemas.Message(
            role="system",
            content=dedent(
                f"""\
                You are an expert at updating YAML files.
                You will be given a YAML file content and need to:
                1. Add a flag name to the FEATURE_FLAGS list if it doesn't exist
                2. Under agents.{agent_name}, add a new entry with the flag name as key and new_version as value

                Return only the complete updated YAML content, with no additional text or explanation.

                Output format: ```yaml\n<updated_yaml_content>\n```
                """
            ),
        ),
        llm_schemas.Message(
            role="user",
            content=dedent(
                f"""\
                Current YAML content:
                ```yaml
                {base_yml_path.read_text()}
                ```

                Flag name to add: {flag_name}
                Agent name: {agent_name}
                New version: {new_version}"""
            ),
        ),
    ]

    params = llm_schemas.ChatParameters(deployment_name="gpt-4o", temperature=0)

    response = try_call_load_balancer_proxy(
        filtered_messages=messages,
        params=params,
        base_agent=None,
        action=f"update_base_yml_{agent_name}",
        external_id=f"migrate-{agent_name}-{new_version}",
        base_metadata_dict={"tags": ["update_base_yml"], "mask_input": False, "mask_output": False},
    )
    if not response.success:
        raise Exception(f"Failed to update YAML: {response.error_msg}")

    updated_yaml = response.chat_completion.choices[0].message.content.strip()

    # Parse and validate the updated YAML
    try:
        # Remove the yaml code block markers before parsing
        yaml_content = updated_yaml.removeprefix("```yaml\n").removesuffix("\n```")
        updated_config = yaml.safe_load(yaml_content)
        if flag_name not in updated_config.get("FEATURE_FLAGS", []):
            raise ValueError(f"Flag {flag_name} not found in FEATURE_FLAGS")
        if new_version != updated_config.get("agents", {}).get(agent_name, {}).get(flag_name):
            raise ValueError(f"Version mismatch for {agent_name}.{flag_name}")
    except Exception as e:
        raise ValueError(f"Invalid YAML structure: {str(e)}")

    # Write the updated YAML back to the file
    with open(base_yml_path, "w") as f:
        f.write(yaml_content + "\n")


def _update_router_tests_with_llm(
    test_path: Path,
    flag_name: str,
    agent_name: str,
    current_version: str,
    new_version: str,
) -> None:
    """Updates router tests to include new feature flag tests"""
    messages = [
        llm_schemas.Message(
            role="system",
            content=dedent(
                """\
                You are an expert at updating Python test files.
                You will be given a test file content and need to add new test cases for feature flag testing.
                The test cases should follow the existing pattern and format.

                Return only the complete updated test file content, with no additional text or explanation.

                Output format: ```python\n<updated_test_content>\n```
                """
            ),
        ),
        llm_schemas.Message(
            role="user",
            content=dedent(
                f"""\
                Current test file content:
                ```python
                {test_path.read_text()}
                ```

                Add test cases for:
                - flag_name: {flag_name}
                - agent_name: {agent_name}
                - current_version: {current_version}
                - new_version: {new_version}

                For each existing test case that uses {agent_name}, add a new case with:
                - Same parameters but client_version={flag_name}
                - expected_agent_version={new_version}"""
            ),
        ),
    ]

    params = llm_schemas.ChatParameters(deployment_name="gpt-4o", temperature=0)

    response = try_call_load_balancer_proxy(
        filtered_messages=messages,
        params=params,
        base_agent=None,
        action=f"update_router_tests_{agent_name}",
        external_id=f"migrate-{agent_name}-{new_version}",
        base_metadata_dict={"tags": ["update_router_tests"], "mask_input": False, "mask_output": False},
    )
    if not response.success:
        raise Exception(f"Failed to update tests: {response.error_msg}")

    updated_tests = response.chat_completion.choices[0].message.content.strip()

    # Remove the python code block markers before writing
    test_content = updated_tests.removeprefix("```python\n").removesuffix("\n```")

    # Write the updated tests back to the file
    with open(test_path, "w") as f:
        f.write(test_content + "\n")


if __name__ == "__main__":
    subject_folder = "pieces"
    agent_name = "agnostic_reply"
    current_version = "v2"
    new_version = "v3"
    run_first_pull_request(subject_folder, agent_name, current_version, new_version)
