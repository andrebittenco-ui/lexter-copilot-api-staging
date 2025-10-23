from lexter_copilot import schemas
from lexter_copilot.crud import messages as m_crud


def test_get_session(test_table, session: schemas.Session):
    # act
    resp = m_crud.get_session(test_table, session.id)
    # assert
    assert resp == session


def test_get_sessions(test_table, session: schemas.Session):
    # act
    resp = m_crud.get_sessions(test_table, ids=[session.id])
    # assert
    assert resp.Items[0] == session


def test_insert_session(test_table, session_in: schemas.Session):
    # act
    resp_session = m_crud.insert_session(test_table, session_in)
    # assert
    db_session = m_crud.get_session(test_table, resp_session.id)
    assert db_session == resp_session


def test_update_session_message_ids(test_table, session: schemas.Session):
    # act
    resp = m_crud.update_session_message_ids(test_table, session.id, ["new_id"])
    # assert
    assert resp["ResponseMetadata"]["HTTPStatusCode"] == 200
    db_session = m_crud.get_session(test_table, session.id)
    assert db_session.message_ids == ["new_id"]


def test_delete_session(test_table, session: schemas.Session):
    # act
    resp = m_crud.delete_session(test_table, session.id)
    # assert
    assert resp["ResponseMetadata"]["HTTPStatusCode"] == 200
    db_session = m_crud.get_session(test_table, session.id)
    assert db_session is None
