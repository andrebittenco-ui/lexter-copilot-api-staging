import streamlit as st

from lexter_copilot.core import settings
from lexter_copilot.front import utils

LOGO_ICON = (settings.FRONT_DIR / "assets/imgs/logo_icon.jpg").read_bytes()
LOGO_SVG = (settings.FRONT_DIR / "assets/imgs/logo_1.svg").read_text()


def sidebar(page: str, user: dict, authenticator: object):
    side = st.sidebar

    side.write(f'Usuario: *{user["email"]}*')
    authenticator.logout("Logout", "sidebar", key=f"logout-{page}")
    side.write("##")
    side.caption("Powered by Cortex")
    utils.render_svg(side, LOGO_SVG, width=250)
