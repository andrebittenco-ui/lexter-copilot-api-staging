from lexter_copilot import enums
from lexter_copilot import one_piece_router as op
from lexter_copilot import schemas
from tests import samples as smp

# legal_piece_macro_type, legal_piece_micro_type, decision_type, area, feature_flags, expected_agent_name, expected_agent_version, expected_action
cases = [
    # Case 0
    ("peca_inaugural", "inicial", None, "civel", [], "agnostic_complaint", "v12", "CreateOnePieceAction"),
    # Case 1
    ("peca_inaugural", "inicial", None, "generic", [], "agnostic_complaint", "v12", "CreateOnePieceAction"),
    # Case 2
    ("recurso", "apelacao", "decisoes_interlocutoria", "generic", [], "interlocutory_agnostic_appeal", "v2", "CreateOnePieceAction"),
    # Case 3
    ("recurso", "apelacao", "decisoes_terminativas", "generic", [], "final_agnostic_appeal", "v2", "CreateOnePieceAction"),
    # Case 4
    ("recurso", "apelacao", "decisoes_terminativas", "civel", [], "final_agnostic_appeal", "v2", "CreateOnePieceAction"),
    # Case 5
    ("recurso", "recurso_ordinaio", "decisoes_terminativas", "trabalhista", [], "final_agnostic_appeal", "v2", "CreateOnePieceAction"),
    # Case 6
    ("resposta", "contestacao", None, "civel", [], "agnostic_reply", "v7", "CreateOnePieceAction"),
    # Case 7
    ("resposta", "contestacao", None, "generic", [], "agnostic_reply", "v7", "CreateOnePieceAction"),
    # Case 8
    ("resposta", "contestacao", None, "trabalhista", [], "agnostic_reply", "v7", "CreateOnePieceAction"),
    # Case 9
    ("resposta", "replica", None, "civel", [], "agnostic_reply", "v7", "CreateOnePieceAction"),
    # Case 10
    ("resposta", "replica", None, "generic", [], "agnostic_reply", "v7", "CreateOnePieceAction"),
    # Case 11
    ("resposta", "replica", None, "trabalhista", [], "agnostic_reply", "v7", "CreateOnePieceAction"),
]


def _test_cases_helper(case: tuple):
    (
        legal_piece_macro_type,
        legal_piece_micro_type,
        decision_type,
        area,
        feature_flags,
        expected_agent_name,
        expected_agent_version,
        expected_action,
    ) = case
    action = schemas.CreateOnePieceAction(
        client="test",
        legal_piece_macro_type=legal_piece_macro_type,
        area=area,
        legal_piece_micro_type=legal_piece_micro_type,
        decision_type=decision_type,
        case_breakdown=schemas.UserInput(source=enums.SourceType.TEXT, text="test"),
        reference_piece=smp.FILE_USER_INPUT,
        client_version="stable",
    )
    input_ = smp.CREATE_INITIAL_PLEADING_OP_INPUT
    input_.messages[-1].actions = [action]
    input_.feature_flags = feature_flags
    routed_action, agent = op.prepare_action_and_agent(action)
    assert isinstance(routed_action, getattr(schemas, expected_action))
    assert agent.__name__ == expected_agent_name
    assert agent.__version__ == expected_agent_version


def test_case_0():
    _test_cases_helper(cases[0])


def test_case_1():
    _test_cases_helper(cases[1])


def test_case_2():
    _test_cases_helper(cases[2])


def test_case_3():
    _test_cases_helper(cases[3])


def test_case_4():
    _test_cases_helper(cases[4])


def test_case_5():
    _test_cases_helper(cases[5])


def test_case_6():
    _test_cases_helper(cases[6])


def test_case_7():
    _test_cases_helper(cases[7])


def test_case_8():
    _test_cases_helper(cases[8])


def test_case_9():
    _test_cases_helper(cases[9])


def test_case_10():
    _test_cases_helper(cases[10])


def test_case_11():
    _test_cases_helper(cases[11])
