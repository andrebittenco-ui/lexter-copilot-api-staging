import streamlit as st
import streamlit_authenticator as stauth
import yaml

from lexter_copilot.core import settings
from lexter_copilot.core.config import cfg

config_fpath = settings.FRONT_DIR / "config.yaml"
auth_cfg = yaml.load(config_fpath.open(), Loader=yaml.loader.SafeLoader)


def auth_wrapper(func: callable):
    authenticator = stauth.Authenticate(
        auth_cfg["credentials"],
        auth_cfg["cookie"]["name"],
        auth_cfg["cookie"]["key"],
        auth_cfg["cookie"]["expiry_days"],
        auth_cfg["preauthorized"],
    )
    # Authentication
    init_keys = ["authentication_status", "name", "email"]
    for key in init_keys:
        if key not in st.session_state:
            st.session_state[key] = None
    _, authentication_status, username = authenticator.login("Login", "main")
    if authentication_status:
        user = auth_cfg["credentials"]["usernames"][username]
        user["username"] = username
        user["groups"] = user["groups_by_stage"].get(cfg.STAGE, [])
        func(user, authenticator)
    elif authentication_status is False:
        st.error("Username/password is incorrect")
    elif authentication_status is None:
        st.warning("Please enter your username and password")
