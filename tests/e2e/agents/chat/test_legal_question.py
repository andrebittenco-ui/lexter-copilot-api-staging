from lexter_copilot.agents.chat.legal_questions.schemas import AgentInput, AgentOutput
from lexter_copilot.schemas.skills import StartProcessSkillInput, SuccessProcessSkillOutput
from tests import samples as smp
from tests import utils as t_utils

lc_client = t_utils.load_lc_client()


def test_predict():
    # arrange
    input_ = StartProcessSkillInput(
        skill_id="legal_questions",
        payload=AgentInput.model_validate(smp.LEGAL_QUESTION_INPUT_DICT).model_dump(),
    )

    # act
    resp = lc_client.post_start_process_skill(input_, header_args=smp.HEADER_ARGS)
    output_dict = lc_client.wait_execution(resp.executionArn)

    # assert
    output = SuccessProcessSkillOutput.model_validate(output_dict)
    agent_output = AgentOutput.model_validate(output.payload)
    assert agent_output.answer
