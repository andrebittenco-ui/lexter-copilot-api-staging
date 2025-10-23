from lexter_copilot.agents import base
from tests import samples as smp


def test_find_file_user_inputs_in_payload():
    payload = {"simple": smp.FILE_USER_INPUT.model_dump()}
    file_user_inputs = base.find_file_user_inputs_in_payload(payload)
    assert file_user_inputs == [smp.FILE_USER_INPUT]

    payload = {"first_key": smp.FILE_USER_INPUT.model_dump(), "second_key": smp.FILE_USER_INPUT.model_dump()}
    file_user_inputs = base.find_file_user_inputs_in_payload(payload)
    assert file_user_inputs == [smp.FILE_USER_INPUT, smp.FILE_USER_INPUT]

    payload = {"list_input": [smp.FILE_USER_INPUT.model_dump()]}
    file_user_inputs = base.find_file_user_inputs_in_payload(payload)
    assert file_user_inputs == [smp.FILE_USER_INPUT]

    payload = {"dict_list_input": {"nested_list": [smp.FILE_USER_INPUT.model_dump()]}}
    file_user_inputs = base.find_file_user_inputs_in_payload(payload)
    assert file_user_inputs == [smp.FILE_USER_INPUT]

    payload = {"mixed_dict_list_input": {"any_key": ["input_str", smp.FILE_USER_INPUT.model_dump()]}}
    file_user_inputs = base.find_file_user_inputs_in_payload(payload)
    assert file_user_inputs == [smp.FILE_USER_INPUT]
